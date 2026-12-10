"""An opt-in real-lens zoom on the existing perspective camera: no crop, shake or dolly."""
import math
from .camera import Camera
from .composition import anchor,source_points,transform
from .motion import clamp
from . import bilik

def quintic(t):
    u=clamp(t)
    return u*u*u*(10.+u*(-15.+6.*u))

def lens_at(shot,t):
    take=shot['camera'][0]['lens']; z=shot['zoom']
    a,b=z['start'],z['end']
    if t<=a:return take
    end=z['to_lens']
    if t>=b:return end
    return take*math.exp(math.log(end/take)*quintic((t-a)/(b-a)))

def _actor(shot,target):
    return next((a for a in shot['actors'] if a['id']==target['id']),None)

def _person(world,cast,actor,t,c):
    from .character_art import joints
    return joints(world,cast[actor['id']],actor,t,c)[0]

def _prop(world,o,target,elapsed):
    k=o['kind'];x,z=o['at'];y=world.path_support(o['at'])
    if k=='authored':return anchor(world,o,target.get('part'),elapsed)
    if k=='bell':return world.bell_tip(o,elapsed)
    if k=='practical':return o.get('_world_origin',(x,y+o['height'],z))
    if k in ('stilt_house',bilik.KIND,'timber_house'):
        d=next(deck for deck in world.decks if deck.source['id']==o['id'])
        return d.point(0,d.floor+.55*d.height,-d.hd)
    if k=='house':return x,o.get('rise',.15)+.49*o.get('dimensions',[3.5,2.6,2.45])[2],z
    if k in ('bench','chair','bed'):return x,y+o['dimensions'][2],z
    return x,y+o.get('height',1.92)*(.63 if k in ('tree','bamboo') else .92),z

def _aim(shot,world,cast,t,elapsed,c):
    target=shot['zoom']['target']
    if target['kind']=='prop':return _prop(world,world.objects[target['id']],target,elapsed)
    actor=_actor(shot,target)
    mark=target.get('anchor','head')
    # Short symmetric filter on a real joint, rejecting frame-level breathing/step
    # oscillation without using a screen crop or stateless random aim drift.
    timings=[max(0.,t-.070),max(0.,t-.035),max(0.,t),min(shot['duration'],t+.035),min(shot['duration'],t+.070)]
    key='head' if mark=='head' else 'chest'
    from . import ghost
    design=cast[actor['id']]
    if ghost.is_ghost(design):
        xy=[ghost.anchors(world,design,actor,f,elapsed+f-t)[key] for f in timings]
    else:xy=[_person(world,cast,actor,f,c)[key] for f in timings]
    weight=(.10,.22,.36,.22,.10)
    return tuple(sum(q[j]*v for q,v in zip(xy,weight)) for j in range(3))

def view(w,h,shot,t,world,cast,elapsed=0.):
    if 'take' in shot:
        from .take import view as take_view
        return take_view(w,h,shot,t,world,cast,elapsed)
    original=Camera.at(w,h,shot['camera'],t)
    if 'pov' in shot:
        from .pov import camera
        return camera(original,shot,t,world,cast)
    if 'direction' in shot:
        from .director import camera
        return camera(original,shot,t,world,cast,elapsed)
    if 'zoom' not in shot:return original
    cfg=shot['zoom']
    pos=_aim(shot,world,cast,t,elapsed,original)
    screen=cfg.get('screen',[.5,original.anchor])
    return Camera(w,h,original.eye,pos,lens_at(shot,t),screen[1],original.near,screen[0])

def verify(shot,world,cast,fps,elapsed):
    z=shot.get('zoom')
    if z is None:return
    label=f"{shot['id']}.zoom"
    if shot['type']=='black' or len(shot['camera'])!=1:
        raise ValueError(f'{label}: optical zoom needs one locked camera key and a visible shot; use ordinary keys for a dolly')
    dur=round(shot['duration']*fps)/fps
    if not 0<=z['start']<z['end']<=dur+1e-7 or z['end']-z['start']<.40:
        raise ValueError(f'{label}: schedule the move within the exported shot and give it at least 0.40s')
    initial=shot['camera'][0]['lens']
    ratio=max(initial/z['to_lens'],z['to_lens']/initial)
    if not 1.10<=ratio<=8.+1e-8:
        raise ValueError(f'{label}: optical magnification ratio must be 1.10×–8×')
    target=z['target']
    if target['kind']=='actor':
        person=_actor(shot,target)
        if not person:raise ValueError(f"{label}: target actor {target['id']} is not staged in this shot")
        if cast[person['id']].get('rig') not in ('illustrated','apparition'):
            raise ValueError(f'{label}: anatomical head/chest tracking needs an illustrated actor or apparition')
    else:
        ob=world.objects.get(target['id'])
        if not ob:raise ValueError(f"{label}: unknown prop target {target['id']}")
        part=target.get('part')
        if part and (ob['kind']!='authored' or part not in {p['id'] for p in ob['parts']}):
            raise ValueError(f'{label}: part is not present on this authored prop')
    # Track within the real visible/pointer half-plane of the authored setup.
    c=Camera.at(1080,1920,shot['camera'],0.)
    for i in range(17):
        t=dur*i/16; aim=_aim(shot,world,cast,t,elapsed+t,c)
        if c.depth(aim)<.31 or math.dist(c.eye,aim)<.46:
            raise ValueError(f'{label}: target passes behind or too close to the camera; reposition eye/look')

