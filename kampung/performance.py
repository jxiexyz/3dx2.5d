"""Opt-in continuous performance across adjacent cameras, bound after JSON validation.

Local tracks stay authoritative for scene cues, cameras and props. Only base
skeleton and facial phase use the shared clock. This is not action guessing.
"""
from collections import defaultdict
from math import dist

from .character_v3 import modern as enabled
from .motion import sample,action_at
from .poses import DURATIONS
from .facing import wrap


def compile_links(treat,cast,fps):
    groups=defaultdict(list)
    for i,s in enumerate(treat['shots']):
        for a in s['actors']:
            if a.get('performance'):
                groups[(a['id'],a['performance'])].append((i,s,a))
    for (ident,link),cuts in groups.items():
        tag=f'{ident}/{link} performance'
        if len(cuts)<2:raise ValueError(f'{tag}: link must span at least two adjacent shots')
        w=cuts[0][1]['world']
        first=cuts[0][2]
        if not enabled(cast.get(ident,{})) or 'heading' not in first:
            raise ValueError(f'{tag}: use an organic_v2 or manhwa_v3 actor with explicit world heading')
        path=[];actions=[];expressions=[];head=[];rows=[];offset=0.
        prev=None
        for i,s,a in cuts:
            if (s['world']!=w or prev is not None and i!=prev[0]+1 or 'heading' not in a
                or any(a.get(k)!=first.get(k) for k in ('step_m','contact'))
                or a.get('contact')!='terrain' or s.get('cut','hard') not in ('hard','straight')):
                raise ValueError(f'{tag}: keep adjacent hard-cut cameras in one world with consistent terrain contact and step size')
            using=a['path'];acting=a['acting'];facials=a.get('expression_keys',())
            neck=a.get('head_keys',())
            limit=round(s['duration']*fps)/fps
            if any(series and series[-1]['t']>limit+1.e-6 for series in (using,acting,facials,neck)):
                raise ValueError(f'{tag}: linked keys cannot extend beyond the rounded edit clock')
            if not using or not acting:raise ValueError(f'{tag}: author path and actions before linking')
            if prev:
                _,old,p=prev
                length=round(old['duration']*fps)/fps
                x=sample(p['path'],length,'at')
                y=using[0]['at']
                if dist(x,y)>.002:
                    raise ValueError(f'{tag}: end position of {old["id"]} and start of {s["id"]} do not match within 2mm')
                end=action_at(p,length);start=acting[0]
                if end['act'] in DURATIONS or end['act']=='turn':
                    raise ValueError(f'{tag}: settle a transition or turn before cutting; link ongoing supported holds and travel')
                if {k:v for k,v in end.items() if k!='t'}!={k:v for k,v in start.items() if k!='t'}:
                    raise ValueError(f'{tag}: continue the same action, facing hint, glance and named support across the cut')
                if abs(wrap(a['heading']-first['heading']))>.0001:
                    raise ValueError(f'{tag}: do not aim actors by changing heading for the reverse angle')
                if bool(neck)!=bool(p.get('head_keys')) or (neck and abs(sample(p['head_keys'],length,'yaw')-neck[0]['yaw'])>.025):
                    raise ValueError(f'{tag}: match relative head yaw at the edit')
                def face_signature(k):return (k['mood'],k.get('strength',1.),k.get('gaze',0.))
                if bool(facials)!=bool(p.get('expression_keys')) or (
                        facials and face_signature(p['expression_keys'][-1])!=face_signature(facials[0])):
                    raise ValueError(f'{tag}: match mood, strength and gaze at the edit')
            if path and path[-1]['t']<offset-1.e-6:
                # An authored stationary tail remains stationary before the cut.
                path.append(dict(t=offset,at=path[-1]['at'],ease='hold'))
            for j,k in enumerate(using):
                if not j and path:continue
                path.append(dict(k,t=offset+k['t']))
            actions.extend(dict(k,t=offset+k['t']) for k in acting[(1 if prev else 0):])
            for dest,lane in ((head,neck),(expressions,facials)):
                for k in lane:
                    b={**k,'t':offset+k['t']}
                    if dest and abs(b['t']-dest[-1]['t'])<=1e-6:dest[-1]=b
                    else:dest.append(b)
            rows.append((a,offset))
            prev=i,s,a
            offset+=round(s['duration']*fps)/fps
        shared={**first,'path':path,'acting':actions}
        if head:shared['head_keys']=head
        if expressions:shared['expression_keys']=expressions
        for a,t0 in rows:a['_performance']=(shared,t0)


def source(actor,t):
    if '_performance' in actor:
        value,shift=actor['_performance']
        return value,t+shift
    return actor,t
