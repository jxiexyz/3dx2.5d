"""World-space paving on the same metre grid as contact and ground cover."""
from bisect import bisect_right
from math import cos, dist, pi, sin
from random import Random

from . import place
from .style import colour, tint

EPS = 1.e-8


def cross(a, b, p):
    return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])


def edges(seq):
    return zip(seq, (*seq[1:], seq[0]))


def area(poly):
    return sum(a[0]*b[1]-b[0]*a[1] for a,b in edges(poly))*.5 if len(poly)>2 else 0.


def intersect(subject, convex):
    """Clip an XZ polygon against a convex XZ panel, with either winding."""
    winding=1. if area(convex)>0. else -1.
    for a,b in edges(convex):
        if not subject:return ()
        out=[]
        for p,q in edges(subject):
            u,v=winding*cross(a,b,p),winding*cross(a,b,q)
            if u>=-EPS:out.append(p)
            if (u < -EPS) != (v < -EPS):
                s=max(0.,min(1.,u/(u-v)))
                out.append((p[0]+(q[0]-p[0])*s,p[1]+(q[1]-p[1])*s))
        subject=[]
        for p in out:
            if not subject or dist(p,subject[-1])>EPS:subject.append(p)
        if len(subject)>1 and dist(subject[0],subject[-1])<EPS:subject.pop()
    return tuple(subject) if abs(area(subject))>EPS else ()


def touches(poly, other):
    if any(place.contains(other,p) for p in poly) or any(place.contains(poly,p) for p in other):return True
    for a,b in edges(poly):
        for x,y in edges(other):
            if max(a[0],b[0])+EPS<min(x[0],y[0]) or max(x[0],y[0])+EPS<min(a[0],b[0]):continue
            if max(a[1],b[1])+EPS<min(x[1],y[1]) or max(x[1],y[1])+EPS<min(a[1],b[1]):continue
            if cross(a,b,x)*cross(a,b,y)<=EPS and cross(x,y,a)*cross(x,y,b)<=EPS:return True
    return False


