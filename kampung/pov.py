"""Character-eye camera plus authored hand staging and a restricted wall-light receiver."""
from dataclasses import dataclass
import math
from .camera import Camera
from . import bilik,facing,timber,phone_screen,phone_layout
from .motion import ease,clamp

def viewer(shot):
    ref=shot.get('pov',{}).get('observer')
    return next((a for a in shot['actors'] if a['id']==ref),None)

def camera(original,shot,t,world,cast):
    if 'walk' in shot['pov']:
        from .pov_walk import eye
        return Camera(original.width,original.height,eye(shot,world,cast,t),original.look,
                      original.lens,original.anchor,original.near,original.center_x)
    from .character_art import joints
    a=viewer(shot);design=cast[a['id']]
    at=(max(0,t-.045),t,min(shot['duration'],t+.045))
    j=[joints(world,design,a,k,original)[0] for k in at]
    point=tuple(.22*j[0]['head'][i]+.56*j[1]['head'][i]+.22*j[2]['head'][i] for i in range(3))
    x,_,z=facing.to_vector(j[1]['head_yaw'])
    h=design['height']
    eye=(point[0]+x*.044*h,point[1]+.017*h,point[2]+z*.044*h)
    return Camera(original.width,original.height,eye,original.look,original.lens,original.anchor,
                  original.near,original.center_x)

def portable(world_spec):
    entries=world_spec.get('handheld',[])
    out={i['id']:i for i in entries}
    if len(out)!=len(entries):raise ValueError(f"{world_spec['id']}: duplicate handheld ID")
    if any(i['id'] in out for i in world_spec.get('objects',[])):
        raise ValueError(f"{world_spec['id']}: handheld and fixed object IDs must differ")
    for spec in out.values():
        if spec['kind']=='phone' and phone_layout.phone_layout(spec['screen']):
            phone_layout.verify_pages(spec['screen'],spec['id'])
        for part in spec.get('shapes',[]):
            p=part['points']
            area=abs(sum(x*v-u*y for (x,y),(u,v) in zip(p,p[1:]+p[:1])))*.5
            if area<.002:raise ValueError(f"{spec['id']}: portable custom polygon is too small or degenerate")
    return out

def _world(c,x,y,z):
    dx,dz,_=c.basis
    return c.eye[0]+x*dz+z*dx,c.eye[1]+y,c.eye[2]-x*dx+z*dz

def _stage(c,u,v,z):
    f=c.height*c.lens/z
    return (u-c.center_x)*c.width/f,(c.horizon-v*c.height)/f,z

def wall_point(world,beam):
    house=next((d for d in world.decks if d.source['id']==beam['building']),None)
    if not house or house.source['kind'] not in timber.ENCLOSURES:
        raise ValueError('POV flashlight needs a known bilik_house or timber_house wall receiver')
    u,y=beam['at']; side=beam['side'];w=bilik.width(house,side)*.5
    if not (-w+.12<u<w-.12 and .12<y<house.height-.12):
        raise ValueError('POV flashlight center is outside the physical room wall')
    if any(h.open and h.side==side and h.contains(u,y,-.09) for h in bilik.openings(house)):
        raise ValueError('POV flashlight aims into an opening, not at a solid wall panel')
    return house,bilik.p(house,side,u,y)

def solid_between(world,eye,target,leaves=None):
    # Ignore the final few centimetres: the selected receiver is a wall surface, not a blocker.
    dist=math.dist(eye,target)
    if dist<.045:return None
    q=[a+(b-a)*.043/dist for a,b in zip(target,eye)]
    if leaves:
        for id,(angle,_) in leaves.items():
            if world.doors[id].blocks(angle,eye,q):return id+'/leaf'
    for house in world.decks:
        for side,u,y in bilik.crossings(house,eye,q):
            if not .015<y<house.height-.03:continue
            if house.source['kind'] in timber.ENCLOSURES:
                if any(a.open and a.side==side and a.contains(u,y,.014) for a in bilik.openings(house)):continue
            elif side=='front' and abs(u)<house.doorway-.021 and y<min(1.89,house.height-.15)-.02:
                continue
            return house.source['id']
    return None

def _display(h,t,duration):
    start,end=h.get('show',[0,duration])
    edge=h.get('reveal',.24)
    # No animating at a boundary if the same pose arrives with the cut.
    if t<start-1e-7 or t>end+1e-7:return None
    u=ease(clamp((t-start)/edge),'smooth') if start>0. else 1.
    v=ease(clamp((end-t)/edge),'smooth') if end<duration-1e-7 else 1.
    return min(u,v)

