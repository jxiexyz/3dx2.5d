"""Episode-local scenery and character overlays. No user code or external assets."""
import math
from .motion import sample
from .style import colour,tint

def check_objects(objects):
    for o in objects:
        if o['kind']!='authored':
            if 'drip' in o or 'runoff' in o:raise ValueError(f"{o['id']}: water requires an authored source surface")
            continue
        if 'drip' in o:
            spot=o['drip'];local=(spot['source'][1]-spot['surface'])*o.get('scale',1.)
            if not max(.06, 3.6*spot.get('radius',.006)+.01)<=local<=4.0 or spot['release']<spot.get('build',.8):
                raise ValueError(f"{o['id']}: drip needs a positive 0.06–4 m fall and a nonnegative start")
        if 'runoff' in o:
            for a,b in zip(o['runoff'],o['runoff'][1:]):
                if b['t']<=a['t'] or math.hypot(a['at'][0]-b['at'][0],a['at'][2]-b['at'][2])<.001:
                    raise ValueError(f"{o['id']}: runoff needs a distinct ordered continuous path")
        ids=set()
        for p in o['parts']:
            if p['id'] in ids:raise ValueError(f"{o['id']}: repeated part {p['id']}")
            ids.add(p['id'])
            pts=p['points']; k=p['kind']
            if not ((k=='polygon' and 3<=len(pts)<=42) or (k=='line' and 2<=len(pts)<=42) or (k=='box' and len(pts)==2)):
                raise ValueError(f"{o['id']}/{p['id']}: incorrect number of points")
            if k=='box' and any(b-a<.012 for a,b in zip(*pts)):
                raise ValueError(f"{o['id']}/{p['id']}: box corners must have positive dimensions")
            if k=='polygon':
                a=pts[0]
                area=0.
                for b,c in zip(pts[1:],pts[2:]):
                    u=[y-x for x,y in zip(a,b)];v=[y-x for x,y in zip(a,c)]
                    area+=math.sqrt(sum((u[i]*v[(i+1)%3]-u[(i+1)%3]*v[i])**2 for i in range(3)))
                if area<1e-6:raise ValueError(f"{o['id']}/{p['id']}: degenerate polygon")
            if len({tuple(x) for x in pts})!=len(pts):raise ValueError(f"{o['id']}/{p['id']}: repeated points")
            if p.get('offset_keys'):
                ts=[x['t'] for x in p['offset_keys']]
                if ts[0]!=0 or any(b<=a for a,b in zip(ts,ts[1:])):
                    raise ValueError(f"{o['id']}/{p['id']}: offset keys must start at zero and rise strictly")
            if p.get('turn'):
                ts=[x['t'] for x in p['turn']]
                if ts[0]!=0 or any(b<=a for a,b in zip(ts,ts[1:])):
                    raise ValueError(f"{o['id']}/{p['id']}: turn keys must start at zero and rise strictly")
                if 'pivot' not in p:raise ValueError(f"{o['id']}/{p['id']}: turn needs a pivot")

def check_overlays(cast):
    for person in cast:
        if 'wardrobe' in person and person.get('rig')!='illustrated':
            raise ValueError(f"{person['id']}: layered wardrobe needs the illustrated human rig")
        parts=person.get('parts',[])
        if len({p['id'] for p in parts})!=len(parts):raise ValueError(f"{person['id']}: repeated wearable ID")
        for p in parts:
            n=len(p['points'])
            if ((p['kind']=='polygon' and n<3)
                or (p['kind']=='ellipse' and n!=2)
                or (p['kind']=='ellipse' and any(x>=y for x,y in zip(*p['points'])))):
                raise ValueError(f"{person['id']}/{p['id']}: invalid overlay points")
            if len(set(p.get('views',[])))!=len(p.get('views',[])):
                raise ValueError(f"{person['id']}/{p['id']}: duplicate view")

