"""Opt-in narrative plan compiled into real camera views on the KitKampung stage."""
import math
from .camera import Camera
from . import facing
from .motion import sample,clamp
from .composition import anchor,transform,source_points

# Vertical fraction of an actor's full height; close values intentionally frame a portion.
SIZES={
    'extreme_wide':(.15,.43),'wide':(.30,.51),'full':(.64,.57),
    'medium_wide':(.76,.61),'medium':(.91,.65),'medium_close':(1.21,.69),
    'close':(1.65,.76),'extreme_close':(2.08,.82),'insert':(.65,.70),'two_shot':(.76,.64)
}
ANGLE={
    'eye':(0.,.92),'low':(0.,.38),'high':(0.,1.44),
    'profile':(90.,.89),'rear':(180.,.91),'three_quarter':(42.,.93),'over_shoulder':(0.,.95)
}
# Only the defaults of deliberate moves; emotions do not inject new camera effects.
PROFILE={
    'calm':(.14,.17,.84),'curiosity':(.23,.12,.86),'suspense':(.17,.16,.89),
    'concern':(.16,.14,.86),'relief':(.13,.18,.84),'surprise':(.22,.08,.82),'neutral':(.22,.10,.90)
}
FRACTION={'medium_close':.72,'close':.84,'extreme_close':.89}

def timing(q,duration):
    amount,a,b=PROFILE[q['emotion']]
    return (*q.get('range',[duration*a,duration*b]),q.get('amount',amount))


def _prop(w,o,target,elapsed):
    x,z=o['at'];y=w.path_support(o['at'])
    if o['kind']=='authored':
        parts=[i for i in o['parts'] if i['id']==target['part']] if target.get('part') else o['parts']
        pts=[transform(w,o,q,p,elapsed) for p in parts for q in source_points(p)]
        extent=max(.07,max(p[1] for p in pts)-min(p[1] for p in pts),
                   max(p[0] for p in pts)-min(p[0] for p in pts),max(p[2] for p in pts)-min(p[2] for p in pts))
        return anchor(w,o,target.get('part'),elapsed),extent
    if o['kind']=='bell':return w.bell_tip(o,elapsed),.27
    if o['kind']=='practical':return (x,y+o['height'],z),.19
    d=o.get('dimensions',(1.3,1.1,o.get('height',1.2)))
    return (x,y+d[2]*.55,z),d[2]

def subject(s,w,cast,t,elapsed):
    q=s['direction'];v=q['target']
    if v['kind']=='prop':
        a,height=_prop(w,w.objects[v['id']],v,elapsed)
        eye=s['camera'][0]['eye'];yaw=facing.from_vector(eye[0]-a[0],eye[2]-a[2])
        return a,height,yaw
    actor=next(a for a in s['actors'] if a['id']==v['id']); design=cast[actor['id']]
    from . import ghost
    x,z=sample(actor['path'],t,'at'); h=design['height']
    b=actor.get('heading')
    if b is None:
        pos=s['camera'][0]['eye']
        b=facing.trajectory(actor,t)
        if b is None:b=facing.from_vector(pos[0]-x,pos[2]-z)
    support=ghost.anchors(w,design,actor,t,elapsed)['base'][1] if ghost.is_ghost(design) else w.path_support((x,z),continuous=True)
    point=(x,support+FRACTION.get(q['size'],.61)*h,z)
    if q['size']=='two_shot':
        other=next(a for a in s['actors'] if a['id']==q['secondary']); oh=cast[other['id']]['height']
        xx,zz=sample(other['path'],t,'at'); second=cast[other['id']]
        support=ghost.anchors(w,second,other,t,elapsed)['base'][1] if ghost.is_ghost(second) else w.path_support((xx,zz),continuous=True)
        p2=(xx,support+.61*oh,zz)
        point=tuple((u+v)*.5 for u,v in zip(point,p2))
        h=max(h,oh)
    return point,h,b

def _curve(t):
    a=clamp(t)
    return a*a*a*(10.+a*(-15.+6.*a))

def camera(original,s,t,w,cast,elapsed):
    q=s['direction']; target,height,yaw=subject(s,w,cast,t,elapsed)
    fraction,lens=SIZES[q['size']]
    turn,elev=ANGLE[q['angle']]
    direction=-1 if q.get('side')=='left' else 1
    r=max(.51,lens*height/fraction)
    begin,end,amount=timing(q,s['duration'])
    u=_curve((t-begin)/max(.001,end-begin))
    m=q['movement']
    if q['size']=='two_shot':
        others={a['id']:a for a in s['actors']}
        a,b=(sample(others[who]['path'],t,'at') for who in (q['target']['id'],q['secondary']))
        ax,az=b[0]-a[0],b[1]-a[1]
        fx,_,fz=facing.to_vector(yaw+turn*direction)
        extent=abs(fz*ax-fx*az)+height*.40
        r=max(r,lens*extent/(original.width/original.height*.74))
    if m=='dolly_zoom':
        stretch=1.+amount*u
        r*=stretch;lens*=stretch
    if m=='push':r*=1.-amount*u
    elif m=='pull':r*=1.+amount*u
    if m=='arc':turn+=direction*amount*100*u
    vec=facing.to_vector(yaw+turn*direction)
    x,y,z=target
    target_kind=q['target']['kind']
    at_y=y-FRACTION.get(q['size'],.61)*height if target_kind=='actor' else y
    eye=(x+vec[0]*r,at_y+(elev*height if target_kind=='actor' else (elev-.92)*height),z+vec[2]*r)
    if m=='truck':
        dx,dz=vec[2],-vec[0]
        eye=(eye[0]+dx*r*amount*direction*u,eye[1],eye[2]+dz*r*amount*direction*u)
    if q['angle']=='over_shoulder':
        front=next(k for k in s['actors'] if k['id']==q['observer'])
        ox,oz=sample(front['path'],t,'at'); hh=cast[front['id']]['height']
        vx,vz=x-ox,z-oz; lr=math.hypot(vx,vz)
        if lr<.65:raise ValueError(f"{s['id']}: over-shoulder observer is too close to the target")
        vx,vz=vx/lr,vz/lr
        back=.36*hh
        if m=='push':back*=1.-.78*amount*u
        elif m=='pull':back*=1.+amount*u
        side=.225*hh*direction
        eye=(ox-vx*back+vz*side,w.path_support((ox,oz),continuous=True)+.925*hh,
             oz-vz*back-vx*side)
    a,b=q.get('screen',[.50,.45 if q['size']=='close' else .48])
    return Camera(original.width,original.height,eye,target,lens,b,original.near,a)

