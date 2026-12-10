"""Metric shaded plank buildings and stair surfaces, shared with the walking rig."""
from dataclasses import dataclass
import math
import random
from .style import tint,colour

@dataclass(frozen=True)
class Deck:
    source:dict
    x:float
    z:float
    hw:float
    hd:float
    height:float
    floor:float
    porch:float
    sw:float
    run:float
    steps:int
    yaw:float

    @classmethod
    def from_obj(cls,o):
        x,z=o['at'];a,b,h=o['dimensions']
        scene=o['stairs']
        return cls(o,x,z,a*.5,b*.5,h,o['elevation'],o['porch'],scene['width'],scene['run'],
                   scene['steps'],math.radians(o.get('yaw',0.)))

    @property
    def edge(self):return -self.hd-self.porch
    @property
    def base(self):return self.edge-self.run
    @property
    def doorway(self):return self.source.get('timber',{}).get('door_width',2*min(.52,self.hw*.41))*.5
    def point(self,x,y,z):
        cs,sn=math.cos(self.yaw),math.sin(self.yaw)
        return self.x+x*cs-z*sn,y,self.z+x*sn+z*cs
    def inverse(self,x,z):
        dx,dz=x-self.x,z-self.z;cs,sn=math.cos(self.yaw),math.sin(self.yaw)
        return dx*cs+dz*sn,-dx*sn+dz*cs
    def inside(self,position):
        x,y,z=position;u,v=self.inverse(x,z)
        return abs(u)<self.hw-.035 and abs(v)<self.hd-.035 and self.floor-.04<y<self.floor+self.height+.04

    def support(self,at,continuous=False):
        u,v=self.inverse(*at)
        if self.edge-1e-7<=v<=self.hd+1e-7 and abs(u)<=self.hw+1e-7:
            return self.floor
        if self.base-1e-7<=v<self.edge and abs(u)<=self.sw*.5+1e-7:
            k=max(0.,(v-self.base)*self.steps/self.run)
            # Tread surfaces are discrete. The pelvis can follow the ramp proxy.
            return self.floor * (min(self.steps,k+.37) if continuous else min(self.steps,math.floor(k+1e-7)+1))/self.steps
        return None

def checks(objects):
    for o in objects:
        if o['kind'] not in ('stilt_house','bilik_house','timber_house'):continue
        d=Deck.from_obj(o)
        if not (1.9<=d.hw*2<=10.0 and 1.35<=d.hd*2<=9.5 and 1.92<=d.height<=4.2):
            raise ValueError(f"{o['id']}: invalid metric stilt-house width/depth/walls")
        if not (.10<=d.floor/d.steps<=.245 and .234<=d.run/d.steps<=.63 and .79<=d.sw<=d.hw*1.81):
            raise ValueError(f"{o['id']}: stair rise/tread/width incompatible with the platform")
        if d.sw*.5<d.doorway*.73:raise ValueError(f"{o['id']}: stairs must lead to the doorway")
        if o['kind'] in ('bilik_house','timber_house'):
            from .bilik import check_building
            check_building(d)

