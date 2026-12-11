"""Shot-local, deterministic phone display cues. Data only, no live app."""
from dataclasses import dataclass
import math

from .motion import ease
from . import phone_layout as layout


@dataclass(frozen=True)
class DisplayFrame:
    previous: dict
    page: dict
    progress: float
    direction: int
    brightness: float
    age: float


def sample(base, keys, t):
    """Return None before any cue so an existing static display is unchanged."""
    if layout.phone_layout(base):return layout.sample(base,keys,t)
    prior=base
    result=None
    for cue in keys:
        at=cue['at']
        if t+1.e-8<at:
            break
        b0=prior.get('brightness',1.)
        b1=cue.get('brightness',1.)
        change=cue.get('scroll')
        if change and t<at+change['duration']:
            ratio=ease(max(0.,(t-at)/change['duration']),'smooth')
            return DisplayFrame(prior,cue,ratio,1 if change['direction']=='up' else -1,
                                b0+(b1-b0)*ratio,max(0.,t-at))
        result=DisplayFrame(prior,cue,1.,0,b1,max(0.,t-at))
        prior=cue
    return result


@dataclass(frozen=True)
class TouchFrame:
    target: tuple
    amount: float
    pressed: bool


def touch_frame(keys,t):
    """Pre-stage the thumb before the exact screen cue, then release it."""
    for cue in keys:
        tap=cue.get('tap')
        if not tap:continue
        at=cue['at'];start=at-tap['approach'];lift=at+tap.get('hold',.08)
        end=lift+tap['release']
        if not start<t<end:continue
        if t<at:
            amount=ease((t-start)/tap['approach'],'smooth')
        elif t>lift:
            amount=ease((end-t)/tap['release'],'smooth')
        else:amount=1.
        return TouchFrame(tuple(tap['target']),amount,at-1.e-8<=t<=lift+1.e-8)
    return None


def verify(hand, item, shot, fps, start, end):
    keys=hand.get('screen_timeline')
    if not keys:return
    label=f"{shot['id']}/{hand['item']}.screen_timeline"
    if item['kind']!='phone' or 'walk' in shot['pov']:
        raise ValueError(f'{label}: use a held phone in a non-walking POV, not a torch or custom prop')
    free_at=start
    layout_doc=item['screen'] if layout.phone_layout(item['screen']) else None
    page=layout_doc['initial'] if layout_doc else None
    prior_reels=False
    last_touch=start
    for cue in keys:
        at=cue['at']
        settle=at+cue.get('scroll',{}).get('duration',0.)
        if layout_doc:
            page=layout.verify_cue(layout_doc,cue,page,label)
            settle=at+cue.get('viewport_scroll',{}).get('duration',0.)
        elif ('title' not in cue or 'body' not in cue or 'page' in cue or 'viewport_scroll' in cue):
            raise ValueError(f'{label}: legacy phone cues need title and body; named pages require a versioned phone layout')
        reels=cue.get('reels')
        if cue.get('scroll') and (reels or prior_reels):
            raise ValueError(f'{label}: use a cut between a text page and the reel layout')
        if reels:
            from .phone_reels import verify as verify_reels
            settle=at+verify_reels(reels['columns'],label)
        prior_reels=bool(reels)
        if at<free_at-1.e-7:
            raise ValueError(f'{label}: screen cues must increase and not overlap, with a readable hold')
        if settle+.25>end+1.e-7:
            raise ValueError(f'{label}: leave at least 0.25 s before the phone disappears')
        if not layout_doc and (not cue['title'].strip() or any(not row.strip() for row in cue['body'])):
            raise ValueError(f'{label}: use nonblank, short text')
        if tap:=cue.get('tap'):
            began=at-tap['approach'];closed=at+tap.get('hold',.08)+tap['release']
            if began<last_touch-1.e-7 or closed>end+1.e-7:
                raise ValueError(f'{label}: stage the whole thumb approach, press and release inside the held shot')
            x,y=tap['target']
            if (hand['side']=='left' and x>.56) or (hand['side']=='right' and x<.44):
                raise ValueError(f'{label}: keep the tap on the reachable side of the phone')
            last_touch=closed
        free_at=settle+max(.25,3./fps)


def review(hand,fps):
    return [dict(at=cue['at'],first_shot_frame=math.ceil(cue['at']*fps-1.e-7),
                 until=round(cue['at']+(max(col['stop'] for col in cue['reels']['columns']) if 'reels' in cue
                                       else cue.get('viewport_scroll',cue.get('scroll',{})).get('duration',0.)),4),
                 kind=('picture_reels' if 'reels' in cue else 'viewport_scroll' if 'viewport_scroll' in cue else
                       'layout_page' if 'page' in cue else cue.get('scroll',{}).get('direction','cut')),
                 **({'page':cue['page']} if 'page' in cue else {}),
                 **({'thumb_press_s':cue['at']} if 'tap' in cue else {}))
            for cue in hand.get('screen_timeline',())]
