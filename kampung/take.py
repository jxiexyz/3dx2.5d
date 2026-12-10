"""Continuous camera staging on the same physical lens and episode clock."""
from bisect import bisect_right
from math import atan2,ceil,cos,degrees,dist,exp,hypot,log,pi,sin
from dataclasses import dataclass

from .camera import Camera
from . import ghost, pov
from .facing import from_vector,rig_state,wrap


def tangent(a,b,h0,h1):
    # Non-overshooting interior tangent. Keep velocity through collinear
    # stages; stop only at a deliberate repeated pose or a real turnaround.
    if a*b<=0:return 0.
    m,n=2*h1+h0,h1+2*h0
    return (m+n)/(m/a+n/b)


def slope_values(ts, ys):
    seg=[(b-a)/(t-s) for a,b,s,t in zip(ys,ys[1:],ts,ts[1:])]
    return (0.,*(tangent(a,b,v-u,w-v) for a,b,u,v,w in zip(seg,seg[1:],ts,ts[1:],ts[2:])),0.)


def curve(ts,axes,vel,t):
    if t<=ts[0]:return axes[0]
    if t>=ts[-1]:return axes[-1]
    i=bisect_right(ts,t)-1
    h=ts[i+1]-ts[i];x=(t-ts[i])/h; y=x*x; z=y*x
    return tuple((2*z-3*y+1)*a+(z-2*y+x)*h*v+(-2*z+3*y)*b+(z-y)*h*k
                 for a,b,v,k in zip(axes[i],axes[i+1],vel[i],vel[i+1]))


def aim(shot,world,cast,target,c,t,on):
    # Use the existing metric joint/prop anchor; sample it at the stage
    # time, not every frame (that would inject a walking head's jitter).
    from .zoom import _aim
    return _aim({**shot,'zoom':{'target':target}},world,cast,t,on+t,c)


@dataclass
class Path:
    ts:tuple
    axes:tuple
    vel:tuple

    def view(self,w,h,t,shot,world,cast):
        x,y,z,yaw,pitch,range_log,lens_log,sx,sy=curve(self.ts,self.axes,self.vel,t)
        eye=(x,y,z); distance=exp(range_log)
        step=(sin(yaw)*distance,pitch*distance,cos(yaw)*distance)
        look=tuple(a+b for a,b in zip(eye,step))
        base=Camera(w,h,eye,look,exp(lens_log),sy,.19,sx)
        if 'pov' in shot:
            # Reuse the actual illustrated observer's eye origin; maintain
            # the continuous angular framing relative to that moving eye.
            actual=pov.camera(base,shot,t,world,cast)
            return Camera(w,h,actual.eye,tuple(a+b for a,b in zip(actual.eye,step)),
                          base.lens,sy,actual.near,sx)
        return base


def compile_path(shot,world,cast,on):
    times=[];axes=[]
    for k,m in zip(shot['camera'],shot['take']['stages']):
        t=k['t'];an=k.get('anchor',.47); screen=m.get('screen',[.5,an])
        base=Camera(1080,1920,tuple(k['eye']),tuple(k['look']),k['lens'],screen[1],.19,screen[0])
        eye=(pov.camera(base,shot,t,world,cast).eye if 'pov' in shot else base.eye)
        target=m.get('target')
        if target:
            point=aim(shot,world,cast,target,base,t,on)
        else:
            point=base.look
        x,y,z=(a-b for a,b in zip(point,eye))
        d=hypot(x,z)
        if d<.35:raise ValueError(f"{shot['id']}.take: eye and aim at a stage must have .35 m horizontal separation")
        th=atan2(x,z)
        if axes:th=axes[-1][3]+(th-axes[-1][3]+pi)%(2*pi)-pi
        times.append(t)
        axes.append((*base.eye,th,y/d,log(d),log(k['lens']),*screen))
    vel=tuple(zip(*(slope_values(times,y) for y in zip(*axes))))
    return Path(tuple(times),tuple(axes),vel)


