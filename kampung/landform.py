"""Opt-in metric landscape: one dry surface, water boundary and real walkable crossing."""
from bisect import bisect_right
from dataclasses import dataclass
from math import ceil, cos, dist, hypot, pi, sin
from . import place
from .motion import sample


def mix(a, b, t):
    return a+(b-a)*t


def points(a, b, step=.13):
    n=max(1,ceil(dist(a,b)/step))
    for j in range(n+1):
        yield tuple(mix(x,y,j/n) for x,y in zip(a,b))


def route_marks(line, clearance=0.):
    if len(line)==1:
        x,z=line[0]
        yield x,z
        if clearance:
            yield from ((x-clearance,z),(x+clearance,z),(x,z-clearance),(x,z+clearance))
    for a,b in zip(line,line[1:]):
        dx,dz=b[0]-a[0],b[1]-a[1]
        length=hypot(dx,dz) or 1.
        for x,z in points(a,b):
            yield x,z
            if clearance:
                for side in (-1.,1.):
                    yield x+side*clearance*dz/length,z-side*clearance*dx/length


class Terrain:
    def __init__(self, src):
        self.x,self.z,self.y=src['x'],src['z'],src['heights']
        self.grade=src.get('max_grade',.65)
        self.colour=src.get('color')
        if (len(self.z)!=len(self.y) or any(len(a)!=len(self.x) for a in self.y)
            or any(b-a<.40 for axis in (self.x,self.z) for a,b in zip(axis,axis[1:]))):
            raise ValueError('terrain: strictly increasing axes (0.40 m minimum spacing) and one height per grid vertex')
        # A triangulated surface has an exact grade, including diagonal slopes.
        self.faces=[]
        self.grades=[]
        for j in range(len(self.z)-1):
            for i in range(len(self.x)-1):
                x,X=self.x[i:i+2];z,Z=self.z[j:j+2]
                u,v=self.y[j][i:i+2];w,k=self.y[j+1][i:i+2]
                a,b,c,d=(x,u,z),(X,v,z),(X,k,Z),(x,w,Z)
                for tri,dx,dz in (((a,b,c),(v-u)/(X-x),(k-v)/(Z-z)),
                                  ((a,c,d),(k-w)/(X-x),(w-u)/(Z-z))):
                    if hypot(dx,dz)>self.grade+1e-7:
                        raise ValueError('terrain: a triangulated face exceeds max_grade; spread the rise or use a switchback')
                    self.faces.append((tri,dx,dz))
                    self.grades.append(hypot(dx,dz))

    def includes(self, at):
        x,z=at
        return self.x[0]-1e-6<=x<=self.x[-1]+1e-6 and self.z[0]-1e-6<=z<=self.z[-1]+1e-6

    def height(self, at):
        if not self.includes(at):
            return 0.
        x,z=at
        i=min(len(self.x)-2,max(0,bisect_right(self.x,x)-1))
        j=min(len(self.z)-2,max(0,bisect_right(self.z,z)-1))
        u=(x-self.x[i])/(self.x[i+1]-self.x[i])
        v=(z-self.z[j])/(self.z[j+1]-self.z[j])
        aa,bb=self.y[j][i:i+2];dd,cc=self.y[j+1][i:i+2]
        # Uses the exact triangles rendered from the same grid.
        return aa+u*(bb-aa)+v*(cc-bb) if v<=u else aa+u*(cc-dd)+v*(dd-aa)


