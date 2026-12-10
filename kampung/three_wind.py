"""Opt-in metric dry debris driven by the native tree gust, not the camera.

Pre-integrate bounded fixed steps once on the episode clock. Rendering a frame
out of order or across a cut samples the same state; there is no visual wrap.
"""
from dataclasses import dataclass
import math
import random

from .motion import clamp

HZ = 60
TAIL = 2.4
MAX_PIECES = 48


def tree_gust(climate, t, at, strength=None):
    """Match the direction-locked rooted gust term in three/world.js."""
    if strength is None:
        strength = climate.conditions(t).wind
    along = sum(a*b for a,b in zip(at, climate.dir))
    return strength * (.54 + .34*math.sin(t*.94-along*.145+climate.phase)
                       + .10*math.sin(t*2.1+climate.phase))


def validate(data):
    cfg = data.get('weather', {}).get('debris')
    if not cfg:
        return
    where = data['id']+'.weather.debris'
    if data['weather']['profile'] not in ('wind','storm'):
        raise ValueError(f'{where}: use the wind or storm profile')
    start, end = cfg['window']
    if not .6 <= end-start <= 60.:
        raise ValueError(f'{where}: use an increasing episode-time release window lasting .6–60 s')
    if sum(s.get('count',1) for s in cfg['sources']) > MAX_PIECES:
        raise ValueError(f'{where}: no more than {MAX_PIECES} loose pieces per world')
    for s in cfg['sources']:
        if s['kind'] == 'leaves':
            (a,b),(c,d) = s['bounds']
            if not (.22 <= c-a <= 9 and .22 <= d-b <= 9):
                raise ValueError(f'{where}: order each leaf source lower/upper x/z; spread .22–9 m')
            points = ((a,b),(c,b),(c,d),(a,d))
        else:
            points = [s['at']]
        if any(max(abs(x),abs(z))+.16 >= data.get('extent',75.) for x,z in points):
            raise ValueError(f'{where}: leaf corners and paper origin need a dry margin inside the world')


@dataclass(frozen=True)
class Part:
    kind: str
    x: float
    z: float
    size: float
    phase: float
    threshold: float
    drag: float
    color: str|None

    @property
    def margin(self):
        return self.size*.55