def view(w,h,shot,t,world,cast,elapsed):
    # All marks and source data are fixed during a Renderer lifetime. The same
    # method also works on ad hoc review frames and at fractional timestamps.
    cache=world.__dict__.setdefault('_camera_takes',{})
    on=round(elapsed-t,8); key=(id(shot),on)
    entry=cache.get(key)
    if entry is None:
        entry=(shot,compile_path(shot,world,cast,on))
        cache[key]=entry
    return entry[1].view(w,h,t,shot,world,cast)


def grip(shot,c,t,world,cast,elapsed):
    if 'pov' not in shot or 'take' not in shot:return None
    first=view(c.width,c.height,shot,0.,world,cast,elapsed-t)
    # Eye translates with the observer, but the raised grip does not follow
    # the new sight line. Explicit grip lower/raise continues to act locally.
    look=tuple(a+b-d for a,b,d in zip(c.eye,first.look,first.eye))
    return Camera(c.width,c.height,c.eye,look,first.lens,first.anchor,.19,first.center_x)


def target_check(shot,world,cast,m,t,fps):
    target=m.get('target')
    if not target:return
    label=f"{shot['id']}.take"
    name=target['id']
    if target['kind']=='prop':
        o=world.objects.get(name)
        if o is None or (target.get('part') and (o['kind']!='authored' or
                target['part'] not in {p['id'] for p in o['parts']})):
            raise ValueError(f'{label}: no prop/part target {name}')
    else:
        actor=next((a for a in shot['actors'] if a['id']==name),None)
        if not(actor and cast[name].get('rig') in ('illustrated','apparition')) or name==shot.get('pov',{}).get('observer'):
            raise ValueError(f'{label}: target actor must be staged, illustrated, and not this POV observer')
        if ghost.is_ghost(cast[name]):
            from .ghost_stage import presentation
            show,_,_=presentation(actor,min(t,shot['duration']-1/fps),True)
            if not show:raise ValueError(f'{label}: do not target an apparition while its reveal is protected')


def verify(shot,world,cast,fps,on,door_timeline=()):
    keys=shot['camera']; marks=shot['take']['stages']; label=shot['id']+'.take'
    if shot['type']=='black' or 'zoom' in shot or 'direction' in shot:
        raise ValueError(f'{label}: cannot combine with black, zoom or direction; supported POV uses the take aim')
    if len(marks)!=len(keys) or len(keys)<2:
        raise ValueError(f'{label}: use at least two marks and pair one stage with each camera key')
    if any(k.get('ease')=='hold' for k in keys):
        raise ValueError(f'{label}: a hard hold is a jump; repeat the physical pose at two different stage times')
    dur=round(shot['duration']*fps)/fps
    if keys[-1]['t']>dur+1e-7 or any(b['t']-a['t']<max(3/fps,.11) for a,b in zip(keys,keys[1:])):
        raise ValueError(f'{label}: stick to exported shot timing and leave at least three frames between stages')
    observer=pov.viewer(shot)
    if 'pov' in shot and (not observer or cast[observer['id']].get('rig')!='illustrated'):
        raise ValueError(f'{label}: the POV observer must be staged and illustrated')
    if observer and shot['pov'].get('hands') and 'heading' not in observer:
        raise ValueError(f'{label}: pin the observer world heading for a held POV take')
    if 'pov' in shot and any(k['eye']!=keys[0]['eye'] for k in keys[1:]):
        raise ValueError(f'{label}: POV travel must be authored on the observer path, not an invented camera eye')
    for i,(k,m) in enumerate(zip(keys,marks)):
        if not m['intent'].strip():raise ValueError(f'{label}: explain the visual purpose of each stage')
        target_check(shot,world,cast,m,k['t'],fps)
        if (m.get('cue') and (i==0 or m['purpose']!='redirect')) or (m.get('hide_before') and not (m.get('target') and m.get('cue'))):
            raise ValueError(f'{label}: route a cue to a later redirect; protected pre-cue framing needs a real target and cue')
    path=compile_path(shot,world,cast,on)
    prev=None
    from . import place
    moving={i['building'] for i in door_timeline if i['world']==shot['world']}
    fixed={key:(leaf.initial,0.) for key,leaf in world.doors.items() if key not in moving}
    for n in range(min(1200,round(dur*fps))+1):
        t=dur*n/max(1,min(1200,round(dur*fps)))
        c=path.view(1080,1920,t,shot,world,cast)
        if c.eye[1]-world.path_support(c.eye[::2],continuous=True)<.08:
            raise ValueError(f'{label}: physical camera eye goes below its local support')
        if world.landform and world.landform.wet(c.eye[::2]) and c.eye[1]<world.landform.water.level+.17:
            raise ValueError(f'{label}: physical camera eye goes into water')
        for h in world.neighbors.values():
            if h.floor-.08<c.eye[1]<h.floor+h.height+h.rise+.10 and place.contains(h.occupied,c.eye[::2]):
                h.fail(f"{shot['id']} puts the actual take eye inside a background shell")
        if prev:
            if pov.solid_between(world,prev.eye,c.eye,fixed):
                raise ValueError(f'{label}: continuous eye path crosses a solid room wall or known closed door')
        prev=c