def rotate(x,y,z,angle,axis='y'):
    a=math.radians(angle);c,s=math.cos(a),math.sin(a)
    if axis=='z':return x*c-y*s,x*s+y*c,z
    if axis=='x':return x,y*c-z*s,y*s+z*c
    return x*c-z*s,y,x*s+z*c

def transform(world,o,pt,part=None,elapsed=0.):
    p=pt
    if part and part.get('turn'):
        pv=part['pivot'];a=sample(part['turn'],elapsed,'deg')
        g=rotate(*(x-y for x,y in zip(p,pv)),a,part.get('axis','z'))
        p=tuple(x+y for x,y in zip(g,pv))
    if part and part.get('offset_keys'):
        shift=sample(part['offset_keys'],elapsed,'at')
        p=tuple(a+b for a,b in zip(p,shift))
    sc=o.get('scale',1.)
    x,y,z=rotate(*(q*sc for q in p),o.get('yaw',0.))
    at=o['at']
    origin=o.get('_world_origin')
    if origin is not None:return x+origin[0],y+origin[1],z+origin[2]
    base=world.path_support(at)+o.get('lift',0.)
    return x+at[0],y+base,z+at[1]

def anchor(world,o,part_id=None,elapsed=0.):
    if part_id:
        p=next(x for x in o['parts'] if x['id']==part_id)
        a=p.get('anchor') or tuple(sum(q[i] for q in p['points'])/len(p['points']) for i in range(3))
        return transform(world,o,a,p,elapsed)
    return transform(world,o,o.get('anchor',[0.,.6,0.]))

def source_points(p):
    if p['kind']!='box':return p['points']
    (a,b,c),(d,e,f)=p['points']
    return [(a,b,c),(a,e,c),(d,e,c),(d,b,c),(a,b,f),(a,e,f),(d,e,f),(d,b,f)]

def sample_planes(world,o,c,elapsed):
    faces=[]
    for p in o['parts']:
        pts=[transform(world,o,q,p,elapsed) for q in source_points(p)]
        if p['kind']=='line':
            faces.append((pts,p,False));continue
        indexes=([list(range(len(pts)))] if p['kind']=='polygon' else
                 [([0,1,2,3]),([4,5,6,7]),([1,2,6,5]),([0,3,7,4]),([0,1,5,4]),([3,2,6,7])])
        for i,ii in enumerate(indexes):faces.append(([pts[j] for j in ii],p,i))
    if c is None:return faces
    return sorted(faces,key=lambda a:sum(c.depth(x) for x in a[0])/len(a[0]),reverse=True)

def paint_world(d,c,p,world,o,elapsed):
    for pts,part,face in sample_planes(world,o,c,elapsed):
        depth=sum(c.depth(x) for x in pts)/len(pts)
        base=tint(colour(part['color']),p['haze'],min(.50,max(0.,depth-8.)*.011))
        shade=tint(base,p['ink'],((0.,.17,.0,.25,.10,.26)[face] if part['kind']=='box' else 0.))
        if part['kind']=='line':
            xy=[c.point(a) for a in pts]
            if all(q is not None for q in xy):
                d.line(xy,fill=base,joint='curve',width=max(1,round(part.get('stroke',.023)*c.height*c.lens/max(c.near,depth))))
        else:
            xy=c.polygon(pts)
            if len(xy)>=3:d.polygon(xy,fill=shade)

def paint_actor_parts(d,design,view,anchors,scale,colorize):
    """Anchors are screen projections of actual body or hands. Offsets use body height."""
    for part in design.get('parts',[]):
        if view not in part.get('views',('front','rear','left','right')):continue
        pt=anchors.get(part['anchor'])
        if pt is None:continue
        x,y=pt
        xy=[(x+u*scale,y+v*scale) for u,v in part['points']]
        ink=colorize(part['color'])
        if part['kind']=='polygon':d.polygon(xy,fill=ink)
        else:d.ellipse((*xy[0],*xy[1]),fill=ink)
