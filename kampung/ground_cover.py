"""Optional metric ground cover, independent of camera, palette, and walk support."""
from dataclasses import dataclass
import math
import random

from PIL import Image,ImageDraw

from . import place
from .style import tint

# density, typical radius in metres, typical short-blade height, green fill
PRESETS={
    'home_yard':(.58,.77,.123,.46),
    'garden':(.77,.94,.141,.49),
    'cemetery':(.44,.64,.081,.38),
    'trail':(.44,.81,.081,.42),
    'street_verge':(.53,.69,.078,.39),
}

@dataclass(frozen=True)
class Patch:
    center:tuple
    radius:float
    rings:tuple
    tufts:tuple
    value:float
    authored:bool=False

def rect(x0,z0,x1,z1):
    return ((x0,z0),(x1,z0),(x1,z1),(x0,z1))

def _edge_distance(p,poly):
    return min(place.distance_to_segment(p,a,b) for a,b in place.edges(poly))

def _area(poly):
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in place.edges(poly)))*.5

def check(data):
    g=data.get('ground_cover')
    if not g:return
    name=data['id']+'.ground_cover'
    regions=g.get('regions',())
    clumps=g.get('grass',{}).get('clumps',())
    if not regions and not clumps:
        raise ValueError(f'{name}: give at least one growth region or an explicit grass clump')
    for polygon in (*regions,*g.get('exclude',())):
        if not place.hull_check(polygon) or _area(polygon)<.08:
            raise ValueError(f'{name}: use simple convex world polygons of at least .08 m²')
    # A bounded stage avoids scattering details across scenery beyond the playable set.
    if sum(_area(p) for p in regions)>2200:
        raise ValueError(f'{name}: use small playable zones totalling at most 2200 m²')
    extent=data.get('extent',75.)
    if any(max(abs(x),abs(z))>extent for p in regions for x,z in p):
        raise ValueError(f'{name}: growth regions must stay within the world extent')
    for i,c in enumerate(clumps):
        if max(map(abs,c['at']))+c['radius']>extent:
            raise ValueError(f'{name}.grass.clumps[{i}]: the full clump must stay within the world extent')

