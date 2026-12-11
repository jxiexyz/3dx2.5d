"""Single heading contract for illustrated hips, torso, feet, and bounded neck.

World degrees are clockwise from +z towards +x. Screen labels are hints for
static, unanchored starting poses, never independent animated head directions.
"""
import math
from .motion import action_at,clamp,ease,sample

MAX_GLANCE=32.0
TURN_DEFAULT=1.04
LABELS={'front':0.,'right':90.,'rear':180.,'left':-90.}
def wrap(a):return (a+180.)%360.-180.
def from_vector(dx,dz):return math.degrees(math.atan2(dx,dz))
def to_vector(a):
    u=math.radians(a)
    return math.sin(u),0.,math.cos(u)

def viewer(c,at):
    dx=c.eye[0]-at[0];dz=c.eye[2]-at[1]
    if abs(dx)+abs(dz)<1e-6:
        vx,vz,_=c.basis
        dx,dz=-vx,-vz
    return from_vector(dx,dz)

def relative(c,at,absolute):return wrap(viewer(c,at)-absolute)

def face_label(theta):
    a=abs(wrap(theta))
    if a<49.:return 'front'
    if a>136.:return 'rear'
    return 'right' if wrap(theta)>=0 else 'left'

def trajectory(actor,t):
    keys=actor['path']
    # Look around the current sample. At a stop, retain the last nonzero tangent,
    # not the arbitrary camera-facing label on the next acting beat.
    q=sample(keys,t+.08,'at');p=sample(keys,t-.08,'at')
    if math.dist(p,q)>.0007:return from_vector(q[0]-p[0],q[1]-p[1])
    traversed=[(a,b) for a,b in zip(keys,keys[1:]) if b['t']<=t+.08 and math.dist(a['at'],b['at'])>.0002]
    if traversed:a,b=traversed[-1]
    else:
        any_steps=[(a,b) for a,b in zip(keys,keys[1:]) if math.dist(a['at'],b['at'])>.0002]
        if not any_steps:return None
        a,b=any_steps[0]
    return from_vector(b['at'][0]-a['at'][0],b['at'][1]-a['at'][1])

def rig_state(actor,t,c):
    at=sample(actor['path'],t,'at')
    events=actor.get('acting',[])
    this=[e for e in events if e['t']<=t]
    first=events[0] if events else {'t':0,'act':'idle','face':'front'}
    start_at=sample(actor['path'],0.,'at')
    hint=actor.get('heading',viewer(c,start_at)-LABELS[first['face']])
    cur=this[-1] if this else first
    baseline=hint;turn=None;id_walk=None
    old_angle=hint
    def travel(when,event):
        a=trajectory(actor,when)
        return None if a is None else a+(180 if event and event.get('travel')=='back' else 0)
    # Resolve each previous authored body turn in world coordinates. After a completed
    # turn, hold its end heading until a new travel instruction takes over.
    for e in this:
        if e['act'] in ('walk','run'):
            id_walk=e
            a=travel(e['t'] if e is not cur else t,e)
            if a is not None:baseline=a
            turn=None
        elif e['act']=='turn':
            if id_walk is not None and turn is None:
                a=travel(e['t'],id_walk)
                if a is not None:baseline=a
            old_angle=baseline
            target=e['turn_to'];rot=wrap(target-old_angle)
            length=e.get('turn_seconds',TURN_DEFAULT)
            phase=clamp((t-e['t'])/length)
            turn=dict(initial=wrap(old_angle),end=wrap(old_angle+rot),
                       rotation=rot,phase=phase,start=e['t'],walk_history=id_walk is not None)
            baseline=old_angle+rot*ease(phase,'smooth')
        elif id_walk is not None and turn is None:
            actual=travel(e['t'],id_walk)
            if actual is not None:baseline=actual
    if cur['act'] in ('walk','run'):
        a=travel(t,cur)
        if a is not None:baseline=a
    previous=this[-2] if len(this)>1 else None
    a=previous.get('glance',0.) if previous else 0.
    b=cur.get('glance',0.)
    g=a+(b-a)*ease((t-cur.get('t',0.))/.24,'smooth')
    if actor.get('head_keys'):
        # This lane is relative to the torso: feet can keep walking, seated
        # supports and prop wrists remain independently controlled.
        g=sample(actor['head_keys'],t,'yaw')
    g=clamp(g,-MAX_GLANCE,MAX_GLANCE)
    return dict(body=wrap(baseline),head=wrap(baseline+g),offset=g,turn=turn,at=at,
                event=cur,walk_history=id_walk is not None,back=bool(id_walk and id_walk.get('travel')=='back'),
                running=bool(id_walk and id_walk['act']=='run'))

