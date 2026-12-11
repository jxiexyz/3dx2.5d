"""Distance-driven step marks on the real authored ground, not a blanket lift."""
from math import floor,sin,pi,sqrt,dist
from .motion import sample,distance,clamp,ease
from .poses import unit,mul,V,up,lerp,chain,active,MOTIONS

def want(actor,t):
    return actor.get('contact')=='terrain' and active(actor,t)[0] not in MOTIONS

def along(keys,d):
    path=[p['at'] for p in keys]
    for a,b in zip(path,path[1:]):
        l=dist(a,b)
        if l<1e-7:continue
        if d<=l:return lerp(a,b,clamp(d/l))
        d-=l
    return tuple(path[-1])

def tangent(keys,d,fallback):
    x,z=along(keys,d-.045);y,w=along(keys,d+.045)
    return unit((y-x,0.,w-z),fallback)

def foot(world,keys,d,phase,spacing,h,side,fallback,back=False,*,run=False):
    lead=spacing*phase
    q=(d+lead)/(2*spacing)
    cycle=floor(q);u=q-cycle
    base=cycle*2*spacing-lead
    # Hold an exact world mark during stance. Curve only the foot that has released.
    def pin(s):
        x,z=along(keys,s); f=tangent(keys,s,mul(fallback,-1.) if back else fallback)
        if back:f=mul(f,-1.)
        r=(f[2],0.,-f[0]);x+=side*.069*h*r[0];z+=side*.069*h*r[2]
        return x,world.path_support((x,z)),z
    stance=.45 if run else .60
    length=.47 if run else .57
    L=pin(base+spacing*length)
    if u<=stance:return L,True
    R=pin(base+spacing*(2.+length))
    e=ease((u-stance)/(1.-stance),'smooth')
    arc=sin(e*pi)
    x,_,z=lerp(L,R,e)
    y=L[1]*(1-e)+R[1]*e+(.118 if run else .059)*h*arc
    midpoint=world.path_support((x,z))
    if 0.<e<1. and y<midpoint+.009: y=midpoint+.009+.017*h*arc
    return (x,y,z),False

def placed_foot(world,at,f,h,side):
    r=(f[2],0.,-f[0]);x=at[0]+r[0]*side*.069*h; z=at[1]+r[2]*side*.069*h
    return x,world.path_support((x,z)),z

def orient_foot(world,actor,t,c,info,idx,spacing,h):
    from .facing import to_vector
    side=(-1.,1.)[idx]
    turn=info.get('turn')
    at=info['at'];keys=actor['path']
    old_yaw=turn['initial'] if turn else info['body']
    start=turn['start'] if turn else info['event']['t']
    fallback=to_vector(old_yaw)
    mark=placed_foot(world,at,fallback,h,side)
    if info['walk_history'] and len(keys)>1:
        d=distance(keys,start)
        before,fixed=foot(world,keys,d,idx,spacing,h,side,fallback,info.get('back',False),
                          run=info.get('running',False))
        if fixed:mark=before
        else:
            settle=1. if turn else ease((t-start)/.18,'smooth')
            # Finish the last swinging foot without moving the planted foot.
            x,_,z=lerp(before,mark,settle)
            y=(1-settle)*before[1]+settle*world.path_support((x,z))
            mark=(x,y,z)
            if not turn:return mark,settle>=.999
    if not turn:return mark,True
    go=turn['phase']
    # A near about-face uses two consecutive shorter steps. This prevents the
    # first toe going to exactly the floor mark of the other foot at 180 degrees.
    rounds=2 if abs(turn['rotation'])>125. else 1
    j=min(rounds-1,int(go*rounds))
    start_angle=turn['initial']+turn['rotation']*j/rounds
    delta=turn['rotation']/rounds
    if j:mark=placed_foot(world,at,to_vector(start_angle),h,side)
    go=go*rounds-j
    first=1 if turn['rotation']<0 else 0
    slot0,slot1=(.055,.49) if idx==first else (.51,.95)
    u=clamp((go-slot0)/(slot1-slot0))
    if u<=0.:return mark,True
    target=placed_foot(world,at,to_vector(start_angle+delta),h,side)
    if u>=1.:return target,True
    e=ease(u,'smooth')
    mid=lerp(mark,target,e)
    # Small outer arc keeps feet from passing through the ankle of the planted leg.
    outer=to_vector(start_angle+delta*e)
    r=(outer[2],0.,-outer[0]);arc=sin(pi*e)
    x=mid[0]+r[0]*side*.033*h*arc
    z=mid[2]+r[2]*side*.033*h*arc
    y=max(mid[1],world.path_support((x,z)))+.033*h*arc
    return (x,y,z),False

