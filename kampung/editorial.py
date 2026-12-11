"""Written editorial intent and measurable evidence are kept separate."""
from hashlib import sha256
import math
from pathlib import Path
import re
from .actor import state
from .zoom import view as shot_view
from .composition import anchor,source_points,transform
from .motion import sample
from .poses import MOTIONS,active,pose
from .style import json_read
from .world import World

def optional(ep):
    p=ep/'editorial.json'
    if not p.exists() and not p.is_symlink():return None
    from .model import private_file,validate
    data=json_read(private_file(ep,'editorial.json'));validate('editorial',data)
    return data

def normalize(s):
    return ' '.join(re.findall(r"\w+",s.casefold(),re.UNICODE))

def check(ep,data,cast,worlds,treat):
    text=normalize((ep/'story.md').read_text(encoding='utf-8'))
    by_shot={s['id']:s for s in treat['shots']}
    chronology={s['id']:i for i,s in enumerate(treat['shots'])}
    existing={}; addressed=set(); prev=(-1,0.)
    for b in data['beats']:
        root=b['id']; e=b['evidence']; target=e['target']; line=b['line']; stage=b['stage']
        fail=lambda m: ValueError(f"editorial {root}: {m}")
        if root in existing:raise fail("duplicate beat")
        refs=b['because']
        if len(set(refs))!=len(refs) or not all(i in existing for i in refs):
            raise fail("because must name earlier beats only, without duplicates")
        if stage in ('escalation','payoff') and not refs:
            raise fail("show which earlier beat causes this change")
        if e['shot'] not in by_shot:raise fail("unknown evidence shot")
        s=by_shot[e['shot']];w=worlds[s['world']]
        if not 0<=e['time']<s['duration'] or e['time']+e.get('hold',0)>s['duration']+.0001:
            raise fail("evidence sample or hold lies outside the shot")
        here=(chronology[s['id']],e['time'])
        if here<prev:raise fail("evidence times must follow the episode edit")
        prev=here
        if stage=='payoff':
            hooks=b.get('answers',[])
            if not hooks or any(existing.get(k,{}).get('stage')!='hook' for k in hooks):
                raise fail("a payoff must answer one or more earlier hooks")
            reachable=set(refs);queue=list(refs)
            while queue:
                n=queue.pop()
                for entry in existing[n]['because']:
                    if entry not in reachable:reachable.add(entry);queue.append(entry)
            if any(i not in reachable for i in hooks):raise fail("answers must be connected by because to the actual hook")
            addressed.update(hooks)
        elif 'answers' in b:raise fail("only a payoff declares answers")
        if line['mode']=='silent':
            if set(line)!={'mode'}:raise fail("silent beats may not claim spoken text or timing")
        else:
            q=normalize(line.get('text',''))
            if not q or (' '+q+' ') not in (' '+text+' '):
                raise fail("spoken cue must quote the written story verbatim")
            if 'start' not in line or 'end' not in line or not 0<=line['start']<line['end']<=s['duration']:
                raise fail("spoken cue requires start/end inside its evidence shot")
            if not line['start']<=e['time']<line['end']:
                raise fail("evidence sample must coincide with the authored spoken cue")
        kind=target['kind'];id=target['id']
        a=next((a for a in s['actors'] if a['id']==id),None)
        prop=next((o for o in w.get('objects',[]) if o['id']==id),None)
        if kind=='world' and id!=w['id']:raise fail("evidence world differs from the rendered shot")
        if kind=='actor' and a is None:raise fail("evidence actor not staged in this shot")
        if kind=='prop' and prop is None:raise fail("evidence prop not found in this world")
        if 'part' in target and (kind!='prop' or prop['kind']!='authored' or not any(p['id']==target['part'] for p in prop['parts'])):
            raise fail("part must name geometry on that authored prop")
        if 'activity' in target and kind!='actor':raise fail("only actor evidence can require a pose")
        existing[root]=b
    kinds={b['stage'] for b in existing.values()}
    if not {'hook','escalation','payoff'}<=kinds:raise ValueError("editorial needs at least one hook, escalation and payoff")
    if any(b['stage']=='hook' and id not in addressed for id,b in existing.items()):
        raise ValueError("editorial leaves a hook without an authored payoff")

def hash_frame(p):
    return sha256(Path(p).read_bytes()).hexdigest()

def shot_clock(plan,shot):
    return next(r for r in plan['timeline'] if r['id']==shot)['start']

def bounds(points,c):
    xy=[c.point(p) for p in points]
    xy=[a for a in xy if a]
    if not xy:return None
    return min(x for x,y in xy),min(y for x,y in xy),max(x for x,y in xy),max(y for x,y in xy)

