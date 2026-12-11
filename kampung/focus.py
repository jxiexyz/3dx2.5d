"""Deterministic, opt-in lens focus over the actual edit and metric scene."""
from bisect import bisect_right
from dataclasses import dataclass
import math
from . import ghost, ghost_stage
from .motion import clamp
from .zoom import quintic, view, _prop
from .take import cue_time

# aperture, total sharp band (metres), strength, radius cap px at 1920h
PROFILES = {
    'establishing': (8.0, 6.0, .30, 6.),
    'wide':         (5.6, 2.2, .52, 10.),
    'medium':       (3.5, .95, .72, 16.),
    'dialogue':     (3.5, .85, .76, 16.),
    'close':        (2.8, .55, .86, 20.),
    'extreme_close':(2.2, .27, .90, 22.),
    'pov':          (4.0, .84, .64, 14.),
    'horror':       (2.8, .67, .88, 20.),
}
LOOK = {'kind':'look'}


def optics(spec):
    a,band,strength,radius=PROFILES[spec['profile']]
    return dict(aperture=spec.get('aperture',a),band=spec.get('range_m',band),
                strength=spec.get('intensity',strength),radius=spec.get('max_radius_px',radius),
                quality=spec.get('quality','final'),bokeh=spec.get('bokeh',.12))


def width_at(z, f, lens, settings, height=1920):
    """Same bounded reciprocal-depth CoC as the fullscreen gather, in pixels."""
    r=settings['band']*.5
    lo=max(.25,f-r)
    hi=max(lo+.001,f+r)
    gap=max(0.,1/max(.22,z)-1/lo,1/hi-1/max(.22,z))
    return height/1920*min(settings['radius'],
        82.*gap*settings['strength']*(2.8/settings['aperture'])*clamp(lens/.85,.6,1.85))


def named(kind,ident):
    return dict(kind=kind,id=ident)


def infer_target(shot,actors,objects):
    watch=shot.get('coverage',{}).get('watch')
    if watch and watch['kind'] in ('actor','prop'):return watch
    k=shot.get('focus')
    if k in actors:return named('actor',k)
    if k in objects:
        return {**named('prop',k),**({'part':shot['focus_part']} if 'focus_part' in shot else {})}
    return shot.get('direction',{}).get('target')


def limits(narrative, binding, fps):
    if not narrative or not binding:return {}
    releases=binding[0]['release']; frames=binding[2]
    ret={}
    for g in narrative.get('guards',()):
        if g['when']!='hold_to_reveal':continue
        t=g['target']; key=(t['kind'],t['id']); beat=releases.get(g['fact'])
        when=frames[beat]['frame']/fps if beat in frames else math.inf
        ret[key]=max(ret.get(key,0.),when)
    return ret


@dataclass(frozen=True)
class Rack:
    at: float
    duration: float
    target: dict
    ease: str
    reason: str