class Cover:
    def __init__(self, world, data):
        check(world.data)
        self.regions=tuple(tuple(map(tuple,p)) for p in data.get('regions',()))
        self.shelf=tuple(map(tuple,world.data.get('setting',{}).get('shelf',{}).get('outline',())))
        self.landform=world.landform
        self.context=data['context']
        default,scale,height,self.pigment=PRESETS[self.context]
        self.grass=data.get('grass')
        if self.grass is not None:height=self.grass.get('height',height)
        density=data.get('density',default)
        scale*=data.get('patch_scale',1.)
        self.paving=tuple(world.paving.values())
        self.paths=tuple((a,b,p['width']*.5+.10) for p in world.data.get('paths',())
                         for a,b in zip(p['points'],p['points'][1:]) if p['id'] not in world.paving)
        self.blocks=[tuple(map(tuple,p)) for p in data.get('exclude',())]
        self.blocks.extend(q.box for q in world.neighbors.values())
        for patch in world.data.get('ground',()):
            if patch.get('sealed'):
                outline=tuple(map(tuple,patch['points']))
                if not place.hull_check(outline):
                    raise ValueError(f"{world.data['id']}/{patch['id']}: a sealed surface needs a simple convex boundary")
                self.blocks.append(outline)
        for f in world.data.get('fields',()):
            (a,b),(x,z)=f['bounds'];self.blocks.append(rect(a-.11,b-.11,x+.11,z+.11))
        for d in world.decks:
            def local(a,b,c,e):
                return tuple(d.point(x,0,z)[::2] for x,z in rect(a,b,c,e))
            self.blocks.append(local(-d.hw-.11,d.edge-.08,d.hw+.11,d.hd+.11))
            self.blocks.append(local(-d.sw*.5-.15,d.base-.34,d.sw*.5+.15,d.edge+.08))
        for o in world.objects.values():
            if o['kind'] in ('house','outcrop','bed','bench','chair'):
                x,z=o['at'];w,d,*_=o.get('dimensions',[3.5,2.6,2.45])
                angle=math.radians(o.get('yaw',0.));cs,sn=math.cos(angle),math.sin(angle)
                self.blocks.append(tuple((x+a*cs-b*sn,z+a*sn+b*cs) for a,b in rect(-w*.5-.14,-d*.5-.14,w*.5+.14,d*.5+.14)))
        if world.yard:
            # The centre strip is the metric tread; nearby verges are eligible.
            yard=world.yard
            for a,b in zip(yard.rows,yard.rows[1:]):
                self.blocks.append(tuple(yard.point(k)[::2] for k in (a[2],a[3],b[3],b[2])))
        self.blocks=tuple(self.blocks)
        self.clumps=tuple((tuple(c['at']),c['radius'],c.get('height',height))
                          for c in (self.grass or {}).get('clumps',()))
        if not density and self.clumps:
            raise ValueError(f"{world.data['id']}.ground_cover: density 0 means bare ground; omit clumps")
        for i,(p,r,_) in enumerate(self.clumps):
            label=f"{world.data['id']}.ground_cover.grass.clumps[{i}]"
            if not self._safe(p,r):
                raise ValueError(f'{label}: move or shrink the full clump away from water, worn/paved routes and protected footprints')
            if any(math.dist(p,a)<.88*(r+b) for a,b,_ in self.clumps[:i]):
                raise ValueError(f'{label}: separate overlapping clumps or use one irregular patch here')
        self.patches=() if not density else self._scatter(world,density,scale,height,int(data.get('seed',286)))
        if density and not self.patches:
            raise ValueError(f"{world.data['id']}.ground_cover: no safe spot; grow outside worn paths/structures or use density 0")

    def allows(self,p,r=0.):
        in_clump=any(math.dist(p,a)+r<=size+1.e-8 for a,size,_ in self.clumps)
        return (in_clump or self._in_region(p,r)) and self._safe(p,r)

    def _in_region(self,p,r):
        return any(place.contains(poly,p) and _edge_distance(p,poly)>=r-1.e-8 for poly in self.regions)

    def _safe(self,p,r):
        if self.shelf and (not place.contains(self.shelf,p) or _edge_distance(p,self.shelf)<r-1.e-8):return False
        if self.landform:
            m=self.landform
            if m.wet(p) or (m.water and m.water.shore(p)<r+.13):return False
            if any(_edge_distance(p,q)<r+.10 for q in m.extra_water):return False
            if m.terrain and any(not m.terrain.includes(q) for q in (
                    (p[0]-r,p[1]-r),(p[0]+r,p[1]+r))):return False
            if m.bridge:
                t,s=m.bridge.offset(p)
                if -r/m.bridge.span<=t<=1+r/m.bridge.span and abs(s)<m.bridge.half+r+.18:return False
        if any(place.distance_to_segment(p,a,b)<w+r for a,b,w in self.paths):return False
        if any(not paver.allows_grass(p,r) for paver in self.paving):return False
        return not any(place.contains(poly,p) or _edge_distance(p,poly)<r for poly in self.blocks)

    def _scatter(self,world,density,scale,height,seed):
        rng=random.Random(seed)
        finished=[]
        def at(x,z):
            y=world.landform.base((x,z)) if world.landform else (world.yard.support((x,z)) if world.yard else None)
            return (x,0.003+(y if y is not None else 0.),z)
        def make(p,r,h,tuft_range=None):
            x,z=p
            count=rng.choice((10,11,12,13));angle=rng.uniform(0.,math.tau)
            squash=rng.uniform(.48,.88)
            radial=[]
            for k in range(count):
                turn=angle+(k+rng.uniform(-.17,.17))*math.tau/count
                gain=r*rng.uniform(.64,.99)
                radial.append((math.cos(turn)*gain,math.sin(turn)*gain*squash))
            # Metric feathers and blade roots share the existing terrain.
            rings=tuple(tuple(at(x+a*b,z+c*b) for a,c in radial) for b in (1.,.82,.65,.47))
            tufts=[]
            count_range=tuft_range or ((2,6) if self.context=='cemetery' else (4,10))
            for _ in range(rng.randrange(*count_range)):
                ori=rng.uniform(0,math.tau);radius=r*rng.uniform(.16,.67)
                px=x+math.cos(ori)*radius;pz=z+math.sin(ori)*radius*squash
                tufts.append((at(px,pz),h*rng.uniform(.48,1.24),rng.uniform(-1.,1.)))
            return Patch(at(x,z),r,rings,tuple(tufts),rng.uniform(.74,1.18),bool(tuft_range))

        # Keep intentionally placed clumps independent of the first optional
        # scatter polygon. A future change to fill does not re-roll these.
        for p,r,h in self.clumps:
            count=min(25,max(6,round(10*r)+4))
            finished.append(make(p,r,h,(count,max(count+1,round(count*1.35)))))
        for region in self.regions:
            area=_area(region);length=len(finished)
            xs,zs=zip(*region);x0,x1=min(xs),max(xs);z0,z1=min(zs),max(zs)
            want=min(145-len(finished),max(1,round(area*density*.50/(math.pi*scale**2*.65))))
            if want<=0:break
            for _ in range(want*22+20):
                if len(finished)-length>=want:break
                r=scale*rng.uniform(.50,1.28);x=rng.uniform(x0,x1);z=rng.uniform(z0,z1);p=x,z
                if not self._in_region(p,r) or not self._safe(p,r):continue
                if any(math.hypot(x-b.center[0],z-b.center[2])<.74*(r+b.radius) for b in finished):continue
                finished.append(make(p,r,height))
        return tuple(finished)

