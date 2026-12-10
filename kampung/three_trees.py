"""Large trees for Hybrid: actual continuous limbs in world metres, never a flat stamp."""
from math import cos, sin, hypot, pi, tau, sqrt
from random import Random

from . import place
from .style import colour, tint


def mix(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))


def cross(a,b):
    return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]


def normal(v):
    size=sqrt(sum(x*x for x in v)) or 1.
    return tuple(x/size for x in v)


def direction(a,b):
    return normal(tuple(y-x for x,y in zip(a,b)))


def free_ground(world,at,r):
    x,z=at
    if max(abs(x),abs(z))+r>world.data.get('extent',75.):return False
    if world.landform:
        m=world.landform
        if m.terrain and not all(m.terrain.includes(q) for q in ((x-r,z-r),(x+r,z+r))):return False
        if m.water and (m.wet(at) or m.water.shore(at)<r+.16):return False
        if m.bridge:
            t,u=m.bridge.offset(at)
            if -r/m.bridge.span<t<1+r/m.bridge.span and abs(u)<m.bridge.half+r+.09:return False
    for d in world.decks:
        u,v=d.inverse(x,z)
        if -d.hw-r<=u<=d.hw+r and d.edge-r<=v<=d.hd+r:return False
        if abs(u)<=d.sw*.5+r+.08 and d.base-r-.14<=v<=d.edge+r:return False
    for source in world.objects.values():
        if source['kind']!='house':continue
        px,pz=source['at']; w,d,*_=source.get('dimensions',[3.5,2.6,2.45])
        angle=-source.get('yaw',0)*pi/180
        u=(x-px)*cos(angle)-(z-pz)*sin(angle);v=(x-px)*sin(angle)+(z-pz)*cos(angle)
        if abs(u)<w*.5+r and abs(v)<d*.5+r:return False
    for h in world.neighbors.values():
        if place.contains(h.box,at) or min(place.distance_to_segment(at,a,b) for a,b in place.edges(h.box))<r+.075:return False
    for r0 in world.paving.values():
        if not r0.allows_grass(at,r+.03):return False
    for road in world.data.get('paths',()):
        if road['id'] in world.paving:continue
        if any(place.distance_to_segment(at,a,b)<road['width']*.5+r+.09
               for a,b in zip(road['points'],road['points'][1:])):return False
    for f in world.data.get('fields',()):
        (a,b),(c,d)=f['bounds']
        if a-r<x<c+r and b-r<z<d+r:return False
    for slab in world.data.get('ground',()):
        if slab.get('sealed'):
            p=slab['points']
            if place.contains(p,at) or min(place.distance_to_segment(at,a,b) for a,b in place.edges(p))<r+.055:return False
    return True


