"""Small authored settlement shells with actual banks, paths and spacing."""
from math import cos,sin,radians,dist

from . import place
from .style import colour,tint
from .three_ground import intersect,touches


def rectangle(a,b,c,d):
    return ((a,c),(b,c),(b,d),(a,d))


def road_panels(source,margin=.075):
    offset=source['width']*.5+margin
    for a,b in zip(source['points'],source['points'][1:]):
        dx,dz=b[0]-a[0],b[1]-a[1];l=dist(a,b)
        if l<.001:continue
        x,z=dz*offset/l,-dx*offset/l
        yield ((a[0]-x,a[1]-z),(a[0]+x,a[1]+z),(b[0]+x,b[1]+z),(b[0]-x,b[1]-z))


class Neighbor:
    def __init__(self,w,src):
        self.cfg=src.get('neighbor',{})
        self.src=src
        self.id=src['id'];self.name=f"{w.data['id']}/{self.id}"
        self.x,self.z=src['at']
        a=radians(src.get('yaw',0.))
        self.cs,self.sn=cos(a),sin(a)
        width,depth,self.height=src['dimensions'];self.hw=width*.5;self.hd=depth*.5
        self.support=w.landform.base if w.landform else w.path_support
        self.porch=self.cfg.get('porch',.62)
        self.eave=.25
        self.box=self.polygon(-self.hw-.18,self.hw+.18,-self.hd-max(self.eave,self.porch)-.10,self.hd+.23)
        self.occupied=self.polygon(-self.hw,self.hw,-self.hd,self.hd)
        points=(*self.occupied,*(self.project(u,0.,-self.hd-self.porch)[::2] for u in (-self.hw*.56,self.hw*.56)))
        if any(max(abs(x),abs(z))>w.data.get('extent',75.) for x,z in self.box):
            self.fail('the whole light shell must fit inside the authored playable world')
        if w.landform:
            m=w.landform
            if m.terrain and not all(m.terrain.includes(pt) for pt in self.box):
                self.fail('support the entire footprint inside the terrain grid')
            if m.water and touches(self.box,m.water.outline):
                self.fail('dry neighbor houses must not extend into water')
        for route in w.data.get('paths',()):
            cells=w.paving[route['id']].cells if route['id'] in w.paving else road_panels(route)
            if any(touches(self.box,q) for q in cells):
                self.fail('the neighboring wall, eave or porch overlaps a walking route')
        for f in w.data.get('fields',()):
            (a,c),(b,d)=f['bounds']
            if touches(self.box,rectangle(a,b,c,d)):self.fail('do not build over paddy water')
        for d in w.decks:
            q=tuple(d.point(u,0,v)[::2] for u,v in rectangle(-d.hw-.35,d.hw+.35,d.base-.29,d.hd+.35))
            if touches(self.box,q):self.fail('leave a gap to the hero house, stairs and eaves')
        for obj in w.objects.values():
            if obj['kind']!='house':continue
            x,z=obj['at'];a,b,_=obj.get('dimensions',[3.5,2.6,2.45])
            if touches(self.box,rectangle(x-a*.5-.32,x+a*.5+.32,z-b*.5-.34,z+b*.5+.34)):
                self.fail('leave a gap to the conventional hero house')
        ys=[self.support(xz) for xz in points]
        if max(ys)-min(ys)>.81:self.fail('this light shell needs a moderate terrace; reshape its placement instead of a floating wall')
        self.floor=max(ys)+self.cfg.get('plinth',.18)
        self.rise=self.cfg.get('roof_rise',.78)
        self.shape=self.cfg.get('roof_shape','gable')

    def fail(self,msg):
        raise ValueError(f'{self.name}.neighbor: {msg}')

    def project(self,x,y,z):
        return self.x+x*self.cs-z*self.sn,y,self.z+x*self.sn+z*self.cs

    def point(self,x,y,z):
        return self.project(x,y+self.floor,z)

    def polygon(self,a,b,c,d):
        return tuple(self.project(x,0,z)[::2] for x,z in rectangle(a,b,c,d))

    def lamp(self):
        lamps=self.cfg.get('porch_light',0.)
        if not lamps:return None
        x=-self.hw*.52;y=min(self.height-.3,1.65)
        return dict(pos=self.point(x,y,-self.hd-.09),wall=self.point(0,0,-self.hd),
                    normal=(self.sn,0.,-self.cs),radius=1.13,intensity=lamps,mount=True)

    def mesh(self,p):
        w,d,h=self.hw,self.hd,self.height
        daylight=not p.get('night',False)
        wall=tint(colour(self.src.get('wall',p['wall'])),p['ink'],.15 if daylight else .37)
        roof=tint(colour(self.src.get('roof',p['roof'])),p['sky_mid'],.09 if daylight else .20)
        plank=tint(wall,p['trim'],.34)
        dark=tint(plank,p['ink'],.67)
        bright=tint(wall,p['seed'],.19)
        def face(points,col):
            return ([self.point(x,y,z) for x,y,z in points],col)
        def block(a,b,L,H,c,e,tone):
            side=tint(tone,p['ink'],.22)
            return (face(((a,L,c),(b,L,c),(b,H,c),(a,H,c)),tone),
                    face(((b,L,e),(a,L,e),(a,H,e),(b,H,e)),side),
                    face(((a,L,e),(a,L,c),(a,H,c),(a,H,e)),side),
                    face(((b,L,c),(b,L,e),(b,H,e),(b,H,c)),tone),
                    face(((a,H,c),(b,H,c),(b,H,e),(a,H,e)),tone))
        shell=rectangle(-w,w,-d,d)
        # Earth follows each lower edge. The plinth does not hover on slopes.
        for i in range(4):
            a,b=shell[i],shell[(i+1)%4]
            low=[self.project(u,self.support(self.project(u,0,v)[::2])-.037,v) for u,v in (a,b)]
            yield low+[self.point(b[0],.16,b[1]),self.point(a[0],.16,a[1])],tint(dark,wall,.44)
        yield from block(-w,w,0.,h,-d,d,wall)
        r=self.rise; X=w+self.eave;Z=d+self.eave
        if self.shape=='hip':
            short=d*.50
            F=(0,h+r,-short);B=(0,h+r,short)
            a,b,c,e=(-X,h-.075,-Z),(X,h-.075,-Z),(X,h-.075,Z),(-X,h-.075,Z)
            for k,n in enumerate(((a,b,F),(b,c,B,F),(c,e,B),(e,a,F,B))):
                yield face(n,tint(roof,p['ink'],k*.058))
        elif self.shape=='shed':
            yield face(((-X,h+r,-Z),(X,h+.12,-Z),(X,h+.12,Z),(-X,h+r,Z)),roof)
            yield face(((-w,h,-d),(w,h,-d),(w,h+.12,-d),(-w,h+r,-d)),plank)
            yield face(((-w,h,d),(w,h,d),(w,h+.12,d),(-w,h+r,d)),plank)
            yield face(((-w,h,-d),(-w,h,d),(-w,h+r,d),(-w,h+r,-d)),plank)
            yield face(((w,h,d),(w,h,-d),(w,h+.12,-d),(w,h+.12,d)),wall)
        else:
            yield face(((-X,h-.08,-Z),(0,h+r,-Z),(0,h+r,Z),(-X,h-.08,Z)),roof)
            yield face(((0,h+r,-Z),(X,h-.08,-Z),(X,h-.08,Z),(0,h+r,Z)),tint(roof,p['ink'],.16))
            yield face(((-w,h,-d),(w,h,-d),(0,h+r,-d)),wall)
            yield face(((w,h,d),(-w,h,d),(0,h+r,d)),plank)
        # A few real trim surfaces at human scale. These are silhouettes of
        # closed/inaccessible neighboring homes, not an interior renderer.
        door_h=min(h-.19,1.91);du=w*.24
        yield from block(du-.37,du+.37,.047,door_h,-d-.021,-d-.01,dark)
        yield from block(du-.42,du-.368,0.,door_h+.069,-d-.048,-d-.012,plank)
        yield from block(du+.368,du+.42,0.,door_h+.069,-d-.048,-d-.012,plank)
        f=min(.46,w*.29);cx=-w*.43
        lo=min(.99,h*.43);hi=min(h-.36,lo+.56)
        yield from block(cx-f,cx+f,lo-.048,hi+.06,-d-.038,-d-.011,plank)
        yield from block(cx-f+.058,cx+f-.058,lo,hi,-d-.043,-d-.039,dark)
        if self.cfg.get('side_window',True):
            yield from block(w+.006,w+.021,lo-.042,hi+.043,-d*.47,-d*.025,plank)
            yield from block(w+.022,w+.032,lo,hi,-d*.43,-d*.05,dark)
        # A modest shutter and sill give the rear elevation a direction,
        # without copying the front porch or cutting a hole in this shell.
        back=w*.17; aperture=min(.38,w*.29)
        yield from block(back-aperture,back+aperture,lo,hi-.09,d+.009,d+.027,plank)
        yield from block(back-aperture+.054,back+aperture-.054,lo+.045,hi-.14,d+.027,d+.036,dark)
        yield from block(back-aperture-.055,back+aperture+.055,lo-.046,lo,d+.005,d+.065,bright)
        if self.porch>=.20:
            l=min(w-.08,max(.54,w*.68));deck=-d-self.porch
            yield from block(-l,l,-.13,.047,deck,-d,plank)
            for x in (-l+.09,l-.09):
                z=deck+.10
                base=self.support(self.project(x,0,z)[::2])-self.floor-.003
                yield from block(x-.053,x+.053,base,min(door_h+.29,h-.07),z-.05,z+.05,plank)
            y=min(door_h+.29,h-.07)
            yield face(((-l-.09,y-.12,deck-.09),(l+.09,y-.12,deck-.09),
                         (l+.09,y+.11,-d),(-l-.09,y+.11,-d)),tint(roof,p['ink'],.05))
        lamp=self.lamp()
        if lamp:
            x=-w*.52;y=min(h-.3,1.65)
            yield from block(x-.066,x+.066,y-.079,y+.086,-d-.109,-d-.035,plank)
            glow=dark if daylight else tint((216,154,91),p['seed'],.17)
            yield from block(x-.039,x+.039,y-.041,y+.045,-d-.125,-d-.110,glow)