@dataclass
class Hold:
    side:str
    item:dict
    hand:dict
    center:tuple
    origin:tuple
    aim:tuple|None
    visible:float
    c:Camera
    stage:Camera|None=None
    display:phone_screen.DisplayFrame|phone_layout.LayoutFrame|None=None
    touch:phone_screen.TouchFrame|None=None

    def point(self,dx,dy,dz=0.):
        return _world(self.stage or self.c,self.center[0]+dx,self.center[1]+dy,self.center[2]+dz)

def dimensions(item):
    k=item['kind']
    if k=='phone':return (.078,.154)
    if k=='flashlight':return (.062,.109)
    return tuple(item['size'])

def hands(shot,c,t,world,grip=None):
    p=shot.get('pov')
    if not p:return []
    if grip and 'walk' in p:
        from .pov_walk import grip_frame
        grip=grip_frame(shot,c,grip)
    holds=[]; stage=grip or c
    for h in p.get('hands',[]):
        a=_display(h,t,shot['duration'])
        if a is None:continue
        item=world.portable[h['item']]
        # Raised position is authorable in portrait units at a physical reach.
        # Translate the entire arm/object system, never detach fingers from grips.
        lower=(1-a)*.54
        x,y,z=_stage(stage,h['screen'][0],h['screen'][1]+lower,h['distance'])
        origin=_world(stage,x,y,z-.035)
        aim=None
        if item['kind']=='flashlight' and 'beam' in h:
            _,aim=wall_point(world,h['beam'])
            d=math.dist(origin,aim)
            if d>.23:origin=tuple(a+(b-a)*.176/d for a,b in zip(origin,aim))
        keys=h.get('screen_timeline',())
        screen=item.get('screen')
        display=phone_screen.sample(screen,keys,t) if screen and (keys or phone_layout.phone_layout(screen)) else None
        touch=phone_screen.touch_frame(keys,t) if keys else None
        holds.append(Hold(h['side'],item,h,(x,y,z),origin,aim,a,c,grip,display,touch))
    return sorted(holds,key=lambda q:q.center[2],reverse=True)

def lights(holds,world,leaves=None):
    out=[]
    for h in holds:
        if not h.aim or h.visible<.01:continue
        spec=h.hand['beam']
        if solid_between(world,h.origin,h.aim,leaves):continue
        # No temporal noise; brightness follows only the smooth raised grip.
        out.append(dict(spec,strength=spec['strength']*h.visible))
    return out

def verify(s,w,cast,fps,elapsed=0.):
    p=s.get('pov')
    if not p:return
    if 'zoom'in s or 'direction'in s or s['type']=='black':
        raise ValueError(f"{s['id']}: a first-person POV is the camera owner; do not combine with zoom/direction or black")
    a=viewer(s)
    if not a or cast[a['id']].get('rig')!='illustrated':
        raise ValueError(f"{s['id']}: POV observer needs a staged illustrated actor")
    if len(p['intent'].strip())<16:
        raise ValueError(f"{s['id']}: state what the observer learns in this POV")
    if 'walk' not in p and any('beam_walk' in h for h in p.get('hands',[])):
        raise ValueError(f"{s['id']}: beam_walk requires the walking POV mode")
    used=set(); ids=set()
    for h in p.get('hands',[]):
        if h['side'] in used or h['item'] in ids:raise ValueError(f"{s['id']}: use each physical hand and item once")
        used.add(h['side']);ids.add(h['item'])
        obj=w.portable.get(h['item'])
        if obj is None:raise ValueError(f"{s['id']}: missing portable item {h['item']}")
        if (h['side']=='left' and h['screen'][0]>.57) or (h['side']=='right' and h['screen'][0]<.43):
            raise ValueError(f"{s['id']}: hand crosses the torso to the wrong side")
        start,end=h.get('show',[0,s['duration']])
        duration=round(s['duration']*fps)/fps
        if not 0<=start<end<=duration+.018 or end-start<.28:
            raise ValueError(f"{s['id']}: handheld show interval must fit the shot and last 0.28 s")
        phone_screen.verify(h,obj,s,fps,start,end)
        if h.get('beam'):
            if obj['kind']!='flashlight':raise ValueError(f"{s['id']}: only a flashlight can have a beam")
            wall_point(w,h['beam'])
    from .character_art import joints
    previous=None
    for i in range(17):
        t=s['duration']*i/16
        virtual=Camera.at(1080,1920,s['camera'],t)
        if 'take' in s:
            from .take import view
            c=view(1080,1920,s,t,w,cast,elapsed+t)
        else:c=camera(virtual,s,t,w,cast)
        orient=joints(w,cast[a['id']],a,t,virtual)[0]
        dx,dz,r=c.basis
        angle=facing.from_vector(dx,dz)
        if r<.43 or abs(facing.wrap(angle-orient['head_yaw']))>76.:
            raise ValueError(f"{s['id']}: POV gaze points behind the observer or too near their eye")
        if abs(math.degrees(math.atan2(c.look[1]-c.eye[1],r)))>44.:
            raise ValueError(f"{s['id']}: POV pitch needs comfortable eye-level staging")
        if previous and solid_between(w,previous,c.eye):
            raise ValueError(f"{s['id']}: POV eye path crosses a solid cabin wall")
        previous=c.eye