class Ribbon:
    def __init__(self, world, spec):
        self.spec=spec
        self.worn=spec.get('worn',False)
        self.cfg=cfg=spec.get('paving',{})
        self.name=f"{world.data['id']}/{spec['id']}."+('worn' if self.worn else 'paving')
        if self.worn and 'paving' in spec:self.fail('choose worn dirt or paving, not both')
        self.width=spec['width']
        self.rise=spec.get('rise',.021 if self.worn else .026)
        self.relief=cfg.get('relief',.012)
        self.gap=cfg.get('joint',.010)
        self.base=world.landform.base if world.landform else lambda p:0.
        self.terrain=world.landform.terrain if world.landform else None
        self.tiles=[]
        self.kerbs=[]
        if self.worn and not .008<=self.rise<=.055:
            self.fail('use a low .008–.055 m tread, not a raised platform')
        if not self.worn and not self.relief+.005<=self.rise<=.085:
            self.fail('rise must be relief + at least 5 mm and no more than .085 m; omit rise for .026 m')
        self.centres=tuple(map(tuple,spec['points']))
        self.station=[0.]
        unit=[]
        for a,b in zip(self.centres,self.centres[1:]):
            length=dist(a,b)
            if length<.40:self.fail('space consecutive route marks at least .40 m apart')
            self.station.append(self.station[-1]+length)
            unit.append(((b[0]-a[0])/length,(b[1]-a[1])/length))
        if self.station[-1]>75.:self.fail('keep each playable paved run at most 75 m long')
        self.miters=[]
        for i in range(len(self.centres)):
            a=unit[max(0,i-1)];b=unit[min(len(unit)-1,i)]
            dot=a[0]*b[0]+a[1]*b[1]
            if dot<cos(58.*pi/180.):self.fail('split a sharp turn into smaller curves (at most 58 degrees per mark)')
            self.miters.append(((a[1]+b[1])/(1.+dot),-(a[0]+b[0])/(1.+dot)))
        self.cells=tuple(self.quad(i,a,b,-self.width*.5,self.width*.5)
                         for i,(a,b) in enumerate(zip(self.station,self.station[1:])))
        if any(not place.hull_check(q) for q in self.cells):
            self.fail('inside edge folds on itself; lengthen the segment or narrow the route')
        for j,p in enumerate(self.cells):
            if any(intersect(p,q) for q in self.cells[:j]):
                self.fail('the paved run overlaps itself; separate the bends')
        self.validate_surface(world)
        if self.worn:
            self.bands=[]
            profile=((-.50,0.,0.),(-.39,.72,.13),(-.25,1.,.49),
                     (0.,1.,.55),(.26,1.,.46),(.40,.70,.12),(.50,0.,0.))
            for i,(a,b) in enumerate(zip(self.station,self.station[1:])):
                for (l,h,f),(r,j,k) in zip(profile,profile[1:]):
                    corners=self.quad(i,a,b,l*self.width,r*self.width)
                    self.bands.append(((corners[0],corners[1],corners[2]),(h,j,j),(f,k,k)))
                    self.bands.append(((corners[0],corners[2],corners[3]),(h,j,h),(f,k,f)))
            return
        pitch_a,pitch_b=cfg.get('brick',[.235,.115])
        if cfg.get('lay','lengthwise')=='crosswise':pitch_a,pitch_b=pitch_b,pitch_a
        inner_l,inner_r=-self.width*.5,self.width*.5
        rng=Random(cfg.get('seed',73))
        def course(pitch,start_phase):
            stations=[0.];phase=start_phase*pitch
            while phase<self.station[-1]-.055:
                if phase>.055:stations.append(phase)
                phase+=pitch
            return [*stations,self.station[-1]]
        kerb=cfg.get('kerb')
        if kerb:
            size=kerb.get('width',.17)
            pitch=kerb.get('unit_length',.76)+self.gap
            for side in (-1,1):
                if kerb.get('side','left') not in ('both','left' if side<0 else 'right'):continue
                l,r=((-self.width*.5,-self.width*.5+size) if side<0 else
                     (self.width*.5-size,self.width*.5))
                if side<0:inner_l=r
                else:inner_r=l
                stations=course(pitch,1.)
                for a,b in zip(stations,stations[1:]):
                    self.kerbs.append((a+self.gap*.38,b-self.gap*.38,l+self.gap*.24,r-self.gap*.40,rng.uniform(-1.,1.)))
        width=inner_r-inner_l
        if width<.22:self.fail('kerb courses leave less than .22 m for the sidewalk or path field')
        count=max(2,round(width/(pitch_b+self.gap)))
        self.row_width=width/count
        for row in range(count):
            lo=inner_l+row*self.row_width+self.gap*.5
            hi=lo+self.row_width-self.gap
            stations=course(pitch_a+self.gap,.5 if row%2 else 1.)
            for a,b in zip(stations,stations[1:]):
                if b-a<.045:continue
                self.tiles.append((a+self.gap*.5,b-self.gap*.5,lo,hi,rng.uniform(-1.,1.)))
        if len(self.tiles)+len(self.kerbs)>3600:self.fail('reduce length/width or use larger pavers (at most 3,600 per run)')

    def fail(self, message):
        raise ValueError(f'{self.name}: {message}')

    def point(self, seg, station, side):
        t=(station-self.station[seg])/(self.station[seg+1]-self.station[seg])
        a,b=self.centres[seg:seg+2]
        m,n=self.miters[seg:seg+2]
        return tuple(x+(y-x)*t+side*(u+(v-u)*t) for x,y,u,v in zip(a,b,m,n))

    def quad(self,i,a,b,l,r):
        return (self.point(i,a,l),self.point(i,a,r),self.point(i,b,r),self.point(i,b,l))

    def parts(self,a,b,l,r):
        idx=max(0,bisect_right(self.station,a)-1)
        for i in range(idx,len(self.cells)):
            start=max(a,self.station[i]);end=min(b,self.station[i+1])
            if end-start>EPS:yield i,start,end,self.quad(i,start,end,l,r)
            if self.station[i+1]>=b-EPS:break

    def support(self,p):
        if self.worn:
            for panel,ys,_ in self.bands:
                if place.contains(panel,p):
                    t=barycentric(panel,p)
                    return self.base(p)+self.rise*sum(q*v for q,v in zip(ys,t))
            return None
        # Includes physical top corners, not the radius caps of a dirt route.
        if any(place.contains(q,p) or any(place.distance_to_segment(p,a,b)<EPS for a,b in edges(q)) for q in self.cells):
            return self.base(p)+self.rise
        return None

    def allows_grass(self,p,r):
        return not any(place.contains(q,p) or min(place.distance_to_segment(p,a,b) for a,b in edges(q))<r+.13
                       for q in self.cells)

    def validate_surface(self,world):
        extent=world.data.get('extent',75.)
        for cell in self.cells:
            if any(max(abs(x),abs(z))>extent or (self.terrain and not self.terrain.includes((x,z))) for x,z in cell):
                self.fail('the full mitered surface must stay on the world or terrain grid')
            if world.landform and world.landform.water and touches(cell,world.landform.water.outline):
                self.fail('brick paving cannot occupy water; use a bridge for the crossing')
            if world.landform and world.landform.bridge:
                bridge=world.landform.bridge
                outline=tuple(bridge.xz(t,s) for t,s in ((.012,-bridge.half),(.012,bridge.half),(.988,bridge.half),(.988,-bridge.half)))
                if intersect(cell,outline):self.fail('do not overlap the bridge deck; meet the dry landing')
            for f in world.data.get('fields',()):
                (x,z),(a,b)=f['bounds']
                if touches(cell,((x,z),(a,z),(a,b),(x,b))):self.fail('paving must stay outside paddy water')
            if world.yard:
                for strip in world.yard.strips:
                    for tri,_ in strip:
                        if intersect(cell,tuple(world.yard.point(v)[::2] for v in tri)):
                            self.fail('meet the graded yard at its edge; do not pave over its separately authored support')
            for d in world.decks:
                slab=tuple(d.point(x,0,z)[::2] for x,z in ((-d.hw,d.edge),(d.hw,d.edge),(d.hw,d.hd),(-d.hw,d.hd)))
                stair=tuple(d.point(x,0,z)[::2] for x,z in ((-d.sw*.5,d.base),(d.sw*.5,d.base),(d.sw*.5,d.edge),(-d.sw*.5,d.edge)))
                if any(intersect(cell,q) for q in (slab,stair) if abs(area(q))>EPS):
                    self.fail('meet the foot of the steps; do not overlap the porch or house')

    def top(self,panel,rise):
        for piece in terrain_polygons(panel,self.terrain):
            yield [(x,self.base((x,z))+rise,z) for x,z in piece]

    def wall(self,a,b,low,high):
        # Subdivide on ground face boundaries to keep sidewalls tucked into
        # real terrain. The subdivisions meet at exactly the same positions.
        la,lb=(low,low) if isinstance(low,(int,float)) else low
        ha,hb=(high,high) if isinstance(high,(int,float)) else high
        cuts=[0.,1.]
        if self.terrain:
            tr=self.terrain
            def split(u,v):
                den=cross(a,b,v)-cross(a,b,u)
                if abs(den)<EPS:return
                if cross(a,b,u)*cross(a,b,v)>EPS:return
                k=cross(u,v,a)-cross(u,v,b)
                if abs(k)<EPS:return
                t=cross(u,v,a)/k
                if EPS<t<1.-EPS:cuts.append(t)
            xx=sorted((a[0],b[0]));zz=sorted((a[1],b[1]))
            i0=max(0,bisect_right(tr.x,xx[0])-1);i1=min(len(tr.x)-2,bisect_right(tr.x,xx[1])-1)
            j0=max(0,bisect_right(tr.z,zz[0])-1);j1=min(len(tr.z)-2,bisect_right(tr.z,zz[1])-1)
            for j in range(j0,j1+1):
                for i in range(i0,i1+1):
                    x,X=tr.x[i:i+2];z,Z=tr.z[j:j+2]
                    for p,q in (((x,z),(X,Z)),((X,z),(X,Z)),((x,Z),(X,Z))):split(p,q)
        cuts=sorted(set(round(c,10) for c in cuts))
        def point(t,height,end):
            p=tuple(x+(y-x)*t for x,y in zip(a,b))
            return p[0],self.base(p)+height+(end-height)*t,p[1]
        for u,v in zip(cuts,cuts[1:]):
            if v-u>EPS:yield [point(u,la,lb),point(v,la,lb),point(v,ha,hb),point(u,ha,hb)]

    def worn_mesh(self,w,p,*,soil=None,swatch=None):
        loam=w.data.get('earth_material') if soil is None else soil
        base=earth_color(loam,p,self.terrain)
        used=colour(swatch or self.spec.get('color',tint(base,p['bund'],.35)))
        if p.get('night'):used=tint(used,p['ink'],.35)
        for panel,heights,cover in self.bands:
            for piece in terrain_polygons(panel,self.terrain):
                vertices=[];colors=[]
                for x,z in piece:
                    t=barycentric(panel,(x,z))
                    h=sum(b*v for b,v in zip(heights,t))
                    edge=sum(b*v for b,v in zip(cover,t))
                    y=self.base((x,z))
                    here=surface_tone(base,self.terrain,(x,z),p)
                    # Independently authored track color is muted towards the
                    # existing loam, with metres-wide wear; avoid sawtooth noise.
                    bias=.77+.17*sin(z*1.47+x*.71)+.067*sin(z*.49-x*1.64)
                    colors.append(tint(here,used,min(.85,max(0.,edge*bias))))
                    vertices.append((x,y+h*self.rise+.001,z))
                yield [[tuple(round(float(v),6) for v in q) for q in vertices],colors]

    def mesh(self,p,*,paint=None):
        dark=p['ink'];night=p.get('night',False)
        clay=colour(paint or self.cfg.get('color',self.spec.get('color','#9b6245')))
        clay=tint(clay,dark,.41 if night else .19)
        bed=tint(clay,p['soil'],.57)
        joint=tint(bed,dark,.26 if night else .30)
        side=tint(bed,dark,.17)
        low=self.rise-self.relief
        for cell in self.cells:
            yield from ((panel,joint) for panel in self.top(cell,low))
        for cell in self.cells:
            for e in (1,3):
                yield from ((panel,side) for panel in self.wall(cell[e],cell[(e+1)%4],-.009,low))
        for a,b in ((self.cells[0][0],self.cells[0][1]),(self.cells[-1][2],self.cells[-1][3])):
            yield from ((panel,side) for panel in self.wall(a,b,-.009,low))
        bevel=min(.006,self.gap*.46,self.relief*.47)
        kerb=colour(self.cfg.get('kerb',{}).get('color','#8c8d83'))
        kerb=tint(kerb,dark,.40 if night else .17)
        units=[(*q,clay,.10) for q in self.tiles]+[(*q,kerb,.048) for q in self.kerbs]
        for a,b,l,r,v,material,variation in units:
            tone=tint(material,p['seed'] if v>0 else dark,abs(v)*variation)
            side=tint(tone,dark,.28)
            for i,u,w,outer in self.parts(a,b,l,r):
                # A shared mitre between path segments is not a mortar joint.
                inset_a=max(u,a+bevel); inset_b=min(w,b-bevel)
                local_l,local_r=l+bevel,r-bevel
                if inset_b-inset_a<EPS:inset_a,inset_b=u,w
                inner=self.quad(i,inset_a,inset_b,local_l,local_r)
                yield from ((f,tone) for f in self.top(inner,self.rise))
                for k,(A,B) in enumerate(edges(outer)):
                    if (k==0 and u>a+EPS) or (k==2 and w<b-EPS):continue
                    C,D=inner[(k+1)%4],inner[k]
                    tone_edge=tint(tone,dark,.11+.075*k)
                    yield from ((f,side) for f in self.wall(A,B,low-.001,self.rise-bevel))
                    # Piecewise height sampler on the narrow bevel; the
                    # inner edge meets the top, outer meets the side face.
                    f=[(x,self.base((x,z))+self.rise-h,z) for (x,z),h in zip((A,B,C,D),(bevel,bevel,0.,0.))]
                    yield f,tone_edge