def cue_time(spec,s,fps,on,dialogue,schedule):
    k=spec['kind'];ident=s['id']
    if k=='beat':return spec['at'],'authored beat'
    if k=='caption_word':
        caps=s.get('captions',[]); i=spec['caption'];j=spec['word']
        if i<len(caps) and j<len(caps[i].get('words',())):
            word=caps[i]['words'][j]
            return word['t'],f"authored caption word: {word['text']}"
        raise ValueError(f'{ident}.take: caption-word trigger requires an explicit word time, not estimated karaoke')
    if k=='gaze':
        a=next((x for x in s['actors'] if x['id']==spec['actor']),None)
        i=spec['action']
        if a and i<len(a['acting']) and a['acting'][i]['act']=='look' and a['acting'][i].get('target'):
            return a['acting'][i]['t'],f"staged gaze by {spec['actor']}"
        raise ValueError(f'{ident}.take: gaze trigger must reference an authored look with an actual target')
    q=next((q for q in schedule if q['id']==spec['id']),None)
    if q:
        a=q['first_frame']/fps-on;b=q['end_frame_exclusive']/fps-on
        source='bound screenplay line'
    else:
        q=next((q for q in (dialogue or {}).get('lines',[]) if q['id']==spec['id'] and q['shot']==ident),None)
        if not q:raise ValueError(f'{ident}.take: unknown staged dialogue/narration cue {spec["id"]}')
        a,b=q['start'],q['end']; source='authored dialogue line'
    t=a+spec.get('offset',0.)
    if not (0<=t<min(b,s['duration'])):
        raise ValueError(f'{ident}.take: cue offset lands outside the spoken line or this shot')
    return t,source


def cues(project,cast,worlds,treatment,dialogue=None,schedule=()):
    from .world import World
    fps=project['fps'];on=0.;out={}
    rooms={}
    for s in treatment['shots']:
        length=round(s['duration']*fps)
        for i,m in enumerate(s.get('take',{}).get('stages',())):
            if not m.get('cue'):continue
            spec=m['cue'];t,source=cue_time(spec,s,fps,on,dialogue,schedule)
            start=s['camera'][i-1]['t']
            if start<t-1e-6 or start-t>.65:
                raise ValueError(f"{s['id']}.take: start the transition at/after its cue, within .65 s")
            if spec['kind']=='gaze' or m.get('hide_before'):
                wid=s['world']
                if wid not in rooms:rooms[wid]=World(worlds[wid])
                w=rooms[wid]
            if spec['kind']=='gaze':
                a=next(a for a in s['actors'] if a['id']==spec['actor'])
                target=m.get('target',{})
                if target.get('id')!=a['acting'][spec['action']].get('target'):
                    raise ValueError(f"{s['id']}.take: camera redirect does not match the character's authored gaze target")
                before=max(0.,t-.07)
                after=min(max(start,t+.19),s['camera'][i]['t'])
                v=view(1080,1920,s,after,w,cast,on+after)
                prior=rig_state(a,before,view(1080,1920,s,before,w,cast,on+before))
                state=rig_state(a,after,v)
                p=aim(s,w,cast,target,v,after,on)
                yaw=from_vector(p[0]-state['at'][0],p[2]-state['at'][1])
                if abs(wrap(yaw-state['head']))>24 or abs(wrap(state['head']-prior['head']))<5:
                    raise ValueError(f"{s['id']}.take: the head must visibly turn toward the named gaze target; author a glance or head keys")
            if m.get('hide_before'):
                for f in range(min(length,ceil(t*fps-1e-7))):
                    at=f/fps
                    c=view(1080,1920,s,at,w,cast,on+at)
                    p=c.point(aim(s,w,cast,m['target'],c,at,on))
                    if p and 0<=p[0]<=c.width and 0<=p[1]<=c.height:
                        raise ValueError(f"{s['id']}.take: protected target center already projects inside picture before its cue (frame {f})")
            out.setdefault(s['id'],[]).append(dict(stage=i,cue_time=round(t,4),source=source,move_start=start,
                              arrive=s['camera'][i]['t'],checked_center_only=bool(m.get('hide_before'))))
        on+=length/fps
    return out


