"""Opt-in metric environment builder shared by planning, support and Hybrid picture."""
from itertools import combinations
from math import ceil, cos, hypot, pi, sin
from random import Random

from . import place
from .landform import Water, points, route_marks
from .three_ground import area as signed_area
from .style import colour, tint


def clamp(x):return max(0.,min(1.,x))


def smooth(x):
    x=clamp(x)
    return x*x*(3.-2.*x)



def edge(p,panel):
    return min(place.distance_to_segment(p,a,b) for a,b in place.edges(panel))


def grow(scene):
    """Build only shared input geometry; original authored dictionaries stay untouched."""
    e=scene.get('environment')
    if not e:return scene
    stage=e.get('sculpt')
    if not stage:
        if e.get('paddies'):raise ValueError('environment.paddies: start from the measured sculpted terrain')
        return scene
    from .three_ground import touches
    old=scene.get('landform',{})
    if old.get('terrain'):raise ValueError('environment.sculpt: choose a sculpt or the existing explicit terrain grid, not both')
    emax=scene.get('extent',75.)
    bounds=stage['bounds'];x,z=bounds[0];X,Z=bounds[1]
    spacing=stage.get('spacing',.65)
    nx,nz=ceil((X-x)/spacing),ceil((Z-z)/spacing)
    if X-x<4. or Z-z<4. or nx>96 or nz>96 or max(map(abs,(x,z,X,Z)))>emax:
        raise ValueError('environment.sculpt: set ordered in-world bounds at least 4 m wide and at most 96 steps on each axis')
    if min((X-x)/nx,(Z-z)/nz)<.40:
        raise ValueError('environment.sculpt: spacing would create cells below .40 m')
    axis=lambda a,b,n:[a+(b-a)*i/n for i in range(n+1)]
    xx=axis(x,X,nx);zz=axis(z,Z,nz)
    paddies=e.get('paddies',[])
    river=Water(old['water']) if 'water' in old else None
    names={o['id'] for k in ('objects','paths','ground','fields') for o in scene.get(k,())}
    if river:names.add(river.id)
    if old.get('bridge'):names.add(old['bridge']['id'])
    for f in paddies:
        ident=f['id'];panel=f['outline']
        if ident in names:raise ValueError(f'{ident}: duplicate location ID')
        names.add(ident)
        if not place.hull_check(panel) or any(not (x+.4<=a<=X-.4 and z+.4<=b<=Z-.4) for a,b in panel):
            raise ValueError(f'{ident}: use a simple convex paddy outline inside the terrain margin')
        if river and touches(river.outline,panel):
            raise ValueError(f'{ident}: a bounded paddy cannot overlap the open channel')
    if any(touches(a['outline'],b['outline']) for a,b in combinations(paddies,2)):
        raise ValueError('environment.paddies: leave separate dry bunds between individual fields')
    dx,dz=stage.get('slope',(0.,0.));base=stage.get('level',0.)
    ox,oz=stage.get('origin',(0.,0.))
    forms=stage.get('forms',())
    detail=stage.get('relief',.065);phase=stage.get('seed',12)*.317
    border=spacing*1.45
    if river:
        bank=stage.get('channel_bank',2.8)
        reach=bank+border+.15
        rbox=(min(q[0] for q in river.outline)-reach, min(q[1] for q in river.outline)-reach,
              max(q[0] for q in river.outline)+reach,max(q[1] for q in river.outline)+reach)
    def height(a,b):
        y=base+(a-ox)*dx+(b-oz)*dz
        y+=detail*(.68*sin(.69*a+.34*b+phase)+.32*cos(.49*a-.63*b+phase*.7))
        for m in forms:
            u,v=m['at'];r,s=m['radii']
            q=((a-u)/r)**2+((b-v)/s)**2
            if q<1.:y+=m['rise']*(1-q)**2
        for f in paddies:
            # Lower a common substrate under the true contained surface.
            # Extra apron ensures interpolated triangles at the shore are submerged.
            poly=f['outline'];d=edge((a,b),poly)
            if place.contains(poly,(a,b)):d=-d
            weight=1.-smooth((d-border*.56)/(border*1.75))
            y+=(min(y,f['level']-f.get('depth',.15))-y)*weight
        if river and rbox[0]<a<rbox[2] and rbox[1]<b<rbox[3]:
            d=river.shore((a,b))
            if river.contains((a,b)):d=-d
            weight=1.-smooth((d-border*.69)/bank)
            y+=(min(y,river.level-stage.get('channel_depth',.23))-y)*weight
        return round(y,5)
    terra=dict(x=xx,z=zz,heights=[[height(a,b) for a in xx] for b in zz],
               max_grade=stage.get('max_grade',.59))
    return {**scene,'landform':{**old,'terrain':terra}}