def barycentric(panel,p):
    c=cross(*panel)
    u=cross(panel[1],panel[2],p)/c
    v=cross(panel[2],panel[0],p)/c
    return u,v,1.-u-v


def earth_color(loam,p,terrain):
    from . import earth
    if loam is not None:return earth.tone(loam,p)
    return colour((terrain.colour if terrain else None) or p['soil'])


def surface_tone(base,tr,pt,p):
    if not tr:return base
    # Match the triangle tone of the real hillside. This is not a flat patch
    # stamped over two independently shaded slopes at the junction.
    i=min(len(tr.x)-2,max(0,bisect_right(tr.x,pt[0])-1))
    j=min(len(tr.z)-2,max(0,bisect_right(tr.z,pt[1])-1))
    x,X=tr.x[i:i+2];z,Z=tr.z[j:j+2]
    k=0 if (pt[1]-z)/(Z-z)<=(pt[0]-x)/(X-x) else 1
    tri,dx,dz=tr.faces[(j*(len(tr.x)-1)+i)*2+k]
    mid=sum(q[1] for q in tri)/3.
    grade=max(0.,min(.28,.06+dx*.19+dz*.13))
    return tint(tint(base,p['seed'],min(.33,max(0.,mid*.042))),p['ink'],grade)


def compile_ribbons(world):
    ribbons=tuple(Ribbon(world,s) for s in world.data.get('paths',()) if 'paving' in s or s.get('worn'))
    if sum(len(p.tiles)+len(p.kerbs) for p in ribbons)>5400:
        raise ValueError(f"{world.data['id']}.paving: keep the scene below 5,400 actual tiles")
    for i,r in enumerate(ribbons):
        if any(intersect(a,b) for q in ribbons[:i] for a in r.cells for b in q.cells):
            r.fail('two paved paths overlap; use a single route or meet them edge-to-edge')
    return {p.spec['id']:p for p in ribbons}