class OldTree:
    def __init__(self,world,o):
        if o["kind"]!="tree":raise ValueError(f"{o['id']}: old_growth is only for kind: tree")
        self.src=o
        cfg=o['old_growth']
        self.seed=int(o.get('seed',725))
        self.height=h=o['height']
        self.support=world.path_support
        if h<4.0:raise ValueError(f"{world.data['id']}/{o['id']}: old-growth trees are at least 4 m tall")
        self.diameter=cfg.get('diameter',max(.38,min(1.20,h*.119)))
        self.reach=cfg.get('root_reach',min(1.78,self.diameter*1.52))
        self.r=self.diameter*.5
        if not .065<=self.diameter/h<=.245:
            raise ValueError(f"{world.data['id']}/{o['id']}: old-growth diameter should be about 6.5–24.5% of tree height")
        self.crown=cfg.get('crown','sparse')
        at=tuple(o['at'])
        self.base=(*at[:1],world.path_support(at),at[1])
        if not free_ground(world,at,self.r*1.23):
            raise ValueError(f"{world.data['id']}/{o['id']}: old-growth trunk needs dry open ground, outside paths, steps, cultivated water, and structures")
        rng=Random(self.seed)
        turn=rng.uniform(-pi,pi)
        bend=rng.uniform(.062,.099)*h
        self.trunk=[(self.base[0]+bend*math_lean*cos(turn+.22*i),
                    self.base[1]+h*y,
                    self.base[2]+bend*math_lean*sin(turn+.22*i))
                  for i,(y,math_lean) in enumerate(((-.012,0.),(.125,.07),(.34,.25),(.54,.55),(.73,.76),(.895,.93),(.985,1.)))]
        self.root_runs=[]
        reach=self.r+self.reach
        for j in range(7):
            a=turn+j*tau/7+rng.uniform(-.20,.20)
            length=reach*rng.uniform(.66,1.1)
            dx,dz=cos(a),sin(a)
            available=self.r*1.10
            width=rng.uniform(.165,.272)*self.diameter
            start=(self.base[0]+dx*self.r*.39,self.base[1]+self.r*.37,self.base[2]+dz*self.r*.39)
            while available+.115<=length:
                sample=available+.115
                p=(at[0]+dx*sample,at[1]+dz*sample)
                if not free_ground(world,p,max(.041,width*(1.-.74*sample/length))):break
                available=sample
            if available<self.r+.25:continue
            pts=[start]
            for t in (.42,.70,1.):
                distance=self.r*.62+(available-self.r*.62)*t
                x,z=at[0]+dx*distance,at[1]+dz*distance
                y=world.path_support((x,z))
                pts.append((x,y+width*(.37-.46*t),z))
            self.root_runs.append((pts,[width,width*.69,width*.37,width*.10]))
        self.limbs=[]
        span=o.get('spread',h*.59)*cfg.get('branch_scale',1.)
        for i in range(7):
            tier=i%3
            direction0=turn+i*2.399963+rng.uniform(-.27,.27)
            b=self.trunk[2+tier]
            start=(b[0],b[1]+rng.uniform(.04,.57)*h*.18,b[2])
            step=span*rng.uniform(.33,.54)*(1.-tier*.11)
            a,b0=cos(direction0),sin(direction0)
            rise=h*(.22-tier*.038)*rng.uniform(.86,1.23)
            mid=(start[0]+step*.47*a,start[1]+rise*.33,start[2]+step*.47*b0)
            end=(start[0]+step*a,start[1]+rise,start[2]+step*b0)
            core=self.r*rng.uniform(.28,.45)*(1.-tier*.13)
            self.limbs.append(([start,mid,end],[core,core*.49,core*.12],i))
            for j in (1,2):
                k=direction0+(-.72 if j==1 else .76)+rng.uniform(-.20,.20)
                a,b0=cos(k),sin(k)
                fork=mix(mid,end,.19 if j==1 else .60)
                r=step*rng.uniform(.41,.67)
                finish=(fork[0]+r*a,min(self.base[1]+h*1.06,fork[1]+h*rng.uniform(.11,.175)),fork[2]+r*b0)
                elbow=mix(fork,finish,.54)
                self.limbs.append(([fork,elbow,finish],[core*.48,core*.21,core*.065],i*3+j))

    def tube(self,points,radii,count,shade,style,phase,root=False,trunk=False):
        rings=[]
        for i,((x,y,z),radius) in enumerate(zip(points,radii)):
            d=direction(points[max(0,i-1)],points[min(len(points)-1,i+1)])
            side=normal(cross(d,(0,0,1) if abs(d[2])<.90 else (1,0,0)))
            face=cross(d,side)
            ring=[]
            for j in range(count):
                a=phase+j*tau/count
                r=radius*(1+.06*sin(j*4.11+phase)+.04*cos(j*2.21))
                pt=tuple(p+r*(cos(a)*u+sin(a)*v) for p,u,v in zip((x,y,z),side,face))
                if trunk and i==0:pt=(pt[0],self.support(pt[::2])-.07,pt[2])
                ring.append(pt)
            rings.append(ring)
        for a,b in zip(rings,rings[1:]):
            for j in range(count):
                k=(j+1)%count
                phi=j*tau/count+phase
                # Broad wood facets are the texture; no camera-space grain.
                strength=.13+.12*(.5+.5*sin(phi+.43))+.043*cos(j*2.13)
                fill=tint(shade,style['ink'],strength)
                # Shared ring indexing closes each tapered limb.
                yield (a[j],a[k],b[k],b[j]),fill,self.base[1],(-1 if root else self.height)
        yield tuple(rings[-1]),tint(shade,style['ink'],.20),self.base[1],(-1 if root else self.height)

    def mesh(self,p):
        cfg=self.src['old_growth']
        bark=colour(cfg.get('bark',self.src.get('stem_color','#896346')))
        bark=tint(bark,p['ink'],.31 if p.get('night') else .05)
        yield from self.tube(self.trunk,[self.r*1.24,self.r*.97,self.r*.87,self.r*.68,self.r*.48,self.r*.24,self.r*.077],10,bark,p,.22,trunk=True)
        for i,(pts,radii) in enumerate(self.root_runs):
            yield from self.tube(pts,radii,6,bark,p,.21+i*.72,root=True)
        for i,(pts,radii,_) in enumerate(self.limbs):
            yield from self.tube(pts,radii,6,bark,p,.34+i*.61)
        if self.crown=='bare':return
        rng=Random(self.seed+12611)
        leaf=colour(self.src.get('leaf_color',p['leaf']))
        base=tint(leaf,p['bamboo'],.25) if p.get('night') else tint(leaf,p['seed'],.15)
        for i,(nodes,_,_) in enumerate(self.limbs):
            if i%3==0 and self.crown=='sparse':continue
            # Small volumes of silhouette follow branch tips. Sparse crowns
            # deliberately leave gaps around the major fork and brown branch.
            tip=nodes[-1]
            for k in range(4 if self.crown=='sparse' else 9):
                a=rng.uniform(-pi,pi); r=rng.uniform(.047,.113)*self.height
                x,y,z=(tip[0]+cos(a)*r*rng.uniform(.32,.93),tip[1]+rng.uniform(-.25,.92)*r,
                       tip[2]+sin(a)*r*rng.uniform(.31,1.08))
                span=r*rng.uniform(.59,1.16); rise=span*rng.uniform(.31,.54)
                for j in range(3):
                    th=a+j*tau/3
                    points=[(x+span*cos(th+q*tau/7)*(.76+.17*sin(q*3.3+i)),y+rise*sin(q*tau/7+j*.94),
                             z+span*sin(th+q*tau/7)*(.68+.11*cos(q*2.2-k)))
                            for q in range(7)]
                    centre=(x,y+rise*.25,z)
                    tone=tint(base,p['seed'] if k%3==1 else p['ink'],rng.uniform(.08,.23))
                    for n,A in enumerate(points):
                        yield (centre,A,points[(n+1)%len(points)]),tone,self.base[1],self.height


def assemble(world):
    sources=[o for o in world.objects.values() if 'old_growth' in o]
    if len(sources)>16:raise ValueError(f"{world.data['id']}: use at most 16 foreground old-growth trees; use regular trees for distant forest")
    return {o['id']:OldTree(world,o) for o in sources}