def near_cover_in_frame(cover, camera):
    """Portrait board preflight only; ray/occlusion and color are human review."""
    for patch in cover.patches:
        for root,height,_ in patch.tufts:
            uv=camera.point(root)
            if not uv or not (.015*camera.width<uv[0]<.985*camera.width and
                              .58*camera.height<uv[1]<.99*camera.height):
                continue
            if camera.pixels(root)*height>=5.:
                return True
    return False


def paint(img,c,p,cover,t=0.,wind=0.,weather=None):
    if not cover.patches:return
    visible=[]
    for patch in cover.patches:
        px=c.pixels(patch.center);mid=c.point(patch.center)
        if px is None or mid is None:continue
        rad=px*patch.radius
        if rad<2.4 or not -2*rad<mid[0]<c.width+2*rad or not -rad<mid[1]<c.height+2*rad:continue
        dep=c.depth(patch.center)
        distance=max(.12,1.-max(0.,dep-7.)/40.)
        visible.append((patch,distance,min(1.,(rad-2.4)/4.)))
    if not visible:return
    mask=Image.new('L',img.size); draw=ImageDraw.Draw(mask)
    # Paint bands from thin fringe to denser centre, preserving underlying dirt texture.
    for n,dense in enumerate((.15,.39,.69,1.)):
        for patch,distance,subpixel in visible:
            ring=patch.rings[n]
            alpha=round(255*cover.pigment*patch.value*dense*distance*subpixel)
            for a,b in place.edges(ring):
                xy=c.polygon([patch.center,a,b])
                if len(xy)>=3:draw.polygon(xy,fill=alpha)
    tone=tint(p['leaf'],p['seed'],.24 if p.get('night') else .36)
    img.paste(tone,(0,0,img.width,img.height),mask)
    d=ImageDraw.Draw(img)
    for patch,distance,_ in visible:
        ink=tint(p['soil'],tone,.27+.63*distance)
        tip=tint(ink,p['seed'],.44*distance)
        wx,wz=weather.wind_field(t,patch.center[::2]) if weather else (0.,0.)
        for (x,y,z),h,k in patch.tufts:
            sp=c.pixels((x,y,z))
            if sp is None or sp*h<3.7:continue
            # A shared gust is optional; roots never move. Meter-size leaves, not screen grain.
            sway=min(wind*h*.47,patch.radius*.15)*math.sin(t*2.1+x*.7+z*.58)
            for j,shift in enumerate((-.76,-.29,.25,.66)):
                px=x+shift*h*.39;pz=z+k*shift*h*.31
                bend=min(h*.86,patch.radius*.16)
                xy=c.polygon([(px-h*.104,y,pz),(px+h*.098,y,pz),
                              (px+shift*h*.54+sway+wx*bend,y+h*(.75+.18*(j%2)),pz+k*h*.25+wz*bend)])
                if len(xy)>=3:d.polygon(xy,fill=tip if j==1 else ink)