class Debris:
    def __init__(self, world):
        validate(world.data)
        self.name = world.data['id']+'.weather.debris'
        self.world = world
        self.climate = world.weather
        cfg = self.climate.cfg['debris']
        self.start, self.end = cfg['window']
        self.heading = self.climate.dir
        rng = random.Random(cfg.get('seed', self.climate.seed+101))
        self.neighbor_shelters = tuple(world.neighbors.values())
        self.trunks = tuple((o['at'],(world.old_trees[o['id']].diameter*.67 if o['id'] in world.old_trees else .22))
                            for o in world.objects.values() if o['kind'] in ('tree','bamboo'))
        self.parts = []
        for s in cfg['sources']:
            if s['kind']=='leaves':
                (a,b),(c,d)=s['bounds']
                test_points = [(a+(c-a)*u/4,b+(d-b)*v/4) for u in range(5) for v in range(5)]
                size=s.get('size',.139)*1.28
                at = [(rng.uniform(a,c),rng.uniform(b,d)) for _ in range(s.get('count',12))]
            else:
                size=s.get('size',.25)
                test_points=at=[tuple(s['at'])]
            if any(not self.free(x, self.world.path_support((x,z))+.02, z, size*.55)
                   for x,z in test_points):
                raise ValueError(f'{self.name}: start on open dry ground away from houses, trunks and water')
            for x,z in at:
                leaf=s['kind']=='leaves'
                part=Part('leaf' if leaf else 'paper',x,z,
                          size*rng.uniform(.59,.98) if leaf else size,rng.uniform(0,math.tau),
                          rng.uniform(.395,.65) if leaf else .48,
                          rng.uniform(.83,1.19) if leaf else .87,s.get('color'))
                if not self.free(x,self.world.path_support((x,z))+.02,z,part.margin):
                    raise ValueError(f'{self.name}: loose piece starts inside an obstacle; move the source')
                self.parts.append(part)
        self.samples=None

    def free(self, x,y,z,r):
        w=self.world
        lim=w.data.get('extent',75.)
        if max(abs(x),abs(z))+r>=lim:return False
        land=w.landform
        if land and land.terrain and not all(land.terrain.includes(q)
                   for q in ((x-r,z),(x+r,z),(x,z-r),(x,z+r))):return False
        for dx,dz in ((0,0),(-r,-r),(-r,r),(r,-r),(r,r)):
            a,b=x+dx,z+dz
            if land and land.water and land.water.contains((a,b)):return False
            if any(lo[0]<=a<=hi[0] and lo[1]<=b<=hi[1] for lo,hi in (s['bounds'] for s,_ in w.fields)):
                return False
            # Roof footprint includes the porch: keep loose debris outside rather
            # than pretending to solve airflow through an open door/window.
            if self.climate.sheltered((a,y-r,b)):return False
            for h in self.neighbor_shelters:
                u=(a-h.x)*h.cs+(b-h.z)*h.sn
                v=-(a-h.x)*h.sn+(b-h.z)*h.cs
                if y-r<h.floor+h.height+h.rise and abs(u)<h.hw+.25 and -h.hd-max(.25,h.porch)<v<h.hd+.25:
                    return False
        return all(math.hypot(x-a,z-b)>=r+rad for (a,b),rad in self.trunks)

    def visual(self):
        return [(p.kind,p.size,p.phase,p.color) for p in self.parts]

    def compile(self):
        self.samples=[tuple(self.integrate(p)) for p in self.parts]

    def integrate(self,p):
        leaf=p.kind=='leaf'
        x,z=p.x,p.z
        prev=self.world.path_support((x,z))
        clearance=.006 if leaf else .009
        y=prev+clearance
        vx=vz=vy=0.
        spin,pitch,roll=p.phase,0.,0.
        heading_x,heading_z=self.heading
        yield (x,y,z,pitch,spin,roll)
        for k in range(1,math.ceil((self.end-self.start+TAIL)*HZ)+1):
            t=self.start+k/HZ
            dt=1./HZ
            air=max(0.,y-prev-clearance)
            lift_ramp=1.-clamp((t-self.end)/1.27)
            wind=tree_gust(self.climate,t,(x,z))*lift_ramp
            flutter=math.sin(t*(8.1 if leaf else 6.4)+p.phase)
            wiggle=math.sin(t*2.49+p.phase*.71)*wind*(.64 if leaf else .38)
            breeze=wind if air>.022 else max(0.,wind-(p.threshold*.64))
            side_drag=heading_z*wiggle*min(1.,breeze*4),-heading_x*wiggle*min(1.,breeze*4)
            # Ground friction means a strong pulse shuffles the resting piece
            # first. Once lofted, drag and a little crosswind follow that pulse.
            drag=(2.2 if air>.022 else 5.7)*p.drag
            speed=breeze*(2.95 if air>.022 else 2.70)
            vx+=(heading_x*speed+side_drag[0]-vx)*min(1.,drag*dt)
            vz+=(heading_z*speed+side_drag[1]-vz)*min(1.,drag*dt)
            shuffled=(vx*heading_x+vz*heading_z)>.38
            lift=max(0.,wind-p.threshold+flutter*.07)
            if air <= .022:
                sy=vy+dt*(17.5*lift) if wind>p.threshold and shuffled else min(0.,vy)
            else:
                sy=vy+dt*((13.9+(p.drag-.83)*9.5 if leaf else 14.4)*wind+(1.3 if leaf else .87)*flutter*wind-7.9-3.7*vy-4.45*air)
            ny=y+sy*dt
            nx,nz=x+vx*dt,z+vz*dt
            base=self.world.path_support((nx,nz))
            # A high step is an obstacle; a small contour change is followed.
            # Also stop before the roof/wall footprint, water, trunk or extent.
            if (base-prev>.072 and ny<base+p.margin) or not self.free(nx,max(ny,base+clearance),nz,p.margin):
                nx,nz=x,z
                base=prev
                vx=vz=0.
            mobile=clamp(air/.14)*lift_ramp
            old_angle=spin
            spin+=dt*((4.8 if leaf else 3.4)*mobile+math.hypot(vx,vz)*.45)
            resting_tilt=min(.11,math.hypot(vx,vz)*.09)
            target_p=mobile*math.sin(t*5.2+p.phase)*1.31+resting_tilt
            target_r=mobile*math.cos(t*6.3+p.phase)*1.53
            pitch+=(target_p-pitch)*min(1.,8.*dt)
            roll+=(target_r-roll)*min(1.,8.*dt)
            floor=base+clearance
            y,vy=(floor,0.) if ny<=floor else (ny,sy)
            paint_y=max(y,floor+p.margin*(abs(math.sin(pitch))+.64*abs(math.sin(roll))))
            if lift_ramp == 0. and y == floor and abs(vx)+abs(vz)<.002 and abs(pitch)+abs(roll)<.001:
                spin=old_angle
                break
            x,z,prev=nx,nz,base
            yield (x,paint_y,z,pitch,spin,roll)
        # Remain at the final supported resting point; the finite drag tail has
        # already reached this to within a few millimeters.
        yield (x,prev+clearance,z,0.,spin,0.)

    def frame(self,t):
        if self.samples is None:self.compile()
        index=max(0.,(t-self.start)*HZ)
        k=int(index)
        f=index-k
        result=[]
        for s in self.samples:
            if k>=len(s)-1:
                result.append(s[-1])
            else:
                result.append(tuple(a+(b-a)*f for a,b in zip(s[k],s[k+1])))
        return result
