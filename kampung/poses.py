"""Metric pose and contact library for props in the shared Kampung Senja world.

Joint positions are (x,y,z) in metres. Camera projection happens *after* posing.
The original idle/walk and gestures remain in their existing draw pipeline.
"""
from dataclasses import dataclass
import math
from .motion import action_at,clamp,ease,mix,sample

DURATIONS={"sit_down":.89,"stand_up":.86,"lie_down":1.48,"wake":.95,
           "get_up":1.29,"crouch_down":.67,"crouch_up":.70,
           "reach_low":.69,"straighten":.64,"startle":.72}
SEAT=frozenset(("sit_down","seated","stand_up"))
BED=frozenset(("bed_sit","lie_down","sleep","wake","get_up"))
GROUND=frozenset(("ready","crouch_down","crouched","crouch_up","reach_low","reach_hold","straighten","startle"))
MOTIONS=SEAT|BED|GROUND
FURNITURE=frozenset(("bench","chair","bed"))
STATES={
 "ready":("stand","stand"),"sit_down":("stand","seat"),"seated":("seat","seat"),"stand_up":("seat","stand"),
 "bed_sit":("bed_edge","bed_edge"),"lie_down":("bed_edge","sleep"),"sleep":("sleep","sleep"),
 "wake":("sleep","awake_on_bed"),"get_up":("awake_on_bed","stand"),
 "crouch_down":("stand","crouch"),"crouched":("crouch","crouch"),"crouch_up":("crouch","stand"),
 "reach_low":("stand","reach"),"reach_hold":("reach","reach"),"straighten":("reach","stand"),
 "startle":("stand","stand"),
}

def V(a,b,s=1.):return tuple(x+y*s for x,y in zip(a,b))
def sub(a,b):return V(a,b,-1.)
def mul(a,s):return tuple(x*s for x in a)
def norm(a):return math.sqrt(sum(x*x for x in a))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def unit(a,fallback=(0.,1.,0.)):
    l=norm(a)
    return mul(a,1/l) if l>1e-7 else fallback
def lerp(a,b,t):return tuple(mix(x,y,t) for x,y in zip(a,b))
def up(y):return (0.,y,0.)

@dataclass(frozen=True)
class Support:
    obj: dict
    origin: tuple
    u: tuple
    v: tuple
    long: float
    deep: float
    top: float
    base: float

    @classmethod
    def create(cls,obj,world):
        x,z=obj["at"]
        lx,deep,top=obj["dimensions"]
        y=world.path_support(obj["at"])
        rad=math.radians(obj.get("yaw",0))
        u=math.cos(rad),0.,math.sin(rad)
        v=math.sin(rad),0.,-math.cos(rad)
        return cls(obj,(x,y,z),u,v,lx,deep,top,y)

    def at(self,u,v,y=0.):
        return V(V(V(self.origin,self.u,u),self.v,v),up(y))

    @property
    def contact_mark(self):
        x,_,z=self.at(0.,self.deep*.5+(.165 if self.obj["kind"]=="bed" else .155))
        return x,z

def active(actor,t):
    event=action_at(actor,t)
    age=max(0.,t-event['t'])
    ac=event['act']
    time=event.get('seconds',DURATIONS.get(ac,0.))
    return ac,event,age,clamp(age/time) if time else 1.

def track_limit(actor,support):
    return max(math.dist(key['at'],support.contact_mark) for key in actor['path'])

def chain(root,end,upper,lower,bend):
    """Two bone bend. Restrains extension instead of stretching an arm/leg."""
    direction=unit(sub(end,root))
    L=min(max(norm(sub(end,root)),abs(upper-lower)+.001),upper+lower-.001)
    end=V(root,direction,L)
    proj=(upper**2-lower**2+L**2)/(2.*L)
    p=unit(V(bend,direction,-dot(bend,direction)),(0.,0.,1.))
    joint=V(V(root,direction,proj),p,math.sqrt(max(0.,upper**2-proj**2)))
    return joint,end

def _keys(path,u):
    for (a,aa),(b,bb) in zip(path,path[1:]):
        if u<=b:
            w=ease((u-a)/(b-a),"smooth")
            return tuple(mix(x,y,w) for x,y in zip(aa,bb))
    return path[-1][1]

def _basis(c,face):
    dx,dz,_=c.basis
    right=(dz,0.,-dx)
    forward=(dx,0.,dz)
    f={"front":mul(forward,-1),"rear":forward,"left":mul(right,-1),"right":right}[face]
    return f,(f[2],0.,-f[0])