def _solid_between(world,c,aim):
    """Known architecture only: a single ray through actual stilt/bilik openings."""
    dist=math.dist(c.eye,aim)
    if dist<.04:return None
    ray=tuple(a+(b-a)*(.036/dist) for a,b in zip(aim,c.eye))
    for d in world.decks:
        for side,u,h in bilik.crossings(d,c.eye,ray):
            if h<.025 or h>d.height-.03:continue
            if d.source['kind']==bilik.KIND:
                if any(x.open and x.side==side and x.contains(u,h,.018) for x in bilik.openings(d)):continue
            elif side=='front' and abs(u)<d.doorway-.020 and h<min(1.89,d.height-.15)-.028:
                continue
            return d.source['id']
    return None

def _focus_points(shot,world,cast,z,c,t,elapsed,aim):
    target=z['target']
    if target['kind']=='actor':
        from . import ghost
        a=_actor(shot,target); design=cast[a['id']]
        info=ghost.anchors(world,design,a,t,elapsed) if ghost.is_ghost(design) else _person(world,cast,a,t,c)
        p=info['head'] if target.get('anchor','head')=='head' else info['chest']
        x,y,zz=p; h=cast[a['id']]['height']
        horizontal=.111*h if target.get('anchor','head')=='head' else .185*h
        vertical=.124*h if target.get('anchor','head')=='head' else .20*h
        dx,dz,_=c.basis;more=[(x+dz*sign*horizontal,y+yy*vertical,zz-dx*sign*horizontal)
                             for sign in (-1.,1.) for yy in (-1.,1.)]
        return p,more
    o=world.objects[target['id']]
    if o['kind']=='authored':
        parts=[p for p in o['parts'] if p['id']==target['part']] if target.get('part') else o['parts']
        return aim,[transform(world,o,a,p,elapsed) for p in parts for a in source_points(p)]
    h=o.get('height',.7); x,y,z0=aim
    if o['kind'] in ('house','stilt_house',bilik.KIND,'timber_house'):
        h=o.get('dimensions',(3.5,2.6,2.4))[2]*.70
    radius=.11 if o['kind'] in ('bell','practical') else min(.85,.38*h)
    dx,dz,_=c.basis
    return aim,[(x+dz*s*radius,y+y0*radius,z0-dx*s*radius) for s in (-1.,1.) for y0 in (-1.,1.)]

def audit(shot,world,cast,project,elapsed):
    z=shot['zoom']; target=z['target']
    notes=[]; captures=[]; flags=set()
    def flag(code,message):
        if code not in flags:
            flags.add(code)
            notes.append((code,message))
    dur=round(shot['duration']*project['fps'])/project['fps']
    ticks=sorted(set([0.,z['start'],(z['start']+z['end'])*.5,z['end'],
                      min(dur,max((round(shot['duration']*project['fps'])-1)/project['fps'],0.))]))
    block=None
    for t in sorted(set(ticks+[dur*i/16 for i in range(17)])):
        c=view(1080,1920,shot,t,world,cast,elapsed+t)
        a=c.look; p,points=_focus_points(shot,world,cast,z,c,t,elapsed+t,a)
        crop=[c.point(q) for q in points]
        crop_ok=all(q is not None and .033*c.width<=q[0]<=.967*c.width and .046*c.height<=q[1]<=.95*c.height for q in crop)
        if not crop_ok:
            flag('ZOOM_TARGET_CLIP','Selected head/chest/prop bounds leave the safe portrait area during the zoom. Reduce lens, adjust screen placement, or select a smaller prop part.')
        if crop and all(q is not None for q in crop):
            ys=[q[1] for q in crop];height=max(ys)-min(ys)
        else:height=None
        if block is None:block=_solid_between(world,c,p)
        pp=c.point(p)
        for cap in shot.get('captions',[]):
            if cap['start']<=t<cap['end'] and project['captions']=='burn' and pp and .70*c.height<=pp[1]<=.83*c.height:
                flag('ZOOM_CAPTION_CONFLICT','Zoom focal point overlaps the caption band at a sampled time.')
        if t==ticks[-1] and height is not None and height<c.height*.025:
            flag('ZOOM_TARGET_TOO_SMALL','Ending focal area still covers under 2.5% of frame height. If it matters to the story, use a closer setup or a larger detail.')
        if t in ticks:
            pos=c.point(a)
            captures.append(dict(t=round(t,4),lens=round(c.lens,5),target_xy=[round(q,2) for q in pos],
                   bounds_height_px=round(height,2) if height is not None else None,
                   depth_m=round(c.depth(p),3),safe_bounds=crop_ok))
    if block:flag('ZOOM_SOLID_OCCLUSION',f"The aim line crosses a solid wall of {block}. Reframe or use an actual doorway/window; inspect the rendered shot.")
    prev=None; previous_velocity=None
    # Use cadence samples over the whole shot to catch snapping from abrupt target paths.
    n=min(450,round(dur*project['fps']))
    for j in range(n+1):
        t=dur*j/max(1,n); c=view(1080,1920,shot,t,world,cast,elapsed+t)
        dx,dz,dist=c.basis
        orientation=(math.degrees(math.atan2(dx,dz)),math.degrees(math.atan2(c.look[1]-c.eye[1],dist)))
        if prev:
            step=tuple(((a-b+180.)%360.-180.)/max(1e-5,dur/max(1,n)) for a,b in zip(orientation,prev))
            if math.hypot(*step)>68. or previous_velocity and math.dist(step,previous_velocity)>29.:
                flag('ZOOM_TARGET_JERK','Target aim moves or changes velocity abruptly; ease the target path or use a stationary detail.')
            previous_velocity=step
        prev=orientation
    return notes,dict(shot=shot['id'],target=dict(target),effect='optical / fixed eye / quintic in log-lens',
                       ratio=round(z['to_lens']/shot['camera'][0]['lens'],3),samples=captures,
                       limitation='Measured aim and solid cabin crossings only; watch foliage, props, overlaps and performance in the actual cut.')
