"""A stable eye dolly along the observer's supported route, plus a held light."""
from math import atan2,cos,dist,hypot,pi,sin,sqrt
from .motion import clamp,distance,action_at
from . import pov
from .camera import Camera


def enabled(shot):
    return 'walk' in shot.get('pov',{})


def run(keys,field,t):
    # The unbroken camera interpolator gives the walking path/aim the same
    # continuous velocities, without using the rig's per-step head bounce.
    from .take import curve,slope_values
    ts=tuple(k['t'] for k in keys); axes=tuple(k[field] for k in keys)
    vel=tuple(zip(*(slope_values(ts,y) for y in zip(*axes))))
    return curve(ts,axes,vel,t)


def eye(shot,world,cast,t):
    a=pov.viewer(shot);marks=a['path'];h=cast[a['id']]['height']
    x,z=run(marks,'at',t)
    samples=[run(marks,'at',max(0.,min(shot['duration'],t+f))) for f in (-.095,-.0475,0.,.0475,.095)]
    y=sum(world.path_support(q,continuous=True)*u for q,u in zip(samples,(.09,.22,.38,.22,.09)))
    return x,y+.94*h,z


def unit(v):
    length=sqrt(sum(a*a for a in v))
    if length<1e-8:return (0.,0.,1.)
    return tuple(a/length for a in v)


def delta(a,b):return tuple(x-y for x,y in zip(a,b))
def push(a,b,f):return tuple(x+y*f for x,y in zip(a,b))


def grip_frame(shot,c,neutral):
    # The upper arm partly follows a deliberate turn, but does not stay
    # attached to a fixed screen coordinate while the body walks.
    ax,az,_=neutral.basis
    bx,bz,_=c.basis
    yaw=atan2(ax,az)
    delta_yaw=(atan2(bx,bz)-yaw+pi)%(2*pi)-pi
    yaw+=max(-.36,min(.36,delta_yaw*.64))
    slope=neutral.look[1]-neutral.eye[1]
    length=neutral.basis[2]
    look=push(c.eye,(sin(yaw),slope/length,cos(yaw)),length)
    return Camera(c.width,c.height,c.eye,look,neutral.lens,neutral.anchor,c.near,neutral.center_x)


def light(shot,c,t,world,held,leaves=None):
    cfg=next((h for h in held if 'beam_walk' in h.hand),None)
    if cfg is None:return None
    a=pov.viewer(shot);b=cfg.hand['beam_walk']
    s=clamp(dist(run(a['path'],'at',t-.055),run(a['path'],'at',t+.055))/.11/.9)
    # Distance-driven, restrained grip motion only; the eye never gets this.
    cycle=distance(a['path'],t)*pi/max(.28,a.get('step_m',.35))
    gain=s*shot['pov']['walk'].get('wrist_sway',.45)
    dx,dz,_=(cfg.stage or c).basis
    across=(dz,0.,-dx)
    hand=cfg.point(.018*sin(cycle)*gain,.020*cos(cycle)*gain)
    aim=run(b['keys'],'look',t) if b.get('keys') else c.look
    direction=unit(delta(aim,hand))
    direction=unit(push(push(direction,across,.026*sin(cycle)*gain),(0.,1.,0.),.022*cos(cycle)*gain))
    tip=push(hand,direction,.121)
    blocked=bool(pov.solid_between(world,c.eye,tip,leaves))
    return dict(side=cfg.side,body=hand,origin=tip,axis=direction,color=cfg.item['color'],
                power=0. if blocked else b['strength']*cfg.visible,
                reach=b.get('range',9.5),angle=b.get('half_angle',15.),visible=cfg.visible)


def verify(shot,world,cast,fps):
    if not enabled(shot):return
    label=shot['id']+'.pov.walk'
    a=pov.viewer(shot)
    hs=shot['pov'].get('hands',[])
    if 'take' not in shot:
        raise ValueError(f'{label}: use the continuous take so the walk never needs camera shake or cut staging')
    if not a or a.get('contact')!='terrain' or len(a['path'])<2 or not any(e['act']=='walk' for e in a['acting']):
        raise ValueError(f'{label}: stage an illustrated observer with terrain contact and an actual walk path')
    if len(hs)!=1 or 'beam_walk' not in hs[0] or 'beam' in hs[0] or world.portable.get(hs[0]['item'],{}).get('kind')!='flashlight':
        raise ValueError(f'{label}: use one real held flashlight with beam_walk, not the fixed wall beam')
    h=hs[0];b=h['beam_walk'];keys=b.get('keys',[]);d=shot['duration']
    if keys and (keys[0]['t']!=0 or keys[-1]['t']>d or any(y['t']-x['t']<.16 for x,y in zip(keys,keys[1:]))):
        raise ValueError(f'{label}: put aim keys in shot time, starting at zero, at least 0.16 s apart')
    n=round(d*fps)
    travel=0.;prior=None
    from .take import view,grip
    for f in range(n+1):
        t=min(d,f/fps);c=view(1080,1920,shot,t,world,cast,t)
        if world.landform and world.landform.terrain and not world.landform.terrain.includes(c.eye[::2]):
            raise ValueError(f'{label}: keep the observer route inside supported terrain')
        if world.landform and world.landform.wet(c.eye[::2]) and not(world.landform.bridge and
                                                                    world.landform.bridge.support(c.eye[::2]) is not None):
            raise ValueError(f'{label}: the walking observer crosses water without a deck')
        if prior is not None:
            step=dist(prior.eye[::2],c.eye[::2]);travel+=step
            if step*fps>2.55:
                raise ValueError(f'{label}: slow the route to a deliberate walk, not a sprint or teleport')
            if step*fps>.15 and action_at(a,t)['act']!='walk':
                raise ValueError(f'{label}: walking travel conflicts with the current supported pose')
            if abs(c.eye[1]-prior.eye[1])*fps>1.85:
                raise ValueError(f'{label}: smooth the sharp support height change on the walking route')
        for o in world.objects.values():
            if o['kind']=='house':
                dx,dz=(x-y for x,y in zip(c.eye[::2],o['at']))
                wid,depth,_=o.get('dimensions',[3.5,2.6,2.45])
                if abs(dx)<wid*.5+.14 and abs(dz)<depth*.5+.14:
                    raise ValueError(f'{label}: the observer walks into the closed conventional house {o["id"]}')
        prior=c
        held=pov.hands(shot,c,t,world,grip(shot,c,t,world,cast,t))
        beam=light(shot,c,t,world,held)
        if beam is None:continue
        u=c.basis
        if u[0]*beam['axis'][0]+u[1]*beam['axis'][2]<.29:
            raise ValueError(f'{label}: beam points too far sideways or backwards for the held grip')
        # The illuminated receiver can be out of picture for a moment but the
        # grip must start in front of the eye, not clip through a near plane.
        if c.depth(beam['body'])<c.near+.035 or c.depth(beam['origin'])<c.near+.04:
            raise ValueError(f'{label}: give the hand and lens enough foreground clearance')
    if travel<.5:raise ValueError(f'{label}: this option is for a walk; use the standing held POV for a locked eye')