def audit(project,cast,worlds,treat,elapsed=0.):
    warnings=[];records=[]; rooms={};prev=None;fps=project['fps']
    for i,s in enumerate(treat['shots']):
        p=s.get('pov')
        if p:
            key=s['world']
            if key not in rooms:
                from .world import World
                rooms[key]=World(worlds[key])
            w=rooms[key]; blocks=set(); text=set(); lean=set(); repeated=set(); start_eye=None
            motion=[]
            def say(code,msg):
                if code not in repeated:
                    repeated.add(code);warnings.append(dict(shot=s['id'],code=code,message=msg))
            if not prev or not any(a['id']==p['observer'] for a in prev['actors']):
                say('POV_CONTEXT','Consider establishing the observer or explicitly hiding who is looking before this POV.')
            afterward=treat['shots'][i+1] if i+1<len(treat['shots']) else None
            if (not afterward or not any(a['id']==p['observer'] for a in afterward['actors']) or
                'pov'in afterward and not afterward.get('continuity_reason')):
                say('POV_RETURN','Consider a return to reaction or spatial context; consecutive POVs are intentional, not automatic.')
            for j in range(15):
                t=s['duration']*(j+.5)/15
                from .zoom import view as shot_view
                from .take import grip
                c=shot_view(1080,1920,s,t,w,cast,elapsed+t)
                if start_eye is None:start_eye=list(c.eye)
                held=hands(s,c,t,w,grip(s,c,t,w,cast,elapsed+t))
                if 'walk' in p:
                    from .pov_walk import light
                    beam=light(s,c,t,w,held)
                    if j in (0,3,7,10,14):
                        motion.append(dict(t=round(t,3),eye_m=c.eye,origin_m=beam['origin'] if beam else None,
                                           axis=beam['axis'] if beam else None))
                    if beam:
                        screen=c.point(beam['body'])
                        if screen is None or not (0<=screen[0]<=c.width and 0<=screen[1]<=c.height):
                            lean.add(held[0].item['id'])
                        if solid_between(w,c.eye,beam['origin']):blocks.add(held[0].item['id'])
                    continue
                for h in held:
                    if h.visible<.70:continue
                    a,b=dimensions(h.item)
                    scale=c.pixels(h.point(0,0))
                    if scale is None:continue
                    width=a*scale;height=b*scale
                    pos=c.point(h.point(0,0))
                    if pos is None:continue
                    x,y=pos
                    if x-width*.51<c.width*.035 or x+width*.51>c.width*.965 or y-height*.51<c.height*.06 or y+height*.51>c.height*.942:
                        lean.add(h.item['id'])
                    if solid_between(w,c.eye,h.point(0,0)):
                        blocks.add(h.item['id'])
                    if h.aim and solid_between(w,h.origin,h.aim):
                        blocks.add(h.item['id']+' beam')
                    if h.item['kind']=='phone' and project['captions']=='burn' and any(q['start']<=t<q['end'] for q in s.get('captions',[])):
                        if y+height*.52>.70*c.height and y-height*.52<.835*c.height:text.add(h.item['id'])
            if blocks:say('POV_OCCLUSION','Some hand/beam samples hit a closed wall: '+', '.join(sorted(blocks)))
            if lean:say('POV_CROP','Handheld evidence touches the portrait safety margin: '+', '.join(sorted(lean)))
            if text:say('POV_PHONE_CAPTION','Phone competes with the burned caption band: '+', '.join(sorted(text)))
            records.append(dict(shot=s['id'],observer=p['observer'],intent=p['intent'],first_sample_eye=start_eye,
                                **({'walking':motion} if motion else {}),
                                items=[{'id':h['item'],'hand':h['side'],'beam_receiver':h.get('beam',{}).get('building'),
                                        **({'display_cues':phone_screen.review(h,fps)} if 'screen_timeline' in h else {})}
                                       for h in p.get('hands',[])],
                                limit='Hand and beam occlusion check uses solid cabin walls; review silhouettes and physical handoffs in pictures.'))
        prev=s;elapsed+=round(s['duration']*fps)/fps
    return warnings,records