def terrain_polygons(panel,tr):
    """Split a polygon at actual terrain triangles, not a floating flat tile."""
    if not tr:
        yield panel
        return
    xx,zz=zip(*panel)
    i0=max(0,bisect_right(tr.x,min(xx))-1);i1=min(len(tr.x)-2,bisect_right(tr.x,max(xx))-1)
    j0=max(0,bisect_right(tr.z,min(zz))-1);j1=min(len(tr.z)-2,bisect_right(tr.z,max(zz))-1)
    for j in range(j0,j1+1):
        for i in range(i0,i1+1):
            idx=2*(j*(len(tr.x)-1)+i)
            for corners,_,_ in tr.faces[idx:idx+2]:
                hit=intersect(panel,tuple(v[::2] for v in corners))
                if hit:yield hit

def lawn(world, p, *, paint=None):
    """Produce one non-overlapping feather per patch and feathered ink blades."""
    g=world.cover
    spec=g.grass
    tr=world.landform.terrain if world.landform else None
    slope=world.landform.base if world.landform else (world.yard.support if world.yard else lambda _:0.)
    # Explicit grass color remains under the authored day/night palette.
    if paint is not None or 'color' in spec:
        leaf=tint(colour(paint or spec['color']),p['ink'],.42 if p.get('night') else .19)
    else:leaf=tint(p['leaf'],p['seed'],.36 if not p.get('night') else .24)
    feather=[]; blades=[]
    for patch in g.patches:
        # An intentional clump reads as a low mat with blades, not scattered tall stalks.
        peak=min(.80 if patch.authored else .75,g.pigment*patch.value*(1.62 if patch.authored else 1.21))
        ring=patch.rings[0]
        origin=patch.center[::2]
        def fade(poly, levels):
            den=cross(*poly)
            if abs(den)<EPS:return
            for part in terrain_polygons(poly,tr):
                for j in range(1,len(part)-1):
                    for x,z in (part[0],part[j],part[j+1]):
                        u=cross(poly[1],poly[2],(x,z))/den
                        v=cross(poly[2],poly[0],(x,z))/den
                        alpha=max(0.,min(1.,levels[0]*u+levels[1]*v+levels[2]*(1.-u-v)))
                        feather.append(((x,(slope((x,z)) or 0.)+.005,z),leaf,alpha))
        mid=[(origin[0]+(q[0]-origin[0])*.57,origin[1]+(q[2]-origin[1])*.57) for q in ring]
        for i,edge in enumerate(ring):
            j=(i+1)%len(ring);a,b=edge[::2],ring[j][::2];c,d=mid[i],mid[j]
            fade((origin,c,d),(peak,peak*.72,peak*.72))
            fade((c,a,b),(peak*.72,0.,0.))
            fade((c,b,d),(peak*.72,0.,peak*.72))
        for (x,_,z),h,k in patch.tufts:
            turn=k*pi
            for i in range(5):
                angle=turn+i*2.39996
                dx,dz=cos(angle),sin(angle)
                ht=h*(.60+.075*i)
                width=ht*(.205-.012*i if patch.authored else .153-.011*i)
                r=ht*(.04+.031*i)
                px,pz=x+dx*r,z+dz*r
                y=(slope((px,pz)) or 0.)+.001
                bend=spec.get('lean',.66)*ht
                root=(px,y,pz)
                left=(px-width*dz,y,pz+width*dx); right=(px+width*dz,y,pz-width*dx)
                collar=(px+dx*bend*.27,y+ht*.53,pz+dz*bend*.27)
                q=(collar[0]-dz*width*.55,collar[1],collar[2]+dx*width*.55)
                w=(collar[0]+dz*width*.55,collar[1],collar[2]-dx*width*.55)
                tip=(px+dx*bend,y+ht,pz+dz*bend)
                shade=tint(leaf,p['soil'],.13)
                glow=tint(leaf,p['seed'],.20+(i%3)*.042)
                blades.append(([left,root,collar,q],shade,y))
                blades.append(([root,right,w,collar],glow,y))
                blades.append(([q,collar,tip],shade,y))
                blades.append(([collar,w,tip],glow,y))
    return feather,blades