class ShotFocus:
    def __init__(self,shot,world,cast,fps,on,dialogue,schedule,releases):
        self.shot,self.cast,self.world,self.fps,self.on=shot,cast,world,fps,on
        self.releases=releases
        self.duration=round(shot['duration']*fps)/fps
        self.actors={a['id']:a for a in shot['actors']}
        self.observer=shot.get('pov',{}).get('observer')
        self.spec=spec=shot['focus_depth']
        self.settings=optics(spec)
        self.mode=spec.get('auto')
        self.label=f"{shot['id']}.focus_depth"
        self.base=spec.get('target',LOOK)
        self._validate(self.base,0.)
        self.racks=[]
        previous=-1.
        for row in spec.get('racks',()):
            spec_cue=row.get('cue')
            try:
                at,source=cue_time(spec_cue,shot,fps,on,dialogue,schedule) if spec_cue else (row['at'],'authored time')
            except ValueError as exc:
                raise ValueError(f"{self.label}: {exc}") from exc
            span=row['duration']
            if (at<max(0.,previous)-1.e-7 or at+span>self.duration+1.e-7 or
                span<max(.16,4./fps)-1.e-7):
                raise ValueError(f'{self.label}: racks must be ordered, non-overlapping, and fit the actual shot with at least four frames')
            who=row['target']
            self._validate(who,at)
            self.racks.append(Rack(at,span,who,row.get('ease','smooth'),source))
            previous=at+span
        if self.mode and self.racks:
            raise ValueError(f'{self.label}: choose measured auto cues or authored racks, not competing lens owners')
        if self.mode!='gaze' and 'observer' in spec:
            raise ValueError(f'{self.label}: observer belongs to auto: gaze')
        self.watcher=spec.get('observer',self.observer)
        if self.mode=='gaze' and (not self.watcher or self.watcher not in self.actors or ghost.is_ghost(cast[self.watcher])):
            raise ValueError(f'{self.label}: gaze needs an actual staged human observer')
        self.signal=self._signals(dialogue,schedule) if self.mode else []
        self.scheduled=self._auto() if self.mode else self.racks
        self.times=tuple(r.at for r in self.scheduled)
        if self.mode is None:self._verify_trajectory()

    def _verify_trajectory(self):
        items=[Rack(0.,0.,self.base,'linear','initial'),*self.racks]
        for i,item in enumerate(items):
            q=item.target
            if q['kind'] in ('look','distance'):continue
            end=items[i+1].at+items[i+1].duration if i+1<len(items) else self.duration
            ticks={item.at+(end-item.at)*n/12 for n in range(13)}
            ticks.update(k['t'] for k in self.shot['camera'] if item.at<=k['t']<=end)
            for t in ticks:
                c=self.camera(t);point=self._point(q,t,c,{})
                if c.depth(point)<.23:
                    raise ValueError(f'{self.label}: target crosses the camera near plane during the authored track')

    def _available(self,target,t,for_auto=False):
        ident=target.get('id');k=target['kind']
        if k=='actor':
            actor=self.actors.get(ident)
            if not actor or ident==self.observer:return False
            if ghost.is_ghost(self.cast[ident]):
                q=actor.get('apparition')
                if for_auto or not(q and q['stage']=='reveal'):
                    return False
                if t<ghost_stage.disclosure_frame(q,self.fps)/self.fps-1.e-7:
                    return False
        if k=='prop':
            o=self.world.objects.get(ident)
            if not o or target.get('part') and (o['kind']!='authored' or target['part'] not in {p['id'] for p in o['parts']}):
                return False
        return self.on+t>=self.releases.get((k,ident),0.)-1.e-7

    def _validate(self,target,t):
        if not self._available(target,t):
            raise ValueError(f"{self.label}: unavailable (missing, off-camera POV observer, or reveal protected) target {target.get('id',target['kind'])}")
        p=self._point(target,t,self.camera(t),{})
        if p is not None and self.camera(t).depth(p)<.23:
            raise ValueError(f"{self.label}: marker or subject must start beyond the camera near plane")

    def camera(self,t):
        return view(1080,1920,self.shot,t,self.world,self.cast,self.on+t)

    def _point(self,target,t,c,moved):
        k=target['kind']
        if k=='look':return c.look
        if k=='marker':return target['point']
        if k=='distance':return None
        ident=target['id'];elapsed=self.on+t
        if k=='prop':return _prop(self.world,moved.get(ident,self.world.objects[ident]),target,elapsed)
        d=self.cast[ident];actor=self.actors[ident];anchor=target.get('anchor','head')
        if ghost.is_ghost(d):return ghost.anchors(self.world,d,actor,t,elapsed)[anchor]
        from .character_art import joints
        return joints(self.world,d,actor,t,c)[0][anchor]

    def _visible(self,target,t):
        c=self.camera(t)
        p=self._point(target,t,c,{})
        q=c.point(p) if p is not None else None
        if not q or not(.025*c.width<=q[0]<=.975*c.width and .02*c.height<=q[1]<=.97*c.height):
            return False
        # Conservative structural occlusion only; e.g. foliage isn't ray-traced.
        from .pov import solid_between
        fixed={k:(v.initial,0.) for k,v in self.world.doors.items()}
        return not solid_between(self.world,c.eye,p,fixed)

    def _signals(self,dialogue,schedule):
        signals=[]
        def note(a,b,q,reason):
            a=max(0.,a,self.releases.get((q['kind'],q.get('id')),0.)-self.on)
            b=min(self.duration,b)
            if b-a>=.22 and self._available(q,a,for_auto=True):
                signals.append((a,b,q,reason))
        if self.mode=='story':
            target=infer_target(self.shot,self.actors,self.world.objects)
            if not target:
                candidates=[k for k in self.actors if self._available(named('actor',k),0.,for_auto=True)]
                if len(candidates)==1:target=named('actor',candidates[0])
            if target:note(0.,self.duration,target,'authored story subject')
        elif self.mode=='dialogue':
            rows={(row['id'],row['speaker']):row for row in (dialogue or {}).get('lines',()) if row['shot']==self.shot['id']}
            manual={row.get('viseme_line') for row in schedule if row['channel'] in ('dialogue','offscreen_dialogue')}
            for v in rows.values():
                if v['id'] not in manual and v.get('visibility','onscreen')!='offscreen':
                    note(v['start'],v['end'],named('actor',v['speaker']),'local dialogue cue '+v['id'])
            for v in schedule:
                if v['channel']!='dialogue' or v.get('display')=='written_only':continue
                if v.get('viseme_line') and rows.get((v['viseme_line'],v['speaker']),{}).get('visibility')=='offscreen':continue
                for span in v.get('shot_spans',()):
                    if span['shot']==self.shot['id']:
                        note(span['first_frame']/self.fps-self.on,span['end_frame_exclusive']/self.fps-self.on,
                             named('actor',v['speaker']),'screenplay dialogue '+v['id'])
        elif self.mode=='gaze':
            actions=self.actors[self.watcher]['acting']
            for n,v in enumerate(actions):
                if v['act']!='look' or not v.get('target'):continue
                who=v['target']; kind='actor' if who in self.actors else 'prop'
                q=named(kind,who)
                end=actions[n+1]['t'] if n+1<len(actions) else self.duration
                note(v['t'],end,q,'authored gaze '+self.watcher)
        return signals

    def _auto(self):
        """Compile a causal per-shot decision track without render-history state."""
        boundaries=sorted({v for a,b,_,_ in self.signal for v in (a,b)})
        ret=[]; old=self.base; free=0.
        for a,b in zip(boundaries,boundaries[1:]):
            # An unresolved overlapping pair, gap, very short cue or rejected
            # offscreen speaker cannot kick the focus to a new plane.
            active={tuple(sorted(q.items())):(q,why) for x,y,q,why in self.signal if x<=a+1.e-7 and y>=b-1.e-7}
            if len(active)!=1:continue
            target,reason=next(iter(active.values()))
            if old==target:continue
            initial=a<=1.e-7
            start=max(free,a+(.0 if initial else .10))
            span=.34
            if start+(.18 if initial else span)>b+1.e-7 or not self._visible(target,start):continue
            if initial:span=0.
            ret.append(Rack(start,span,target,'smooth',reason))
            old=target;free=start+span
        return ret

    def depth(self,target,t,c,moved):
        if target['kind']=='distance':return target['metres']
        # Weighted camera-depth track follows the real head/controller but
        # damps footstep-scale nods. The symmetric neighbourhood is only
        # geometric smoothing; target selection itself never anticipates.
        sample=lambda u,vc,props:max(.24,min(160.,vc.depth(self._point(target,u,vc,props))))
        center=sample(t,c,moved)
        if target['kind']!='actor':return center
        left=max(0.,t-.065);right=min(self.duration,t+.065)
        # Do not sample poses on the other side of an embargo or emergence.
        if not self._available(target,left):left=t
        return .64*center+.18*sample(left,c,moved)+.18*sample(right,c,moved)

    def state(self,t,c,moved=None):
        moved=moved or {}
        i=bisect_right(self.times,t)
        from_target=self.base if i<2 else self.scheduled[i-2].target
        if i==0:return self.depth(self.base,t,c,moved),self.base,0.
        row=self.scheduled[i-1]
        dest=self.depth(row.target,t,c,moved)
        u=clamp((t-row.at)/row.duration) if row.duration else 1.
        if u>=1.:return dest,row.target,1.
        if row.ease=='smooth':u=quintic(u)
        if row.ease=='ease_in_out':u=u*u*(3.-2.*u)
        before=self.depth(from_target,t,c,moved)
        return 1./((1.-u)/before+u/dest),row.target,u

    def frame(self,t,c,moved=None):
        focus,_,_=self.state(t,c,moved)
        return {**self.settings,'focus':focus}

    def review(self):
        s=self.shot
        samples=[]; issues=[]
        for t in sorted({0.,max(0.,self.duration-1./self.fps),
                         *(k.at for k in self.scheduled),*(k.at+k.duration*.5 for k in self.scheduled),
                         *(min(k.at+k.duration,self.duration-1./self.fps) for k in self.scheduled)}):
            c=self.camera(t);z,target,u=self.state(t,c)
            samples.append(dict(t=round(t,4),focus_m=round(z,4),target=target,mix=round(u,3),
                                near_px=round(width_at(max(.24,z*.52),z,c.lens,self.settings),2),
                                far_px=round(width_at(min(200.,z*3),z,c.lens,self.settings),2)))
        held=any(q==self.base and self._visible(q,a) for a,_,q,_ in self.signal)
        if self.mode and not self.scheduled and not held:
            issues.append(dict(shot=s['id'],code='DOF_AUTO_HELD',
                               message='No unambiguous, readable authored focus cue; using the fallback held lens target.'))
        for t in (0.,self.duration*.45,max(0.,self.duration-1./self.fps)):
            c=self.camera(t);_,target,u=self.state(t,c)
            if target['kind'] in ('actor','prop','marker') and (t==0. or u>=.999) and not self._visible(target,t):
                issues.append(dict(shot=s['id'],code='DOF_TARGET_FRAMING',
                                   message='Named focus target is out of the sampled view or apparently blocked. Inspect native stills and watch the shot.'))
                break
        return issues,dict(shot=s['id'],profile=self.spec['profile'],auto=self.mode,base=self.base,optics=self.settings,
            racks=[dict(at=round(x.at,4),duration=x.duration,target=x.target,ease=x.ease,reason=x.reason) for x in self.scheduled],
            samples=samples,limits='Author cue and geometric checks only; no semantic recognition, aperture simulation, or translucent depth reconstruction.')


def compile(project,cast,worlds,treat,dialogue=None,schedule=(),controls=None,binding=None):
    from .world import World
    fps=project['fps']; result={}; clock=0.
    embargo=limits(controls,binding,fps); locations={}
    for shot in treat['shots']:
        spec=shot.get('focus_depth')
        if spec:
            if project.get('renderer')!='threejs' or shot['type']=='black':
                raise ValueError(f"{shot['id']}.focus_depth: requires an actual renderer: threejs picture")
            key=shot['world']
            if key not in locations:
                raw=worlds[key];locations[key]=raw if isinstance(raw,World) else World(raw)
            result[shot['id']]=ShotFocus(shot,locations[key],cast,fps,clock,dialogue,schedule,embargo)
        clock+=round(shot['duration']*fps)/fps
    return result