class Water:
    def __init__(self, src):
        self.id=src['id'];self.mode=src['mode']
        self.level=src.get('level',.03);self.color=src.get('color')
        self.reflection=src.get('reflection',.34 if self.mode=='lake' else .14)
        self.ripple=src.get('ripple',.24 if self.mode=='lake' else .56)
        self.seed=src.get('seed',121)
        self.flow=src.get('flow',.68)
        self.origin=src.get('origin',(0.,0.))
        yaw=src.get('heading',0.)*pi/180
        self.cs=cos(yaw);self.sn=sin(yaw)
        self.outline=src.get('outline')
        if self.mode=='lake':
            if not place.hull_check(self.outline):
                raise ValueError('lake: use a simple convex perimeter in order')
            self.patches=[self.outline]
            if abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in place.edges(self.outline)))<12.:
                raise ValueError('lake: perimeter must enclose at least 6 square metres')
        else:
            self.rows=src['sections']
            self.stations=[r['along'] for r in self.rows]
            if any(b-a<.7 for a,b in zip(self.stations,self.stations[1:])):
                raise ValueError('river: section stations must increase by at least 0.7 m')
            if any(abs(b['center']-a['center'])/(b['along']-a['along'])>1.5
                   for a,b in zip(self.rows,self.rows[1:])):
                raise ValueError('river: turn through more stations rather than an abrupt sideways channel')
            left=[self.point(r['along'],0.) for r in self.rows]
            right=[self.point(r['along'],1.) for r in self.rows]
            self.outline=left+right[::-1]
            self.patches=[[left[i],right[i],right[i+1],left[i+1]] for i in range(len(left)-1)]

    def interval(self, s):
        i=min(len(self.rows)-2,max(0,bisect_right(self.stations,s)-1))
        a,b=self.rows[i:i+2];k=(s-a['along'])/(b['along']-a['along'])
        return mix(a['center'],b['center'],k),mix(a['width'],b['width'],k)

    def point(self, station, side):
        mid,w=self.interval(station)
        u=mid+w*(side-.5)
        return (self.origin[0]+u*self.cs+station*self.sn,
                self.origin[1]+station*self.cs-u*self.sn)

    def contains(self, at):
        if self.mode=='lake':
            return place.contains(self.outline,at)
        x,z=at[0]-self.origin[0],at[1]-self.origin[1]
        u,s=x*self.cs-z*self.sn,x*self.sn+z*self.cs
        if not self.stations[0]-1e-7<=s<=self.stations[-1]+1e-7:
            return False
        center,w=self.interval(s)
        return abs(u-center)<=w*.5+1e-7

    def shore(self, at):
        return min(place.distance_to_segment(at,a,b) for a,b in place.edges(self.outline))


@dataclass
class Bridge:
    spec: dict
    a: tuple
    b: tuple
    ya: float
    yb: float

    def __post_init__(self):
        dx,dz=self.b[0]-self.a[0],self.b[1]-self.a[1]
        self.span=hypot(dx,dz)
        if not 2.8<=self.span<=18.:
            raise ValueError('bridge: deck length should be 2.8–18 m')
        self.axis=(dx/self.span,dz/self.span)
        self.cross=(-dz/self.span,dx/self.span)
        self.half=self.spec['width']*.5
        self.rise=self.spec.get('rise',.65)

    def offset(self, at):
        x,z=at[0]-self.a[0],at[1]-self.a[1]
        return ((x*self.axis[0]+z*self.axis[1])/self.span,x*self.cross[0]+z*self.cross[1])

    def xz(self,t,side=0.):
        x,z=(mix(x,y,t) for x,y in zip(self.a,self.b))
        return x+side*self.cross[0],z+side*self.cross[1]

    def height(self,t):
        return mix(self.ya,self.yb,t)+self.rise*4*t*(1-t)

    def point(self,t,side=0.,up=0.):
        x,z=self.xz(t,side)
        return x,self.height(t)+up,z

    def support(self,at):
        t,s=self.offset(at)
        if -1e-6<=t<=1.+1e-6 and abs(s)<=self.half+1e-6:
            return self.height(max(0.,min(1.,t)))
        return None


