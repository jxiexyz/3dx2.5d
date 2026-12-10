"""Runtime constraints on staging a supported pose."""
import math
from .poses import SEAT,BED,MOTIONS,FURNITURE,DURATIONS,STATES,Support
from .motion import sample
from .world import World

def furniture(world):
    for o in world.get('objects',[]):
        kind=o['kind']
        if kind not in FURNITURE:continue
        long,deep,top=o['dimensions']
        if kind=='bed':
            if not (1.62<=long<=2.65 and .66<=deep<=1.68 and .23<=top<=.74):
                raise ValueError(f"bed {o['id']}: use [length 1.62–2.65, width .66–1.68, mattress-top height .23–.74] metres")
        elif not ((.38 if kind=='chair' else .56)<=long<=2.75 and .28<=deep<=.69 and .31<=top<=.59):
            raise ValueError(f"{kind} {o['id']}: implausible width/depth/seat height (metres)")

def actor_checks(s,actor,design,world_data,objects):
    dur=s['duration']
    prior=None
    contact_world=None
    for i,e in enumerate(actor['acting']):
        act=e['act']; target=e.get('target')
        stop=actor['acting'][i+1]['t'] if i+1<len(actor['acting']) else dur
        n=e.get('seconds',DURATIONS.get(act,0.))
        what=f"{s['id']}/{actor['id']}/{act}"
        if 'seconds' in e and act not in DURATIONS:raise ValueError(f"{what}: seconds only applies to movement transitions")
        if act in DURATIONS and e['t']+n>stop+.012:raise ValueError(f"{what}: end of transition is cut off; make room or use a shorter seconds value")
        if act in SEAT|BED or (act=='ready' and target):
            if not target or target not in objects:raise ValueError(f"{what}: requires a named furniture target")
            o=objects[target]
            valid={'bench','chair'} if act in SEAT else {'bed'} if act in BED else FURNITURE
            if o['kind'] not in valid:raise ValueError(f"{what}: expected {', '.join(sorted(valid))}, got {o['kind']}")
            if contact_world is None:contact_world=World(world_data)
            fixture=Support.create(o,contact_world)
            h=design['height']
            if o['kind']=='bed':
                if fixture.long<h+.13:raise ValueError(f"{what}: mattress too short for {h:.2f} m actor")
                if fixture.top>h*.39:raise ValueError(f"{what}: bed too tall for this actor to stand up without a step")
            elif fixture.top>h*.385 or fixture.long<.30*h:
                raise ValueError(f"{what}: seat height or width does not fit {h:.2f} m actor")
            # Ground mark is in front of the seat/bed, not on its middle.
            check_times={e['t'],stop,*[k['t'] for k in actor['path'] if e['t']<k['t']<stop]}
            m=fixture.contact_mark
            if any(math.dist(sample(actor['path'],t,'at'),m)>.073 for t in check_times):
                raise ValueError(f"{what}: keep actor path at furniture foot mark [{m[0]:.3f}, {m[1]:.3f}] throughout action/hold")
        elif act in MOTIONS and target:
            raise ValueError(f"{what}: this floor pose has no prop contact; use target only for furniture actions")
        if prior and (act in MOTIONS or prior['act'] in MOTIONS):
            needs=STATES.get(act,('stand','stand'))[0]
            prev=STATES.get(prior['act'],('stand','stand'))[1]
            # Unknown earlier films never use this new pose vocabulary.
            if needs!=prev:
                raise ValueError(f"{what}: starts in {needs}, previous action ends in {prev}")
            if needs!='stand' and prior.get('target')!=target:
                raise ValueError(f"{what}: cannot swap the support while the actor is resting")
        prior=e

def boundary_pose(actor,end=False):
    acts=actor['acting']; event=acts[-1] if end else acts[0]
    phase=STATES.get(event['act'],('stand','stand'))[int(end)]
    return phase,event.get('target') if phase!='stand' else None