def _upright(ground,face,t,ac,event,u,h,c,support=None,forward=None):
    f,r=_basis(c,face)
    if support:
        f=support.v; r=support.u
    elif forward is not None:
        f=forward;r=(f[2],0.,-f[0])
    y=ground[1]
    if support:
        foot_v=support.deep*.5+.155
        floor=support.at(0.,foot_v)
        y=floor[1]
        at=floor
        back=support.deep*.5+.155
        ht=support.top
    else:
        at=ground;back=.0;ht=.0
    sitting=None
    if ac in SEAT:
        sitting={"sit_down":u,"seated":1.,"stand_up":1.-u}[ac]
    height=.488*h
    hip=V(at,up(height))
    thorax=f
    lean=.045
    wristspan=.0
    low=0.
    if sitting is not None:
        a=ease(sitting,"smooth")
        hip=V(hip,f,-back*a)
        hip=V(hip,up(mix(.488*h,ht+.052*h,a)-height))
        # Hinge forward before descent and before standing, settle upright once loaded.
        lean=.05+.41*math.sin(math.pi*sitting)
        wristspan=.05*a
    elif ac in ('crouch_down','crouched','crouch_up'):
        a=ease({"crouch_down":u,"crouched":1.,"crouch_up":1.-u}[ac],"smooth")
        hip=V(V(hip,f,-.12*h*a),up(-.235*h*a))
        lean=.058+.37*a
        wristspan=.09*a
    elif ac in ('reach_low','reach_hold','straighten'):
        a=ease({"reach_low":u,"reach_hold":1.,"straighten":1.-u}[ac],"smooth")
        hip=V(V(hip,f,-.079*h*a),up(-.184*h*a))
        lean=.05+1.22*a
        low=a
    elif ac=='startle':
        a=_keys(((0.,(0.,)),(.22,(.91,)),(.45,(.76,)),(1.,(0.,))),u)[0]
        hip=V(V(hip,f,-.069*h*a),up(-.035*h*a))
        lean=.01-.30*a
        wristspan=.21*a
    chest=V(V(hip,up(.286*h*math.cos(lean))),f,.286*h*math.sin(lean))
    head=V(V(chest,up(.132*h*math.cos(.49*lean))),f,.132*h*math.sin(.49*lean))
    shoulders=[];hands=[];elbows=[];knees=[];feet=[];heel=[];hips=[]
    for s in (-1,1):
        sh=V(chest,r,s*.096*h)
        hi=V(hip,r,s*.061*h)
        foot=V(at,r,s*.076*h)
        if support:
            foot=V(foot,up(.034*h))
        else:
            foot=V(V(foot,f,(s*.028-.006)*h),up(.034*h))
        knee,fit=chain(hi,foot,h*.239,h*.222,f)
        # Feet remain on the same floor mark; valid supports are reachable.
        if norm(sub(fit,foot))>.035*h:foot=fit
        handspec=V(V(sh,up(-.267*h+.18*h*wristspan)),f,(wristspan+.195*low+.024)*h)
        if low and s==1:
            handspec=V(V(hip,f,(.34+.050*low)*h),up(-(.28+.043*low)*h))
        elif ac=='startle':
            handspec=V(V(sh,up(-.28*h+.98*h*wristspan)),f,(.09+wristspan)*h)
        wrist_y=max(at[1]+.063, handspec[1])
        if sitting and wrist_y<support.base+support.top+.081:
            wrist_y=support.base+support.top+.081
        handspec=(handspec[0],wrist_y,handspec[2])
        el,ha=chain(sh,handspec,h*.158,h*.147,mul(f,-1.))
        hips.append(hi); shoulders.append(sh); elbows.append(el); hands.append(ha); knees.append(knee)
        feet.append(foot); heel.append(max(at[1],foot[1]-.035*h))
    return dict(hip=hip,chest=chest,head=head,hips=hips,shoulders=shoulders,hands=hands,
                elbows=elbows,knees=knees,feet=feet,heel_y=heel,up=unit(sub(head,chest)),
                f=f,r=r,closed=False,laid=0.,support=support is not None,contact='feet')

def bed_edge_support(s):
    # Same toes-on-floor mark at both ends of a rise.
    return Support(s.obj,s.at(0.,s.deep*.5-.082),s.u,s.v,s.long,.184,s.top,s.base)