def draw(d,c,p,o):
    house=Deck.from_obj(o)
    x,z=house.x,house.z
    hw,hd=house.hw,house.hd
    y,e=house.floor,house.floor+house.height
    peak=e+.62
    before=house.edge
    inside=house.inside(c.eye)
    depth=c.depth((x,y,z))
    faint=min(.42,max(0,depth-11.)*.010)
    grade=lambda q:tint(q,p['haze'],faint)
    base=colour(o.get('wall',p['wall']))
    roof=grade(colour(o.get('roof',p['roof'])))
    wood=grade(base);edge=grade(p['trim'])
    lit=tint(wood,p['bund'],.28)
    under=tint(wood,edge,.48)
    colors=(wood,lit,under,edge)
    faces=[]
    def poly(pts,color):
        world=[house.point(*t) for t in pts];xy=c.polygon(world)
        if len(xy)<3:return
        faces.append((sum(c.depth(t) for t in world)/len(world),xy,color))
    def face(x1,x2,z1,z2,lo,hi,top,side):
        poly([(x1,hi,z1),(x2,hi,z1),(x2,hi,z2),(x1,hi,z2)],top)
        for a,b,c0,d0 in ((x1,z1,x2,z1),(x2,z1,x2,z2),(x2,z2,x1,z2),(x1,z2,x1,z1)):
            poly([(a,lo,b),(c0,lo,d0),(c0,hi,d0),(a,hi,b)],side)
    if not inside:
        # Stilt bases, offset porch legs and crossbars appear as support, not a floating slab.
        for px in (-hw+.14,hw-.14):
            for z0 in (before+.09,-hd+.18,hd-.18):
                face(px-.061,px+.061,z0-.066,z0+.066,0,y,lit,edge)
        for z0 in (before+.14,hd-.25):
            face(-hw+.10,hw-.10,z0-.032,z0+.035,y-.28,y-.205,under,under)
        face(-hw-.04,hw+.04,before-.035,hd+.035,y-.15,y,lit,under)
    else:
        poly([(-hw,y,before),(hw,y,before),(hw,y,hd),(-hw,y,hd)],grade(tint(base,p['dry'],.37)))
        poly([(-hw,e,-hd),(hw,e,-hd),(hw,e,hd),(-hw,e,hd)],under)
    # Draw narrow plank strips which meet one another, not transparent strips.
    rng=random.Random(o['id'])
    def panels(left,right,val,along_x,is_inner=False):
        count=max(2,round((right-left)/.155))
        for i in range(count):
            a=left+(right-left)*i/count
            b=left+(right-left)*(i+1)/count
            color=tint(wood,under,.15+rng.random()*.57)
            if is_inner:color=tint(color,lit,.12)
            pts=[(a,y,val),(b,y,val),(b,e,val),(a,e,val)] if along_x else [
                (val,y,a),(val,y,b),(val,e,b),(val,e,a)]
            poly(pts,color)
    dw=house.doorway
    panels(-hw,hw,hd,True,inside)
    panels(-hd,hd,-hw,False,inside);panels(-hd,hd,hw,False,inside)
    panels(-hw,-dw,-hd,True,inside)
    panels(dw,hw,-hd,True,inside)
    door_top=min(e-.15,y+1.89)
    poly([(-dw,door_top,-hd),(dw,door_top,-hd),(dw,e,-hd),(-dw,e,-hd)],under)
    for s in (-1,1):
        face(s*dw-.032,s*dw+.032,-hd-.028,-hd+.043,y,door_top,lit,under)
    face(-dw-.055,dw+.055,-hd-.033,-hd+.034,door_top,door_top+.07,lit,under)
    # Floorboards remain legible inside, and porch surface is the same upper tread level.
    for i in range(max(2,round(hw*12))):
        xx=-hw+.078+i*.16
        if xx>hw:break
        z1,z2=(before,hd) if inside else (before,-hd)
        poly([(xx,y+.003,z1),(xx+.011,y+.003,z1),(xx+.011,y+.003,z2),(xx,y+.003,z2)],tint(edge,wood,.67))
    if not inside:
        da,db=-hd-.32,hd+.31
        poly([(-hw-.23,e-.08,da),(0.,peak,da),(0.,peak,db),(-hw-.23,e-.08,db)],roof)
        poly([(hw+.23,e-.08,da),(0.,peak,da),(0.,peak,db),(hw+.23,e-.08,db)],tint(roof,edge,.27))
        for z0 in (-hd,hd):
            poly([(-hw,e,z0),(hw,e,z0),(0.,peak-.03,z0)],tint(wood,edge,.35))
        near_side=-1 if house.inverse(c.eye[0],c.eye[2])[0]<0 else 1
        for k in range(1,7):
            f=k/7
            xa=near_side*(hw+.22)*f; xb=xa+near_side*.016
            ya=peak-(peak-e+.079)*f+.004; yb=ya-(peak-e+.079)*.016/(hw+.22)
            poly([(xa,ya,da),(xb,yb,da),(xb,yb,db),(xa,ya,db)],tint(roof,edge,.34))
        w=house.sw*.5;step=house.run/house.steps;rise=y/house.steps
        for i in range(house.steps):
            lo=house.base+i*step;hi=lo+step
            ytop=(i+1)*rise
            face(-w,w,lo,hi,max(0.,ytop-.052),ytop,tint(lit,wood,.21*(i%2)),wood)
        for sig in (-1,1):
            a=sig*w
            poly([(a,0.,house.base),(a,y-.16,before),(a,y-.043,before),(a,.072,house.base)],edge)
            for i in (0,house.steps-1):
                z0=house.base+step*(i+.55);y0=(i+1)*rise
                face(a-.023,a+.023,z0-.031,z0+.032,y0,y0+.54,lit,edge)
            poly([(a,.54+rise,house.base+.03),(a,y+.54,before-.05),
                  (a,y+.48,before-.05),(a,.48+rise,house.base+.03)],lit)
    for _,q,col in sorted(faces,key=lambda x:x[0],reverse=True):d.polygon(q,fill=col)