class Staging:
    def __init__(self,world,spec):
        self.world=world
        self.spec=spec
        self.paddies=tuple(spec.get('paddies',()))
        # Existing travel checks (including actor paths and grass) use the same wet query.
        if self.paddies:world.landform.extra_water=tuple(x['outline'] for x in self.paddies)
        self.seed=spec.get('seed',261)
        self.growth=[]
        self.contacts=[]
        groves=spec.get('groves',())
        if sum(g['count'] for g in groves)>100:
            raise ValueError('environment.groves: no more than 100 planting candidates for the scene')
        if len({g['id'] for g in groves})!=len(groves):
            raise ValueError('environment.groves: use distinct group IDs')
        if self.paddies:
            for obj in world.objects.values():
                if world.landform.wet(obj['at']):
                    raise ValueError(f"{obj['id']}: ordinary set pieces must stay on dry paddy banks")
            for n in world.neighbors.values():
                from .three_ground import touches
                if any(touches(n.box,f['outline']) for f in self.paddies):
                    raise ValueError(f"{n.id}: the full house footprint must stay off paddy water")
        look=spec.get('look',{})
        if 'fog' in look and look['fog'][1]<=look['fog'][0]+4.:
            raise ValueError('environment.look.fog needs ordered near/far distances at least 4 m apart')
        self._validate_fields()
        self._plant()
        self._foundations()

    def _validate_fields(self):
        w=self.world
        for f in self.paddies:
            poly=f['outline']
            tr=w.landform.terrain
            pts=[q for a,b in place.edges(poly) for q in points(a,b,.18)]
            pts.extend((a,b) for b in tr.z for a in tr.x if place.contains(poly,(a,b)))
            if (sum((max(p[i] for p in poly)-min(p[i] for p in poly))**2 for i in (0,1))*.5 /
                    f.get('spacing',.40)**2)>5800:
                raise ValueError(f"{f['id']}: choose a smaller paddy or wider plant spacing before production")
            if any(tr.height(q)>f['level']-.006 for q in pts):
                raise ValueError(f"{f['id']}: paddy water pierces its basin; reduce slopes, widen the dry bank or lower the surrounding grade with a landform")
        if not self.paddies:return
        for path in w.data.get('paths',()):
            if any(w.landform.wet(q) for q in route_marks(path['points'],path['width']*.5+.14)):
                raise ValueError(f"{path['id']}: the full path must stay on a dry paddy bund")

    def _plant(self):
        w=self.world
        excl=[]
        for o in w.objects.values():
            if o['kind'] in place.HOUSES:
                d=o.get('dimensions',[3.,2.5,2.2])
                excl.append((o['at'],hypot(*d[:2])*.54+o.get('porch',.6)))
            elif o['kind'] in ('tree','bamboo'):excl.append((o['at'],.65))
        for g in self.spec.get('groves',()):
            rng=Random(self.seed+g.get('seed',0)+sum((i+1)*ord(c) for i,c in enumerate(g['id'])))
            if any(not place.hull_check(p) for p in g.get('exclude',())):
                raise ValueError(f"{g['id']}: planting exclusions must be convex polygons")
            if g['height'][0]>g['height'][1]:raise ValueError(f"{g['id']}: heights must be ordered")
            size=len(self.growth)
            cx,cz=g['at'];rx,rz=g['radii'];low,high=g['height']
            clustered=[(rng.uniform(-.49,.49),rng.uniform(-.49,.49)) for _ in range(3)]
            for j in range(g['count']*28):
                if len(self.growth)-size>=g['count']:break
                ox,oz=clustered[j%3]
                u,v=rng.gauss(ox,.31),rng.gauss(oz,.31)
                if u*u+v*v>.92:continue
                p=(cx+rx*u,cz+rz*v)
                h=rng.uniform(low,high)
                clear={'banana':.54,'bamboo':.46,'broadleaf':.69}[g['species']] + g.get('clearance',.18)
                if w.landform and w.landform.wet(p):continue
                if w.landform and w.landform.terrain:
                    if any(not w.landform.terrain.includes(q) or
                        abs(w.landform.base(q)-w.landform.base(p))>.22
                        for q in ((p[0]+clear,p[1]),(p[0]-clear,p[1]),(p[0],p[1]+clear),(p[0],p[1]-clear))):continue
                if max(map(abs,p))+clear>w.data.get('extent',75.):continue
                if any(hypot(p[0]-q[0],p[1]-q[1])<r+clear for q,r in excl):continue
                if any(place.distance_to_segment(p,a,b)<q['width']*.5+clear
                  for q in w.data.get('paths',()) for a,b in zip(q['points'],q['points'][1:])):continue
                if any(place.contains(poly,p) or edge(p,poly)<clear
                       for poly in [*g.get('exclude',()),*(q['points'] for q in w.data.get('ground',()) if q.get('sealed')),*(f['outline'] for f in self.paddies)]):continue
                if w.landform and w.landform.water and w.landform.water.shore(p)<clear:continue
                excl.append((p,clear))
                self.growth.append(dict(x=p[0],z=p[1],y=w.path_support(p),height=h,kind=g['species'],group=g['id'],yaw=rng.uniform(0,2*pi),
                    width=rng.uniform(.72,1.27),hue=rng.random(),seed=rng.randrange(1,65000)))
            if len(self.growth)==size:
                raise ValueError(f"{g['id']}: no safe planted positions; move the grove or leave more space between route, water and buildings")

    def _foundations(self):
        w=self.world
        for o in w.objects.values():
            k=o['kind']
            if k not in place.HOUSES|{'tree','bamboo','outcrop','bench'}:continue
            h,d=o.get('dimensions',[.8,1.2,1.0])[:2]
            x,z=o['at']; r=min(3.6,max(.40,h*.6,d*.6))
            self.contacts.append([x,z,r,.34 if k in place.HOUSES else .24])
        for g in self.growth:
            self.contacts.append([g['x'],g['z'],min(1.07,g['height']*.22),.20])
        for o in w.data.get('instances',()):
            if 'at' in o:
                self.contacts.append([*o['at'],.56,.18])
        self.contacts=self.contacts[:24]

    def banks(self,p,soil=None):
        """Low earthen lips make each water boundary a real 3-D profile."""
        base=self.world.landform.base if self.world.landform else None
        raw=(soil if soil is not None else self.world.data.get('earth_material',{})).get('color',p['soil'])
        clay=tint(colour(raw),p['ink'],.26)
        soil=tint(colour(raw),p['seed'],.12)
        for f in self.paddies:
            poly=f['outline'];y=f['level'];direction=1. if signed_area(poly)>0 else -1.
            radii=[]
            for a,b in place.edges(poly):
                dx,dz=b[0]-a[0],b[1]-a[1];m=hypot(dx,dz)
                radii.append((direction*dz/m,-direction*dx/m))
            sections=[]
            for i,(a,b) in enumerate(poly):
                prev,now=radii[i-1],radii[i]
                dot=1.+prev[0]*now[0]+prev[1]*now[1]
                normal=((prev[0]+now[0])/max(.44,dot),(prev[1]+now[1])/max(.44,dot))
                def panel(offset,lift,clamp_y=True):
                    x,z=a+normal[0]*offset,b+normal[1]*offset
                    y0=base((x,z))+.007
                    return (x,max(y0,y+lift) if clamp_y else y0,z)
                sections.append((panel(-.026,.005),panel(.102,.062),panel(.27,.035),panel(.60,0.,False)))
            for i,a in enumerate(sections):
                b=sections[(i+1)%len(sections)]
                for j,(u,v) in enumerate(((clay,soil),(soil,soil),(soil,clay))):
                    yield [a[j],b[j],b[j+1],a[j+1]],[u,u,v,v]

    def rice(self,p):
        groups=[]
        for f in self.paddies:
            poly=f['outline'];d=f.get('spacing',.40)
            height=f.get('height',.35)
            seed=f.get('seed',self.seed)
            rng=Random(seed)
            rad=f.get('heading',9.)*pi/180
            sn,cs=sin(rad),cos(rad)
            to_local=lambda x,z:(x*cs+z*sn,-x*sn+z*cs)
            local=[to_local(*q) for q in poly]
            x,z=map(min,zip(*local));X,Z=map(max,zip(*local))
            if (X-x)*(Z-z)/(d*d)>3500:raise ValueError(f"{f['id']}: reduce plant footprint or widen row spacing")
            plants=[]
            for j in range(ceil((Z-z)/(d*1.24))):
                for i in range(ceil((X-x)/d)):
                    a=x+(i+rng.uniform(.12,.86))*d
                    b=z+(j+rng.uniform(.14,.84))*d*1.24
                    q=(a*cs-b*sn,a*sn+b*cs)
                    if not place.contains(poly,q) or edge(q,poly)<.18 or rng.random()<.078:continue
                    plants.append([*q,height*rng.uniform(.59,1.28),rng.random(),rng.random()])
            tone=colour(f['color']) if 'color' in f else tint(p['paddy'],p['haze'],.27)
            groups.append(dict(level=f['level'],outline=poly,plants=plants,tone=tone,seed=seed))
        if sum(len(g['plants']) for g in groups)>6500:
            raise ValueError('environment.paddies: keep this painted world at most 6,500 actual rice clumps')
        return groups

    def validate_shot(self,shot):
        for o in shot.get('actors',()):
            if not self.paddies:continue
            for q in route_marks([k['at'] for k in o['path']],.16):
                if any(place.contains(f['outline'],q) for f in self.paddies):
                    raise ValueError(f"{shot['id']}/{o['id']}: keep dry actor blocking above the paddy water")