def points_for(s,w,cast,t,absolute,target,c,moved=None,contacts=None):
    id=target['id']
    if target['kind']=='actor':
        a=next(a for a in s['actors'] if a['id']==id)
        at,_,act,*_=state(a,t); x,z=at; y=w.path_support(at);h=cast[id]['height']
        if cast[id].get('rig')=='apparition':
            from .ghost import anchors
            q=anchors(w,cast[id],a,t,absolute)
            return q['head'],[(x-.115*h,q['base'][1],z),(x+.115*h,q['crown'][1],z)],act
        if contacts and id in contacts:
            from .character_art import joints
            from .hand_continuity import assign
            m,*_=joints(w,cast[id],a,t,c)
            assign(m,h,contacts[id])
            rp=[*m['hands'],*m['feet'],m['hip'],m['head']]
            return m['head'],rp,act
        if act in MOTIONS:
            m=pose(w,cast[id],a,t,c)
            rp=[*m['hands'],*m['feet'],m['hip'],m['head']]
            x,y,z=m['head']; rad=.065*h
            rp+= [(x+rad,y+rad,z),(x-rad,y+rad,z)]
            return m['head'],rp,act
        return (x,y+h*.58,z),[(x-.115*h,y,z),(x+.115*h,y+h,z)],act
    if target['kind']=='prop':
        o=(moved or {}).get(id,w.objects[id]);x,z=o['at'];y=w.path_support(o['at'])
        if o['kind']=='authored':
            if target.get('part'):
                ps=[p for p in o['parts'] if p['id']==target['part']]
            else:ps=o['parts']
            pts=[transform(w,o,q,p,absolute) for p in ps for q in source_points(p)]
            return anchor(w,o,target.get('part'),absolute),pts,None
        if o.get('_mount'):
            from .timber import lamp_point
            return o['_world_origin'], [lamp_point(o['_host'],o['_mount'],u,h,a)
                    for u in (-.08,.08) for h in (-.074,.18) for a in (.021,.32)], None
        if o['kind']=='bell':
            a=w.bell_tip(o,absolute);x,y,z=a
            return a,[(x-.11,y-.1,z),(x+.11,y+.10,z)],None
        dims=o.get('dimensions')
        h=(dims[2] if dims else o.get('height',1.))
        d=(dims[0]*.5 if dims else .18)
        return (x,y+.59*h,z),[(x-d,y,z),(x+d,y+h,z)],None
    return None,[],None

def evaluate(data,project,cast,worlds,treat,compiled):
    """Review actual bound camera/rig state. No semantic or occlusion claims."""
    ws={k:World(w) for k,w in worlds.items()}
    shots={s['id']:s for s in treat['shots']}
    from .hand_continuity import Track
    track=Track(treat,project['fps'],worlds,cast) if treat.get('continuity',{}).get('props') else None
    evidence=[]
    for b in data['beats']:
        e=b['evidence']; s=shots[e['shot']]
        rows=[]; issues=set()
        abs_start=shot_clock(compiled,s['id'])
        hold=e.get('hold',0.)
        times=[e['time']+hold*q for q in (0.,.5,1.)] if hold else [e['time']]
        for t in times:
            t=min(t,s['duration']-.000001);target=e['target'];w=ws[s['world']]
            c=shot_view(1080,1920,s,t,w,cast,abs_start+t)
            moved,held=track.sample(w,s,abs_start+t) if track else ({},{})
            a,pp,act=points_for(s,w,cast,t,abs_start+t,target,c,moved,held)
            point=c.point(a) if a else None
            bbox=bounds(pp,c)
            size=(max(bbox[2]-bbox[0],bbox[3]-bbox[1])/1920 if bbox else None)
            if target['kind']!='world':
                if not point or not (.065*1080<=point[0]<=.935*1080 and .052*1920<=point[1]<=.935*1920):
                    issues.add('EVIDENCE_OUTSIDE_SAFE_FRAME')
                if size is None or size<e.get('min_size',.039):
                    issues.add('EVIDENCE_TOO_SMALL')
                if point and target['kind']=='prop' and any(q['start']<=t<q['end'] for q in s.get('captions',[])):
                    if project['captions']=='burn' and .70*1920<=point[1]<=.826*1920:
                        issues.add('CAPTION_NEAR_PROP')
            if target.get('activity') and target['activity']!=act:
                issues.add('ACTION_NOT_ACTIVE')
            rows.append(dict(t=round(t,4),projected=[round(v,2) for v in point] if point else None,
                 height_fraction=round(size,4) if size is not None else None,active_pose=act))
        evidence.append(dict(beat=b['id'],stage=b['stage'],shot=s['id'],world=s['world'],time=e['time'],
          must_read=e['must_read'],intent=b['intent'],change=b['change'],text_mode=b['line']['mode'],
          target=e['target'],samples=rows,issues=sorted(issues)))
    return evidence

def storyboard(ep,data,project,cast,worlds,treat,compiled,native=False,speech_track=None,caption_schedule=()):
    from .model import write
    from .render import Renderer
    folder=ep/'build'/'storyboard'
    folder.mkdir(parents=True,exist_ok=True)
    evidence=evaluate(data,project,cast,worlds,treat,compiled)
    s={q['id']:q for q in treat['shots']}
    with Renderer(project,cast,worlds,speech_track,treatment=treat,caption_schedule=caption_schedule) as engine:
        for item in evidence:
            t=item['time'];q=s[item['shot']]
            path=folder/(item['beat']+'.png')
            size=None if native else (450,800)
            engine.frame(q,t,shot_clock(compiled,q['id'])+t,size=size).save(path)
            item['path']=str(path.relative_to(ep))
            item['sha256']=hash_frame(path)
    payload=dict(source_hash=compiled['source_hash'],native=native,evidence=evidence)
    write(ep/'build'/'storyboard.json',payload)
    return payload

def fresh_storyboard(ep,p):
    from .model import private_file
    r=json_read(private_file(ep,'build/storyboard.json'))
    if r.get('source_hash')!=p['source_hash']:
        raise ValueError("stale evidence frames; run storyboard using the current plan")
    for i in r['evidence']:
        file=private_file(ep,i['path'])
        if i['sha256']!=hash_frame(file):raise ValueError("evidence frame modified; run storyboard again")
    return r