def pose(world,design,actor,t,c,orientation=None):
    act,event,age,u=active(actor,t)
    h=design['height'];face=event['face']
    dx,dz,_=c.basis
    fx={'front':(-dx,0,-dz),'rear':(dx,0,dz),'right':(dz,0,-dx),'left':(-dz,0,dx)}[face]
    keys=actor['path']
    at=sample(keys,t,'at')
    current=distance(keys,t)
    fx=tangent(keys,current,fx)
    if orientation:
        from .facing import to_vector
        fx=to_vector(orientation['body'])
    right=(fx[2],0.,-fx[0])
    from .character_v3 import modern as enabled
    modern=enabled(design)
    running=act=='run'
    recent_run=bool(orientation and orientation.get('running',False))
    stride=actor.get('step_m',min(.58,.325*h) if running or recent_run else .235*h)
    moving=act in ('walk','run') and len(keys)>1
    marks=[];locked=[]
    for phase,side in ((0.,-1.),(1.,1.)):
        if moving:
            q,hold=foot(world,keys,current,phase,stride,h,side,fx,bool(orientation and orientation.get('back')),
                        run=running)
        elif orientation:
            q,hold=orient_foot(world,actor,t,c,orientation,int(phase),stride,h)
        else:
            a,b=at;a+=right[0]*side*.068*h;b+=right[2]*side*.068*h
            q=(a,world.path_support((a,b)),b);hold=True
        marks.append(q);locked.append(hold)
    from math import cos
    fade=min(1.,dist(sample(keys,t-.04,'at'),sample(keys,t+.04,'at'))/.065) if moving else 0.
    phase=current/(2*stride)*2*pi
    factor=.464+.009*fade*cos(phase*2)
    if modern:
        factor=.486+.005*fade*cos(phase*2)-.017*fade
    if running:
        factor=.470+.017*fade*cos(phase*2)
    # Shift the load between bounds only in the upgraded illustrated rig.
    # Do not move anchored terrain marks or author a synthetic motion during idle.
    body_at=at
    drive=fade*min(1.,dist(sample(keys,t-.035,'at'),sample(keys,t+.035,'at'))/(.13 if running else .052))
    if modern and moving:
        transfer=.015*h*drive*sin(phase)
        body_at=(at[0]+right[0]*transfer,at[1]+right[2]*transfer)
    root_upper=world.path_support(at,continuous=True)+h*factor
    # Calibrate hip height against currently planted feet before solving knees.
    limits=[]
    for j,(x0,y0,z0) in enumerate(marks):
        xh=body_at[0]+right[0]*(-1 if j==0 else 1)*.06*h
        zh=body_at[1]+right[2]*(-1 if j==0 else 1)*.06*h
        radius=sqrt(max(0.,(.455*h)**2-(x0-xh)**2-(z0-zh)**2))
        limits.append(y0+.038*h+radius)
    hip=(body_at[0],min(root_upper,*limits),body_at[1])
    if orientation and orientation.get('turn') and not all(locked):
        q=marks[locked.index(True)]
        hip=(hip[0]+(q[0]-hip[0])*.14,hip[1],hip[2]+(q[2]-hip[2])*.14)
    # Breath is a small lift of ribs; head and arm anchors travel together.
    breath=(.0030*h*sin(t*2.12)*(1.-drive)) if modern else 0.
    chest=V(V(hip,up(.282*h+breath)),fx,(.072 if running else .026)*h*fade)
    head=V(chest,up(.128*h))
    if modern:
        head=V(head,fx,-(.016 if running else .008)*h*drive)

    joints=dict(hip=hip,chest=chest,head=head,hips=[],shoulders=[],elbows=[],hands=[],knees=[],feet=[],
        heel_y=[],closed=False,laid=0.,f=fx,r=right,up=(0.,1.,0.),support=True,contact='terrain',view=face,
        action=act,height=h,planted=locked,drive=drive)
    for j,side in enumerate((-1.,1.)):
        foot_pos=marks[j]
        ankle=V(foot_pos,up(.038*h))
        a=V(hip,right,side*.060*h)
        k,_=chain(a,ankle,.239*h,.222*h,fx)
        shoulder=V(chest,right,side*.092*h)
        swing=sin(phase-(.18 if modern else 0.))*side
        shoulder=V(shoulder,fx,(-.017*swing*h*drive) if modern else 0.)
        z=(swing*(.163 if running else .11)*fade+.023)*h
        if act=='call':
            hand=V(V(shoulder,fx,.076*h),up(.084*h if j==1 else -.27*h))
        elif act=='point' and j==1:hand=V(V(shoulder,fx,.262*h),up(-.062*h))
        elif running:hand=V(V(shoulder,fx,z+.072*h),up(-(.218-.034*swing)*h))
        else:hand=V(V(shoulder,fx,z),up(-.266*h))
        elbow,hand=chain(shoulder,hand,.158*h,.147*h,mul(fx,-1))
        for key,value in dict(hips=a,shoulders=shoulder,elbows=elbow,hands=hand,knees=k,feet=ankle,heel_y=foot_pos[1]).items():
            joints[key].append(value)
    return joints

def entries_through_walls(world,actor,duration):
    if actor.get('contact')!='terrain':return []
    out=[]
    for stage in world.decks:
        if stage.source['kind'] in ('bilik_house','timber_house'):continue  # exact shell validation runs during plan
        last=stage.inverse(*sample(actor['path'],0,'at'))
        for n in range(1,161):
            here=stage.inverse(*sample(actor['path'],duration*n/160,'at'))
            was=abs(last[0])<stage.hw and abs(last[1])<stage.hd
            now=abs(here[0])<stage.hw and abs(here[1])<stage.hd
            if was!=now:
                e=max(last[1],here[1]); cross=(last[0]+here[0])*.5
                if not (abs(cross)<stage.doorway and min(last[1],here[1])<=-stage.hd and e<-stage.hd+.21):
                    out.append(stage.source['id']);break
            last=here
    return out
