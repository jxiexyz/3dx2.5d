"""Draw the contact-aware rig with the same printed colors as stock actors."""
from math import hypot,cos,sin,pi
from .poses import pose
from .style import tint,colour
from .composition import paint_actor_parts
from . import terrain_motion,rimba_look

def paint(d,c,p,world,design,actor,t):
    m=(terrain_motion.pose(world,design,actor,t,c) if terrain_motion.want(actor,t) else pose(world,design,actor,t,c));h=m['height']
    root=c.point(m['hip']); head=c.point(m['head'])
    if root is None or head is None:return
    px=c.pixels(m['hip'])*h
    if not -px<root[0]<c.width+px or not -px<root[1]<c.height+px:return
    dep=c.depth(m['hip']); haze=min(.36,max(0,dep-7)*.011)
    clr=lambda co:rimba_look.actor(p,tint(colour(co),p['haze'],haze))
    skin=clr(design['skin']); shirt=clr(design['shirt']); bot=clr(design['bottom'])
    hair=clr(design['hair_color']); ink=clr(p['ink']); shoe=clr(design.get('shoe','#40343b'))
    view=m['view'];rear=view=='rear';side=view in ('left','right')
    sign=(-1 if view=='left' else 1) if side else 0
    build=design.get('build',1.)
    skirt=design.get('garment','trousers')=='skirt'
    shorts=design.get('garment','trousers')=='shorts'
    hairtype=design.get('hair','crop')

    def circle(q,rx,ry,f):
        x,y=q;d.ellipse((x-rx,y-ry,x+rx,y+ry),fill=f)
    def seg(pts,ws,coat):
        screens=[c.point(o) for o in pts]
        if any(i is None for i in screens):return
        for (a,b),(r0,r1) in zip(zip(screens,screens[1:]),zip(ws,ws[1:])):
            dx,dy=b[0]-a[0],b[1]-a[1];L=hypot(dx,dy) or 1.
            n=(-dy/L,dx/L)
            a0=(a[0]+n[0]*r0,a[1]+n[1]*r0);a1=(a[0]-n[0]*r0,a[1]-n[1]*r0)
            b0=(b[0]+n[0]*r1,b[1]+n[1]*r1);b1=(b[0]-n[0]*r1,b[1]-n[1]*r1)
            d.polygon((a0,b0,b1,a1),fill=coat)
            circle(a,r0,r0,coat);circle(b,r1,r1,coat)
    def body(xy,fill,edge=None):
        d.polygon(xy,fill=fill)
        if edge and px>39:d.line(list(xy)+[xy[0]],fill=edge,width=max(1,int(px*.006)),joint='curve')

    hip,chest=c.point(m['hip']),c.point(m['chest'])
    a0,a1=c.point(m['shoulders'][0]),c.point(m['shoulders'][1])
    u0,u1=c.point(m['hips'][0]),c.point(m['hips'][1])
    if any(q is None for q in (hip,chest,a0,a1,u0,u1)):return
    axis=(chest[0]-hip[0],chest[1]-hip[1]);z=hypot(*axis) or 1.
    right=(-axis[1]/z,axis[0]/z)
    shoulder_span=max(px*(.060 if side else .102)*build,hypot(a0[0]-a1[0],a0[1]-a1[1])*.57)
    pelvis_span=max(px*(.062 if side else .079)*build,hypot(u0[0]-u1[0],u0[1]-u1[1])*.63)
    def off(q,x,y=0):return (q[0]+right[0]*x+axis[0]/z*y,q[1]+right[1]*x+axis[1]/z*y)
    sorted_limbs=sorted((0,1),key=lambda i:c.depth(m['shoulders'][i]),reverse=True)
    for i in sorted_limbs:
        leg=m['hips'][i],m['knees'][i],m['feet'][i]
        coat=tint(bot,ink,.20 if i==sorted_limbs[0] else .05)
        seg(leg,[px*a*build for a in (.039,.037,.027)],coat)
        if skirt or shorts:
            seg(leg[1:],[px*.022*build,px*.018*build],tint(skin,ink,.17 if i==sorted_limbs[0] else .04))
        q=c.point((leg[-1][0],m['heel_y'][i],leg[-1][2]))
        a=c.point(leg[-1])
        if q and a:
            # Lowest visible shoe point lies on the same surface given to the solver.
            dy=max(2.,q[1]-a[1]);ox=a[0]+sign*px*.013
            circle((ox,q[1]-dy*.42),px*(.047 if side else .037),dy*.42,shoe)

    def arm(i,near):
        pos=m['shoulders'][i],m['elbows'][i],m['hands'][i]
        tone=tint(skin,ink,.16 if not near else 0.)
        seg(pos,[px*.021*build,px*.020,px*.017],tone)
        sh,el=pos[:2]
        mid=tuple(a+.51*(b-a) for a,b in zip(sh,el))
        seg((sh,mid),[px*.038,px*.033],shirt if near else tint(shirt,ink,.10))
        hpt=c.point(pos[-1])
        if hpt:circle(hpt,px*.021,px*.024,tone)

    arm(sorted_limbs[0],False)
    if skirt:
        k0=c.point(m['knees'][0]);k1=c.point(m['knees'][1])
        if k0 and k1:
            mid=((k0[0]+k1[0])*.5,(k0[1]+k1[1])*.5)
            spread=px*(.078 if side else .101)*build
            # The hem follows bent thighs rather than being an upright vertical rectangle.
            body((off(hip,-pelvis_span),off(hip,pelvis_span),off(mid,spread),off(mid,-spread)),bot,ink)
    body((off(hip,-pelvis_span,-px*.019),off(hip,pelvis_span,-px*.019),
          off(chest,shoulder_span,-px*.014),off(chest,shoulder_span*.64,px*.039),
          off(chest,-shoulder_span*.66,px*.037),off(chest,-shoulder_span,-px*.018)),shirt,ink)
    if px>34:
        d.line((off(chest,-shoulder_span*.39,-px*.013),off(chest,0,-px*.055),
                off(chest,shoulder_span*.38,-px*.012)),fill=tint(shirt,ink,.28),width=max(1,round(px*.008)))
    if design.get('pattern')=='dots' and px>59:
        for i in range(4):
            for j in range(3):
                q=off(chest,(j-1)*shoulder_span*.41,(-.076-i*.037)*px)
                circle(q,px*.006,px*.005,tint(shirt,skin,.32))
    arm(sorted_limbs[1],True)

    le=hypot(head[0]-chest[0],head[1]-chest[1]) or 1.
    hu=((head[0]-chest[0])/le,(head[1]-chest[1])/le)
    hr=(-hu[1],hu[0])
    def hf(a,b):
        return head[0]+(hr[0]*a+hu[0]*b)*px,head[1]+(hr[1]*a+hu[1]*b)*px
    def facial(pts,fill):body([hf(a,b) for a,b in pts],fill)
    def oval(a,b,rx,ry,fill,outline=None):
        xy=[hf(a+rx*cos(i*pi/12),b+ry*sin(i*pi/12)) for i in range(24)]
        body(xy,fill,outline)
    d.line((chest,head),fill=tint(skin,ink,.17),width=max(1,round(px*.045)))
    if hairtype!='crop':
        facial([(-.078,.038),(.086,.039),(.102,-.075),(.080,-.149),(-.091,-.146)],hair)
    oval(0,0,.076 if side else .083,.100,hair if rear else skin,ink)
    facial([(-.077,.007),(-.073,.060),(-.057,.093),(-.007,.104),(.066,.081),
            (.079,.045),(.044,.026),(.021,.045),(-.03,.025)],hair)
    if side:
        facial([(.046*sign,.018),(.093*sign,-.008),(.060*sign,-.022)],skin if not rear else hair)
    if not rear and px>23:
        if not side: oval(-.077,-.004,.011,.023,tint(skin,ink,.18));oval(.077,-.004,.011,.023,tint(skin,ink,.18))
        eyes=(.037*sign,) if side else (-.031,.031)
        blink=((int(t*30)+design.get('blink_offset',57))%142)<4
        for eye in eyes:
            if m['closed'] or blink:
                d.line((hf(eye-.013,.009),hf(eye,.006),hf(eye+.013,.009)),fill=ink,width=max(1,round(px*.007)))
            else:
                oval(eye,.010,.013,.009,tint(skin,(251,230,205),.43));oval(eye+.003*sign,.010,.006,.008,hair)
            d.line((hf(eye-.015,.029),hf(eye+.013,.033)),fill=hair,width=max(1,round(px*.007)))
        oval(.027*sign,-.049,.015,.005,tint(skin,ink,.39))
    if design.get('parts'):
        anchors={'head':head,'torso':((hip[0]+chest[0])*.5,(hip[1]+chest[1])*.5),
           'hip':hip,'near_hand':c.point(m['hands'][sorted_limbs[1]]),'far_hand':c.point(m['hands'][sorted_limbs[0]])}
        paint_actor_parts(d,design,view,anchors,px,clr)