def check_actor(shot,actor,design,world):
    advanced={'turn','glance','heading','turn_to','turn_seconds','travel'}
    if expr:=actor.get('expression_keys'):
        from .character_v3 import modern as enabled
        if (not enabled(design) or expr[0]['t']!=0
            or expr[-1]['t']>shot['duration']
            or any(b['t']-a['t']<.12 for a,b in zip(expr,expr[1:]))):
            raise ValueError(f"{shot['id']}/{actor['id']}: expression_keys require organic_v2 or manhwa_v3, time zero, and ordered .12s keys")
    if design.get('rig')!='illustrated':
        if 'heading'in actor or 'head_keys' in actor or any(e['act'] in ('turn','run') or advanced.intersection(e) for e in actor['acting']):
            raise ValueError(f"{shot['id']}/{actor['id']}: heading/turn/glance require the illustrated rig")
        return
    if actor.get('head_keys'):
        head=actor['head_keys']
        label=f"{shot['id']}/{actor['id']}"
        if (head[0]['t']!=0 or head[-1]['t']>shot['duration']
            or any(b['t']-a['t']<.12 for a,b in zip(head,head[1:]))
            or any(e.get('glance',0.) for e in actor['acting'])):
            raise ValueError(f"{label}: head lane starts at 0, uses ordered eased keys spaced at least .12s, and replaces pose glance")
        for n,e in enumerate(actor['acting']):
            end=actor['acting'][n+1]['t'] if n+1<len(actor['acting']) else shot['duration']
            if e['act'] in ('sleep','lie_down','wake','get_up') and any(
                abs(sample(head,t,'yaw'))>1e-8 for t in (e['t'],end,*[k['t'] for k in head if e['t']<k['t']<end])
            ):
                raise ValueError(f"{label}: bed performance keeps independent head yaw neutral")
    keys=actor['path']
    for a,b,c in zip(keys,keys[1:],keys[2:]):
        uv=(b['at'][0]-a['at'][0],b['at'][1]-a['at'][1])
        xy=(c['at'][0]-b['at'][0],c['at'][1]-b['at'][1])
        mag=math.hypot(*uv)*math.hypot(*xy)
        if mag<.0001:continue
        if (sum(x*y for x,y in zip(uv,xy))/mag<math.cos(math.radians(125.))
            and all(action_at(actor,b['t']+offset)['act'] in ('walk','run') for offset in (-.015,.015))):
            raise ValueError(f"{shot['id']}/{actor['id']}: almost reversing direction while walking; author stop, whole-body turn, then new steps")
    for i,e in enumerate(actor['acting']):
        tag=f"{shot['id']}/{actor['id']}/{e['act']}"
        if e['act']=='run':
            from .character_v3 import modern as enabled
            if not enabled(design) or actor.get('contact')!='terrain' or len(keys)<2 or not .36<=actor.get('step_m',.48)<=.59:
                raise ValueError(f"{tag}: run needs organic_v2 or manhwa_v3, terrain contact, a moving path and .36–.59m step marks")
            stop=actor['acting'][i+1]['t'] if i+1<len(actor['acting']) else shot['duration']
            d=math.dist(sample(keys,e['t'],'at'),sample(keys,stop,'at'))
            if d<.34 or d/max(.1,stop-e['t'])>4.4:
                raise ValueError(f"{tag}: give the run a real traversable path and plausible duration")
        if 'travel' in e and e['act']!='walk':raise ValueError(f'{tag}: backward travel belongs to the walk pose')
        if e['face']!=actor['acting'][0]['face']:
            raise ValueError(f"{tag}: face is the initial screen hint, not a head switch; use a bounded glance or whole-body turn")
        if e['act']!='turn' and ({'turn_to','turn_seconds'}&e.keys()):
            raise ValueError(f"{tag}: turn_to/turn_seconds only apply to a body turn")
        if e['act'] in ('sleep','lie_down','wake','get_up') and abs(e.get('glance',0.))>1e-8:
            raise ValueError(f"{tag}: beds keep head and chest aligned; omit glance in this support pose")
        if e['act']=='turn':
            if 'turn_to' not in e:raise ValueError(f"{tag}: write the target heading in world degrees")
            if e.get('target'):raise ValueError(f"{tag}: release prop targets before turning")
            end=e['t']+e.get('turn_seconds',TURN_DEFAULT)
            stop=actor['acting'][i+1]['t'] if i+1<len(actor['acting']) else shot['duration']
            if end>stop+.005:raise ValueError(f"{tag}: give the turn time to plant both feet")
            q=sample(actor['path'],e['t'],'at')
            if math.dist(q,sample(actor['path'],e['t']-.095,'at'))>.052:
                raise ValueError(f"{tag}: settle the previous step before starting the turn")
            marks=[e['t'],end,*[v['t'] for v in actor['path'] if e['t']<v['t']<end]]
            if any(math.dist(q,sample(actor['path'],t,'at'))>.024 for t in marks):
                raise ValueError(f"{tag}: stop walking before a full-body turn")
            depths=[world.path_support((q[0]+x,q[1]+z)) for x,z in ((0,0),(.13,0),(-.13,0),(0,.13),(0,-.13))]
            if max(depths)-min(depths)>.056 or any(
                d.support(q) is not None and d.inverse(*q)[1]<d.edge+.14 for d in world.decks):
                raise ValueError(f"{tag}: turn on level ground or landing, not on a stair tread or lip")