def compile_world(w):
    out=[]
    for o in w.objects.values():
        if o['kind']!='neighbor_house':continue
        q=Neighbor(w,o)
        if any(touches(q.box,b.box) for b in out):q.fail('neighbor footprints overlap; allow a real side gap')
        out.append(q)
    if len(out)>24:raise ValueError(f"{w.data['id']}: keep at most 24 detailed neighbor shells in a single playable set")
    return {q.id:q for q in out}


def validate_setting(data):
    row=data.get('setting',{}).get('settlement')
    if not row:return
    ids=row['homes']
    houses={o['id'] for o in data.get('objects',()) if o['kind'] in place.HOUSES}
    if len(set(ids))!=len(ids) or any(v not in houses for v in ids):
        raise ValueError(f"{data['id']}.settlement: use distinct existing house IDs, not a title or a tree")


def validate_view(shot,data):
    if shot.get('settlement_view') and not data.get('setting',{}).get('settlement'):
        raise ValueError(f"{shot['id']}: settlement_view needs an authored settlement intent and houses for this world")


def audit(project,cast,worlds,treatment):
    from .habitation import audit as evaluate
    return evaluate(project,cast,worlds,treatment)


def shell_checks(world,shot):
    """Neighbor homes deliberately have no traversable interior."""
    from .landform import points
    from .camera import Camera
    for h in world.neighbors.values():
        def inside(q):
            return place.contains(h.occupied,q)
        for a in shot['actors']:
            path=[k['at'] for k in a['path']]
            if any(inside(q) for l,r in zip(path,path[1:]) for q in points(l,r,.075)):
                h.fail(f'{shot["id"]}/{a["id"]} enters a background shell; stage an exterior route or use a full house')
            if len(path)==1 and inside(path[0]):
                h.fail(f'{shot["id"]}/{a["id"]} stands inside a background shell')
        for i in range(17):
            c=Camera.at(450,800,shot['camera'],shot['duration']*i/16.)
            if h.floor-.08<c.eye[1]<h.floor+h.height+h.rise+.10 and inside(c.eye[::2]):
                h.fail(f'{shot["id"]} puts an eye inside a background shell; use a timber/bilik interior for that shot')