def verify(s,w,cast,fps,elapsed):
    q=s.get('direction')
    if not q:return
    if 'zoom'in s or 'pov'in s or s['type']=='black' or len(s['camera'])!=1:
        raise ValueError(f"{s['id']}: choose one camera owner; direction needs a single seed camera")
    if not all(len(q[k].strip())>=12 for k in ('intent','continuity')):
        raise ValueError(f"{s['id']}: describe narrative intent and continuity")
    begin,end,_=timing(q,s['duration'])
    if q['movement']=='locked' and ('range' in q or 'amount' in q):
        raise ValueError(f"{s['id']}: locked camera has no authored move range or amount")
    if q['movement']!='locked' and not 0<=begin<=end-.40<=s['duration']-.40:
        raise ValueError(f"{s['id']}: authored camera movement needs at least .40 s inside the shot")
    u=q['target']
    if q['angle']=='over_shoulder':
        ids={a['id'] for a in s['actors']}
        if q.get('observer') not in ids-{u['id']} or q['movement'] not in ('locked','push','pull') or q['size']=='two_shot':
            raise ValueError(f"{s['id']}: over_shoulder needs a different staged observer, with locked/push/pull movement")
    elif q.get('observer'):
        raise ValueError(f"{s['id']}: direction observer applies only to over_shoulder; POV uses pov.observer")
    if q['size']=='two_shot':
        ids={a['id'] for a in s['actors']}
        if u['kind']!='actor' or not q.get('secondary') in ids-{u['id']}:
            raise ValueError(f"{s['id']}: two_shot needs two distinct staged actors")
    elif q.get('secondary'):
        raise ValueError(f"{s['id']}: secondary only applies to two_shot")
    if u['kind']=='actor':
        if 'part'in u or q['size']=='insert' or not any(a['id']==u['id'] for a in s['actors']):
            raise ValueError(f"{s['id']}: direction actor needs a visible cast ID and non-insert framing")
    else:
        ob=w.objects.get(u['id'])
        if not ob or u.get('part') and (ob['kind']!='authored' or u['part'] not in {p['id'] for p in ob['parts']}):
            raise ValueError(f"{s['id']}: missing direction prop/part")
    for i in range(17):
        t=i*s['duration']/16
        orig=Camera.at(1080,1920,s['camera'],t)
        c=camera(orig,s,t,w,cast,elapsed+t); c.basis
        if c.depth(c.look)<.35:raise ValueError(f"{s['id']}: camera is too near directed subject")

def audit(project,cast,worlds,treat):
    from .pov import solid_between
    from .world import World
    fps=project['fps']; elapsed=0.; out=[]; warnings=[]; stages={}; previous=None
    for s in treat['shots']:
        q=s.get('direction')
        if q:
            world=s['world']
            if world not in stages:stages[world]=World(worlds[world])
            w=stages[world]; payload=[]; blocked=False; prior=None; clash=False
            for j in range(17):
                t=j*s['duration']/16
                base=Camera.at(1080,1920,s['camera'],t)
                c=camera(base,s,t,w,cast,elapsed+t)
                if prior and solid_between(w,prior,c.eye):clash=True
                blocked=blocked or bool(solid_between(w,c.eye,c.look))
                prior=c.eye
                if j in (0,8,16):
                    x,y=c.point(c.look)
                    payload.append(dict(t=round(t,3),eye_m=[round(v,3) for v in c.eye],
                         projected_target=[round(x,3),round(y,3)],lens=c.lens,
                         vertical_fov_degrees=round(math.degrees(2*math.atan(.5/c.lens)),2)))
            def warn(code,message):warnings.append(dict(shot=s['id'],code=code,message=message))
            if blocked:warn('DIRECTION_OCCLUSION','Aim crosses a solid cabin wall; choose another side or use a real opening.')
            if clash:warn('DIRECTION_CAMERA_WALL','Physical camera path crosses a cabin wall; adjust angle or shorten the move.')
            if previous and previous.get('direction'):
                prev=previous['direction']
                fields=('angle','size','movement','target')
                if all(prev[k]==q[k] for k in fields):
                    warn('DIRECTION_REPEATED_SETUP','Consecutive directed shots repeat setup and subject. Keep the hold or justify the cut.')
            out.append(dict(shot=s['id'],beat=s['beat'],intent=q['intent'],emotion=q['emotion'],target=q['target'],
                       size=q['size'],angle=q['angle'],movement=q['movement'],
                       timing=list(timing(q,s['duration'])[:2]) if q['movement']!='locked' else [0.,s['duration']],
                       secondary=q.get('secondary'),observer=q.get('observer'),easing='quintic' if q['movement']!='locked' else 'locked',
                       continuity=q['continuity'],samples=payload))
        previous=s;elapsed+=round(s['duration']*fps)/fps
    return warnings,out