class Landform:
    def __init__(self,cfg):
        self.terrain=Terrain(cfg['terrain']) if 'terrain' in cfg else None
        self.water=Water(cfg['water']) if 'water' in cfg else None
        self.extra_water=()
        self.bridge=None
        if 'bridge' in cfg:
            s=cfg['bridge'];a,b=map(tuple,s['ends'])
            deck=Bridge(s,a,b,self.base(a),self.base(b))
            w=self.water
            for edge in (-deck.half,0.,deck.half):
                ends=[deck.xz(t,edge) for t in (0.,1.)]
                if any(w.contains(q) or w.shore(q)<.28 for q in ends):
                    raise ValueError('bridge: both full-width landings must stay on dry ground (at least 0.28 m from water)')
                active=[]
                for i in range(101):
                    t=i/100;q=deck.xz(t,edge)
                    if w.contains(q):
                        active.append(i)
                        if deck.height(t)-w.level<.22:
                            raise ValueError('bridge: water needs at least .22 m deck clearance all the way across')
                if not active or active!=list(range(active[0],active[-1]+1)):
                    raise ValueError('bridge: width must cross one continuous water channel, not skim or run along the shore')
                for t in (0.,1.):
                    if abs(self.base(deck.xz(t,edge))-deck.height(t))>.12:
                        raise ValueError('bridge: all deck corners must meet the adjacent bank')
            if abs(deck.yb-deck.ya)/deck.span+4*deck.rise/deck.span>.63:
                raise ValueError('bridge: use a longer deck or lower rise for a walkable approach')
            self.bridge=deck

    def base(self,at):
        return self.terrain.height(at) if self.terrain else 0.

    def wet(self,at):
        return bool(self.water and self.water.contains(at)) or any(place.contains(p,at) for p in self.extra_water)

    def travel_check(self,at,ctx,*,bridge_allowed=True):
        if self.terrain and not self.terrain.includes(at):
            raise ValueError(f'{ctx}: leave a supported margin inside the terrain grid')
        if self.wet(at) and not (bridge_allowed and self.bridge and self.bridge.support(at) is not None):
            raise ValueError(f'{ctx}: dry motion crosses open water; stage it on a bank or on the real deck')

    def validate_world(self,world,*,metric_earth=False):
        soil=world.get('earth_material') and not (metric_earth and self.terrain)
        if world.get('setting',{}).get('shelf') or world.get('fields') or world.get('yard'):
            raise ValueError('landform: use independent worlds instead of mixing with a flat shelf, paddy field or graded yard')
        if self.terrain and (soil or world.get('dressing')
                or any(o['kind'] not in {'tree','bamboo','outcrop','authored','practical','neighbor_house'} or o.get('mount')
                       for o in world.get('objects',[]))):
            raise ValueError('terrain: use supported planted trees, bamboo, outcrops, authored props or unmounted practicals; no flat houses, outdoor dressing or flat surface overlays on slopes')
        if self.water and (soil or world.get('dressing')):
            raise ValueError('water: keep the water polygon clear of flat dressing and earth passes; use supported bank props or ground cover')
        if self.terrain and self.water:
            # Flat basin or shelf at water level. Positive terrain within water
            # would otherwise show in an unsupported intersection of painters.
            w=self.water
            p=[q for a,b in place.edges(w.outline) for q in points(a,b,.28)]
            p.extend((x,z) for x in self.terrain.x for z in self.terrain.z if w.contains((x,z)))
            if any(not self.terrain.includes(q) or self.base(q)>w.level-.008 for q in p):
                raise ValueError('landform: keep the entire water basin below its level and inside the terrain grid')
        ids={o['id'] for group in ('objects','paths','ground','fields') for o in world.get(group,[])}
        if ((self.water and self.water.id in ids)
                or (self.bridge and self.bridge.spec['id'] in (ids|{self.water.id}))):
            raise ValueError('landform: duplicate location ID')
        for item in world.get('objects',[]):
            q=item['at'];self.travel_check(q,item['id'],bridge_allowed=False)
            if item['kind']=='outcrop':
                foot=place.rock_shape(item,0.)[0]
                for x,_,z in foot:
                    self.travel_check((x,z),item['id'],bridge_allowed=False)
                    if self.terrain and abs(self.base((x,z))-self.base(q))>.22:
                        raise ValueError(f'{item["id"]}: place the rock on a more even footing')
            if self.water and item['kind'] in place.HOUSES and self.water.shore(q)<3.5:
                raise ValueError(f'{item["id"]}: keep conventional houses back from the shoreline')
        for item in world.get('ground',[]):
            for a,b in place.edges(item['points']):
                for q in points(a,b):
                    self.travel_check(q,item['id'],bridge_allowed=False)
            if self.water and any(place.contains(item['points'],q) for patch in self.water.patches for q in patch):
                raise ValueError(f'{item["id"]}: ground patch encloses part of the water')
        for item in world.get('paths',[]):
            for q in route_marks(item['points'],item['width']*.5):
                self.travel_check(q,item['id'],bridge_allowed=False)

    def validate_shot(self,shot,cast):
        for a in shot['actors']:
            if (self.terrain or self.bridge) and a.get('contact')!='terrain' and cast[a['id']].get('rig')!='apparition':
                raise ValueError(f'{shot["id"]}/{a["id"]}: use terrain contact to ground feet on slopes and bridge decks')
            path=a['path'];ctx=f'{shot["id"]}/{a["id"]}'
            for q in route_marks([k['at'] for k in path],.16):
                self.travel_check(q,ctx)
        if self.water:
            for j in range(31):
                xyz=sample(shot['camera'],shot['duration']*j/30,'eye')
                if self.wet((xyz[0],xyz[2])) and xyz[1]<self.water.level+.17:
                    raise ValueError(f'{shot["id"]}: this water kit does not shoot from inside the water')