def audit(project,cast,worlds,treatment,events):
    from .world import World
    from .zoom import _focus_points
    warns=[];out=[];rooms={};on=0.;fps=project['fps']
    for s in treatment['shots']:
        if 'take' in s:
            wid=s['world']
            if wid not in rooms:rooms[wid]=World(worlds[wid])
            w=rooms[wid];samples=[]
            def issue(code,message):
                if not any(q['shot']==s['id'] and q['code']==code for q in warns):
                    warns.append(dict(shot=s['id'],code=code,message=message))
            first_eye=None
            for k,m in zip(s['camera'],s['take']['stages']):
                t=k['t'];c=view(1080,1920,s,t,w,cast,on+t)
                if first_eye is None:first_eye=c.eye
                record=dict(t=t,purpose=m['purpose'],intent=m['intent'],lens=round(c.lens,4),eye_m=c.eye,
                            eye_travel_m=round(dist(first_eye,c.eye),3))
                if target:=m.get('target'):
                    p=aim(s,w,cast,target,c,t,on)
                    _,edges=_focus_points(s,w,cast,{'target':target},c,t,on+t,p)
                    pixels=[c.point(j) for j in edges]
                    record.update(target=target,target_pixel=c.point(p),depth_m=round(c.depth(p),3))
                    if any(q is None or not (.028*c.width<=q[0]<=.972*c.width and .032*c.height<=q[1]<=.962*c.height)
                           for q in pixels) and not m.get('allow_crop'):
                        issue('TAKE_TARGET_CROP','A named stage target leaves the safe portrait area. Select a smaller prop part or justify close framing.')
                    if pov.solid_between(w,c.eye,p):
                        issue('TAKE_TARGET_WALL','A stage aim hits a known solid wall. Set an actual aperture or reframe and inspect real playback.')
                samples.append(record)
            prev=None
            for f in range(min(1500,round(s['duration']*fps))+1):
                t=s['duration']*f/max(1,min(1500,round(s['duration']*fps)))
                c=view(1080,1920,s,t,w,cast,on+t);dx,dz,r=c.basis
                now=(degrees(atan2(dx,dz)),degrees(atan2(c.look[1]-c.eye[1],r)))
                if prev and max(abs(wrap(i-j)) for i,j in zip(now,prev))>100*s['duration']/max(1,min(1500,round(s['duration']*fps))):
                    issue('TAKE_FAST_AIM','Turn is very fast at this cadence; leave a readable bridge and inspect the phone cut.')
                prev=now
            out.append(dict(shot=s['id'],camera='one C1 perspective path; no sub-edits',stages=samples,
                            cues=events.get(s['id'],[]),
                            limits='Anchors and known solid surfaces, not a pixel or semantic guarantee; inspect motion, occlusion and readability.'))
        on+=round(s['duration']*fps)/fps
    return warns,out