def _bed(ground,face,t,ac,event,u,h,c,b):
    # Values: lay ratio, lateral travel onto mattress, feet lifted, torso awake bend.
    if ac=="bed_sit": w=(0.,0.,0.,0.)
    elif ac=="lie_down":
        w=_keys(((0.,(0.,0.,0.,0.)),(.36,(.16,.37,.63,0.)),
               (.67,(.65,.90,1.,0.)),(1.,(1.,1.,1.,0.))),u)
    elif ac=="sleep":w=(1.,1.,1.,0.)
    elif ac=="wake":
        w=_keys(((0.,(1.,1.,1.,0.)),(.30,(.86,1.,1.,.11)),
               (1.,(.31,1.,1.,.74))),u)
    else:
        if u>=.61:
            q=ease((u-.61)/.39,'smooth')
            return _upright(ground,face,t,"stand_up",event,q,h,c,
                 bed_edge_support(b))
        w=_keys(((0.,(.31,1.,1.,.74)),(.30,(.185,.83,.755,.45)),
               (.69,(.041,.31,.31,.11)),(1.,(0.,0.,0.,0.))),u/.61)
    lay,slide,lift,wake=w
    top=b.base+b.top
    f=b.v;r=b.u
    sign=-1 if b.obj.get('head_end','negative')=='negative' else 1
    tip=mul(r,sign); foot_dir=mul(tip,-1)
    edge=b.deep*.5-.082
    seat=b.at(0.,edge,b.top+.051*h)
    sleeping=b.at(0.,0.,b.top+.062*h)
    hip=lerp(seat,sleeping,slide)
    # Body rotates from upright at the edge to along the physical bed length.
    a=lay*math.pi*.5
    # Mattress contact offsets keep shoulders/head above the slab even when flat.
    spine=V(mul(tip,math.sin(a)),up(math.cos(a)),1.)
    breath=.0052*h*math.sin(t*math.tau*.39)*max(0.,(lay-.80)*5)
    chest=V(V(hip,spine,.281*h),up(breath+.018*h*lay))
    neck=V(chest,spine,.085*h)
    head=V(neck,spine,.047*h)
    if wake>0:head=V(head,up(.011*h*wake))
    spans=lerp(r,f,slide)
    legs=[]; shoulders=[]; hands=[]; elbows=[]; feet=[]; heels=[]
    for s in (-1,1):
        sh=V(chest,spans,s*.085*h)
        start=V(hip,spans,s*.057*h)
        ground_foot=b.at(s*.070*h,b.deep*.5+.165,.035*h)
        on_bed=b.at(-sign*.440*h,s*.061*h,b.top+.041*h)
        # Vertical clearance leads horizontal travel. The continuous curve is
        # reversible when leaving the bed, without a last-frame drop.
        across=ease((lift-.20)/.80,"smooth")
        foot=lerp(ground_foot,on_bed,across)
        height=mix(ground_foot[1],on_bed[1],ease(lift/.54,"smooth"))+.077*h*math.sin(math.pi*lift)
        foot=(foot[0],height,foot[2])
        bend=unit(lerp(f,up(1.),lay))
        k,fit=chain(start,foot,.239*h,.222*h,bend)
        if norm(sub(fit,foot))>.025*h:foot=fit
        relaxed=V(V(V(sh,foot_dir,.239*h),spans,(s*.047)*h),up(-.026*h*lay))
        edge_hand=V(V(hip,r,s*.13*h),f,.041*h)
        arm=lerp(edge_hand,relaxed,slide)
        arm=(arm[0],max(top+.033*h,arm[1]),arm[2])
        el,ha=chain(sh,arm,.158*h,.147*h,unit(lerp(mul(f,-1.),V(mul(spans,s),up(.31)),lay)))
        shoulders.append(sh);hands.append(ha);elbows.append(el);feet.append(foot)
        heels.append(max(foot[1]-.035*h,top if lift>=.99 else b.base))
        legs.append((start,k))
    closed=(ac=='sleep' or (ac=='lie_down' and u>.82) or (ac=='wake' and u<.31))
    return dict(hip=hip,chest=chest,head=head,hips=[i[0] for i in legs],
                shoulders=shoulders,hands=hands,elbows=elbows,knees=[i[1] for i in legs],feet=feet,
                heel_y=heels,up=unit(sub(head,chest)),f=f,r=r,closed=closed,laid=lay,support=True,
                contact='mattress' if lift>=.99 else 'feet' if lift<=.001 else 'transfer')

def pose(world,design,actor,t,c,forward=None):
    ac,event,age,u=active(actor,t)
    not_oriented=event['face']
    at=sample(actor['path'],t,'at')
    root=(at[0],world.path_support(at),at[1])
    h=design['height']
    if ac in SEAT or ac in BED or (ac=='ready' and event.get('target')):
        support=Support.create(world.objects[event['target']],world)
        if ac=='ready' and support.obj['kind']=='bed':support=bed_edge_support(support)
    else:
        support=None
    if ac in BED:out=_bed(root,not_oriented,t,ac,event,u,h,c,support)
    else:out=_upright(root,not_oriented,t,ac,event,u,h,c,support,forward)
    out.update(action=ac,view=not_oriented,height=h)
    return out
