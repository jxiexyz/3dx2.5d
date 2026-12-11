"""One independent, bounded wrist reach lane; the floor and base pose still own feet."""
from math import dist
from .motion import ease
from .hand_continuity import SIDES, assign, CONTACT_TOLERANCE


def targets(actor,t,world=None,elapsed=None,moved=None):
    out={}
    for a in actor.get('gestures', ()):
        if not a['start']<t<a['end']:continue
        hold=a.get('hold',a['touch'])
        weight=ease((t-a['start'])/(a['touch']-a['start']),'smooth')
        weight*=ease((a['end']-t)/(a['end']-hold),'smooth')
        if weight>1.e-7:
            if 'socket' in a:
                from .components import socket
                if world is None or elapsed is None:raise ValueError('component gesture needs a world and episode time')
                at=socket(world,a['socket'],elapsed,moved)
            else:at=a['at']
            out[SIDES[a['hand']]]=(at,weight)
    return out


def merge(dst, shot, t, world=None, elapsed=None, moved=None):
    for a in shot['actors']:
        req=targets(a,t,world,elapsed,moved)
        if not req:continue
        held=dst.setdefault(a['id'],{})
        if held.keys() & req.keys():
            raise ValueError(f"{shot['id']}/{a['id']}: wrist gesture conflicts with door or tracked prop")
        held.update(req)


def verify(project,cast,raw,treat):
    if not any(a.get('gestures') for s in treat['shots'] for a in s['actors']):return
    from . import character_art,cut_sound,door,hand_continuity,zoom
    from .world import World
    fps=project['fps'];index,_=cut_sound.clock(treat['shots'],fps)
    worlds={k:World(v) for k,v in raw.items()}
    leaves=door.Track(treat,fps,worlds); props=hand_continuity.Track(treat,fps,raw,cast)
    for shot,(first,n,s) in index.items():
        w=worlds[s['world']]
        active=[a for a in s['actors'] if a.get('gestures')]
        for a in active:
            if cast[a['id']].get('rig')!='illustrated' or 'heading' not in a:
                raise ValueError(f"{shot}/{a['id']}: metric gestures need an illustrated rig and explicit heading")
            recent={}
            for g in sorted(a['gestures'],key=lambda q:q['start']):
                t,m,h,z=g['start'],g['touch'],g.get('hold',g['touch']),g['end']
                if not 0<=t<m<=h<z<=s['duration'] or min(m-t,z-h)<.095 or t<recent.get(g['hand'],0):
                    raise ValueError(f"{shot}/{a['id']}: stage nonoverlapping gesture phases and allow reach and release")
                recent[g['hand']]=z
                if 'socket' in g:
                    from .components import socket
                    socket(w,g['socket'],first/fps)
            for frame in range(n):
                t=frame/fps
                elapsed=(frame+first)/fps
                moved,constraints=props.sample(w,s,elapsed)
                targets_now=targets(a,t,w,elapsed,moved)
                if not targets_now:continue
                camera=zoom.view(450,800,s,t,w,cast,elapsed)
                door.merge(constraints,leaves.sample(w,s,elapsed)[1],s)
                merge(constraints,s,t,w,elapsed,moved)
                j,_,_=character_art.joints(w,cast[a['id']],a,t,camera)
                assign(j,j['height'],targets_now)
                for hand,(target,mix) in targets_now.items():
                    if mix>=.96 and dist(target,j['hands'][hand])>CONTACT_TOLERANCE:
                        raise ValueError(f"{shot}/{a['id']} frame {frame}: gesture contact out of reach")
