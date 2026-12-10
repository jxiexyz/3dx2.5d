"""Authored place hierarchy and a small metric landscape pass. No generated scenery."""
from math import cos, hypot, pi, sin
from PIL import Image, ImageDraw
from .motion import sample
from .style import colour, tint

HOUSES = {'house', 'bilik_house', 'stilt_house', 'timber_house', 'neighbor_house'}
PLANTS = {'tree', 'bamboo'}

def groups(data):
    """Index the exact location components the camera can show."""
    out = {}
    for key in ('objects', 'paths', 'fields', 'ground'):
        for item in data.get(key, ()):
            out[item['id']] = item.get('kind', key), item
    land=data.get('landform',{})
    for k in ('water','bridge'):
        if k in land:
            item=land[k]
            if item['id'] in out:
                raise ValueError(f"{data['id']}: repeated location ID {item['id']}")
            out[item['id']]=(item.get('mode',k),item)
    for item in data.get('setting', {}).get('ridges', ()):
        if item['id'] in out:
            raise ValueError(f"{data['id']}: repeated location ID {item['id']}")
        out[item['id']] = 'ridge', item
    return out

def distance_to_segment(q, a, b):
    dx, dz = b[0]-a[0], b[1]-a[1]
    den = dx*dx + dz*dz
    u = max(0., min(1., ((q[0]-a[0])*dx+(q[1]-a[1])*dz)/den)) if den else 0.
    return hypot(q[0]-a[0]-u*dx, q[1]-a[1]-u*dz)

def edges(points):
    return zip(points[-1:] + points[:-1], points)

def contains(points, q, tolerance=1e-6):
    x, z = q
    inside = False
    for (a,b),(c,d) in edges(points):
        if distance_to_segment(q,(a,b),(c,d))<=tolerance:
            return True
        if (b>z)!=(d>z) and x < a+(z-b)*(c-a)/(d-b):
            inside = not inside
    return inside

def hull_check(points):
    # A convex perimeter prevents disconnected near-plane pieces and invisible
    # cut-throughs. Requiring turn consistency also rejects bowties.
    if len({tuple(q) for q in points}) != len(points):
        return False
    turns = []
    for a,b,c in zip(points[-1:]+points[:-1], points, points[1:]+points[:1]):
        cross = (b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])
        if abs(cross)>1e-6:
            turns.append(cross)
    # A star can have the same turn sign at each vertex; check all vertices
    # lie on the same side of each edge as well.
    if not turns or min(turns)*max(turns)<0:
        return False
    sign = 1 if turns[0]>0 else -1
    return all(sign*((b[0]-a[0])*(q[1]-a[1])-(b[1]-a[1])*(q[0]-a[0]))>=-1e-6
               for a,b in edges(points) for q in points)

def check(data):
    st = data.get('setting')
    for o in data.get('objects', ()):
        if o['kind'] == 'outcrop':
            w,d,h = o['dimensions']
            if w>12 or d>12 or h>4 or h>2.2*min(w,d):
                raise ValueError(f"{o['id']}: use plausible rock dimensions (width/depth ≤12 m, height ≤4 m and not a narrow tower)")
    if st is None:
        return
    ctx = f"{data['id']}.setting"
    catalog = groups(data)
    refs = [st['landmark'], *st.get('cues', [])]
    if len(set(refs))!=len(refs) or any(ref not in catalog for ref in refs):
        raise ValueError(f"{ctx}: use one existing landmark and distinct existing cue IDs")
    kind = catalog[st['landmark']][0]
    match = {'home': HOUSES, 'forest': PLANTS|{'ridge'}, 'mountain': {'ridge','outcrop','paths'},
             'village': HOUSES|{'paths','fields'}, 'river': {'river','bridge'}, 'lake': {'lake'}, 'custom': None}[st['context']]
    if match is not None and kind not in match:
        raise ValueError(f"{ctx}: {kind} does not establish {st['context']}; choose a matching landmark or custom")
    for pid in st.get('route', ()):
        if pid not in catalog or catalog[pid][0]!='paths':
            raise ValueError(f"{ctx}: route {pid} must reference an authored path ID")
    if st.get('route') and kind in {'stilt_house','bilik_house'} and st['context']=='home':
        from .stilt_stage import Deck
        home=Deck.from_obj(catalog[st['landmark']][1]); x,_,z=home.point(0,0,home.base)
        if not any(distance_to_segment((x,z),a,b)<=r['width']*.5+.24
                   for r in (catalog[pid][1] for pid in st['route'])
                   for a,b in zip(r['points'],r['points'][1:])):
            raise ValueError(f"{ctx}: home route does not meet {st['landmark']}'s stairs; align to the bottom tread")
    for ridge in st.get('ridges', ()):
        crest = ridge['crest']
        if any(b[0]-a[0]<.25 for a,b in zip(crest,crest[1:])):
            raise ValueError(f"{ctx}/{ridge['id']}: crest x coordinates must increase left to right in world metres")
        if max(q[1] for q in crest)<.5:
            raise ValueError(f"{ctx}/{ridge['id']}: crest must rise above .5 m at some point")
    if st.get('shelf'):
        outline = st['shelf']['outline']
        if not hull_check(outline):
            raise ValueError(f"{ctx}: shelf outline must be a simple convex perimeter in order")
        for key in ('paths','ground','fields'):
            for item in data.get(key, ()):
                pts = item.get('points')
                if pts is None:
                    (x,z),(a,b) = item['bounds']
                    pts = [(x,z),(x,b),(a,z),(a,b)]
                if any(not contains(outline,q) for q in pts):
                    raise ValueError(f"{ctx}/{item['id']}: {key} goes beyond the solid shelf")
                if key=='paths' and any(min(distance_to_segment(q,a,b) for a,b in edges(outline))
                                        < item['width']*.5-.005 for q in pts):
                    raise ValueError(f"{ctx}/{item['id']}: path is wider than its solid shelf clearance")
        for item in data.get('objects', ()):
            if not contains(outline, item['at']):
                raise ValueError(f"{ctx}/{item['id']}: object base is outside the solid shelf")
            if item['kind']=='outcrop' and any(not contains(outline,(x,z)) for x,_,z in rock_shape(item,0)[0]):
                raise ValueError(f"{ctx}/{item['id']}: outcrop footprint overhangs the solid shelf")

def validate_shot(world, shot):
    st = world.data.get('setting',{})
    shelf = st.get('shelf')
    if shelf:
        # Camera may look over the edge; an actor with ordinary ground contact cannot.
        for a in shot['actors']:
            if any(not contains(shelf['outline'],k['at']) for k in a['path']):
                raise ValueError(f"{shot['id']}/{a['id']}: acting path is outside the solid shelf")
            if min(distance_to_segment(k['at'],j,h) for k in a['path'] for j,h in edges(shelf['outline']))<.12:
                raise ValueError(f"{shot['id']}/{a['id']}: keep a 0.12 m stance margin on the solid shelf")
    rocks = [o for o in world.objects.values() if o['kind']=='outcrop']
    for rock in rocks:
        if rock['dimensions'][2]<.24:
            continue
        fp = [(x,z) for x,_,z in rock_shape(rock,0)[0]]
        # Uniform spatial sampling also catches a long keyframe segment through a rock.
        for a in shot['actors']:
            keys = a['path']
            for k,q in zip(keys,keys[1:] or keys):
                n = 1+int(hypot(k['at'][0]-q['at'][0], k['at'][1]-q['at'][1])/.09)
                if any(contains(fp, sample(keys,k['t']+(q['t']-k['t'])*i/n,'at')) for i in range(n+1)):
                    raise ValueError(f"{shot['id']}/{a['id']}: acting path crosses solid outcrop {rock['id']}")

def _pol(d,c,points,col):
    xy = c.polygon(points)
    if len(xy)>=3:
        d.polygon(xy,fill=col)

def _falloff(depth, start, end):
    t = min(1.,max(0.,(depth-start)/(end-start)))
    return t*t*(3.-2.*t)

def ridge_mesh(r, bottom):
    # The same path of the ridgeline stays fixed in world space across cameras.
    crest=[tuple(v) for v in r['crest']]
    # Let both ends descend into the same ground instead of exposing an
    # unintentional vertical cutoff when the camera tracks sideways.
    span=crest[-1][0]-crest[0][0]
    margin=max(3.,min(44.,span*.22))
    ax,_,az=crest[0]; bx,_,bz=crest[-1]
    crest=[(ax-margin,bottom,az),*crest,(bx+margin,bottom,bz)]
    base=[(x,bottom,z) for x,_,z in crest]
    return [(crest[i],crest[i+1],base[i+1],base[i]) for i in range(len(crest)-1)]

def paint_land(img,d,c,p,data):
    st=data['setting']
    shelf=st.get('shelf')
    ext=data.get('extent',75.)
    floor=p['soil'] if not shelf else tint(p['hill_near'],p['haze'],.18)
    height=0. if not shelf else -shelf['drop']
    horizon=max(0,min(c.height,round(c.horizon)))
    if shelf and horizon<c.height:
        # Smooth contact at the horizon: no hard horizontal "sea line". The
        # tint is local to open valley below the horizon, not a global fog filter.
        end=min(c.height,horizon+round(.082*c.height))
        strip=Image.new('L',(1,max(1,end-horizon)))
        strip.putdata([round(255*_falloff(j,0,max(1,end-horizon-1))) for j in range(strip.height)])
        img.paste(floor,(0,horizon,c.width,end),strip.resize((c.width,strip.height)))
        if end<c.height:d.rectangle((0,end,c.width,c.height),fill=floor)
    elif not shelf:
        d.rectangle((0,horizon,c.width,c.height),fill=floor)
    # Walls fade into the projected valley. A base actually meets the valley;
    # it never stops above it like a floating backdrop in a descending camera.
    faces=[]
    for r in st.get('ridges', ()):
        for face in ridge_mesh(r,height):
            dep=sum(c.depth(a) for a in face)/len(face)
            if all(c.depth(a)<=c.near for a in face):continue
            base=tint(colour(r.get('color',p['hill_near'])),p['haze'],
                      .08+.64*_falloff(dep,14.,150.))
            rise=face[1][1]-face[0][1]
            ink=tint(base,p['hill_far'],.08+.08*max(0.,min(1.,rise/9.)))
            faces.append((dep,face,ink))
    for _,(a,b,g,h),col in sorted(faces,key=lambda v:v[0],reverse=True):
        def level(t):return (a[0],a[1]+(h[1]-a[1])*t,a[2]),(b[0],b[1]+(g[1]-b[1])*t,b[2])
        prev=(a,b)
        for j in range(1,10):
            k=j/9.; v=level(k)
            _pol(d,c,[*prev,v[1],v[0]],tint(col,floor,_falloff((j-.65)/9.,.06,.86)))
            prev=v
    if shelf:
        outline=shelf['outline'];fill=colour(shelf.get('color',p['soil']))
        drop=shelf['drop']
        skirt=shelf.get('skirt',0.)
        cx,cz=(sum(v)/len(outline) for v in zip(*outline))
        def foot(x,z):
            length=hypot(x-cx,z-cz) or 1.
            return x+skirt*(x-cx)/length,-drop,z+skirt*(z-cz)/length
        walls=[]
        for (x,z),(a,b) in edges(outline):
            face=[(x,0,z),(a,0,b),foot(a,b),foot(x,z)]
            dep=sum(c.depth(q) for q in face)*.25
            shade=.39+.23*abs(a-x)/(hypot(a-x,b-z) or 1.)
            ink=tint(tint(fill,p['ink'],shade),p['haze'],.13*_falloff(dep,5,38))
            walls.append((dep,face,ink))
        for _,(a,b,g,h),col in sorted(walls,key=lambda v:v[0],reverse=True):
            def level(v,w,t):return tuple(x+(y-x)*t for x,y in zip(v,w))
            prev=(a,b)
            for j in range(1,9):
                k=j/8.; v=level(a,h,k),level(b,g,k)
                _pol(d,c,[*prev,v[1],v[0]],tint(col,floor,_falloff((j-.7)/8.,.05,.99)))
                prev=v
        _pol(d,c,[(x,0,z) for x,z in outline],fill)

def rock_shape(o,base):
    # One compact volume, consistent from either side. No random per-frame parts.
    w,d,h=o['dimensions'];x,z=o['at'];angle=o.get('yaw',0.)*pi/180
    cc,ss=cos(angle),sin(angle);seed=o.get('seed',1)
    bottom=[];shoulder=[];top=[]
    for i,(a,b) in enumerate(((-.83,-.47),(-.45,-.94),(.32,-.88),(.93,-.41),
                             (1.,.26),(.43,.92),(-.36,.98),(-.95,.44))):
        noise=sin(seed*2.399963+i*13.73)
        xx,zz=a*w*.5,b*d*.5
        def v(px,py,pz):return x+cc*px-ss*pz,base+py,z+ss*px+cc*pz
        bottom.append(v(xx,0.,zz))
        shoulder.append(v(xx*.90,h*(.42+.14*noise),zz*.89))
        top.append(v(xx*.58+w*.055,h*(.83+.085*noise),zz*.59-d*.035))
    return bottom,shoulder,top

def paint_rock(d,c,p,world,o):
    x,z=o['at'];y=world.path_support((x,z))
    dep=c.depth((x,y,z))
    base=tint(colour(o.get('color',p['dry'])),p['haze'],.56*_falloff(dep,5,46))
    low,middle,high=rock_shape(o,y)
    # Same light direction in the world for silhouettes from different views.
    faces=[]
    for i in range(len(low)):
        j=(i+1)%len(low)
        nx,nz=low[j][2]-low[i][2],low[i][0]-low[j][0]
        lit=(.52*nx-.85*nz)/(hypot(nx,nz) or 1.)
        shade=tint(base,p['ink'],.34-lit*.13)
        faces.append(([low[i],low[j],middle[j],middle[i]],shade))
        faces.append(([middle[i],middle[j],high[j],high[i]],tint(shade,base,.26)))
    faces.append((high,tint(base,p['haze'],.11)))
    for pts,col in sorted(faces,key=lambda q:sum(c.depth(v) for v in q[0])/len(q[0]),reverse=True):
        _pol(d,c,pts,col)

def _landmark_points(world, kind, item):
    if kind=='ridge':return item['crest']
    if kind in ('lake','river'):
        wet=world.landform.water
        return [(x,wet.level,z) for face in wet.patches
                for x,z in [*face,tuple(sum(q)/len(face) for q in zip(*face))]]
    if kind=='bridge':
        bridge=world.landform.bridge
        return [bridge.point(t) for t in (.13,.32,.50,.68,.87)]
    if kind=='paths':
        pts=item['points']; rise=item.get('rise',.04)
        marks=[(a+(x-a)*u,b+(z-b)*u) for (a,b),(x,z) in zip(pts,pts[1:])
               for u in (0.,.25,.5,.75,1.)]
        return [(x,world.path_support((x,z)) if world.landform else rise,z) for x,z in marks]
    x,z=item['at']; y=world.path_support((x,z))
    h=(item.get('dimensions',[3.5,2.6,2.45])[2] if kind in HOUSES|{'outcrop'}
       else item.get('height',1.))
    return [(x,y+h*u,z) for u in (.21,.54,.83)]

def concerns(world,shot,cast,elapsed):
    from .zoom import view
    st=world.data.get('setting')
    if not st or shot['type'] not in ('establish','wide'):
        return []
    catalog=groups(world.data);landmark=st['landmark']
    points=_landmark_points(world,*catalog[landmark])
    visible=0; considered=0
    for u in (.16,.5,.84):
        t=u*shot['duration'];c=view(1080,1920,shot,t,world,cast,elapsed+t)
        if catalog[landmark][0] in HOUSES and any(d.inside(c.eye) for d in world.decks
                                                   if d.source['id']==landmark):
            continue
        considered+=1
        if any(q and 54<q[0]<1026 and 96<q[1]<1730 for q in map(c.point,points)):visible+=1
    out=[]
    if considered and 2*visible<=considered:
        out.append(('PLACE_LANDMARK_OFF_FRAME',f"{landmark} misses most sampled place frames; show it or review whether this is really a location shot. Projection only, not occlusion."))
    route=[catalog[k][1] for k in st.get('route',())]
    if route and considered and shot['type']=='establish':
        pts=[v for r in route for v in _landmark_points(world,'paths',r)]
        t=shot['duration']*.5;c=view(1080,1920,shot,t,world,cast,elapsed+t)
        visible=[q for q in map(c.point,pts) if q and 0<q[0]<1080 and 100<q[1]<1840]
        if not visible:
            out.append(('PLACE_ROUTE_OFF_FRAME','No sampled authored route points in the establishing frame; check path/entrance readability.'))
    return out

def inventory(worlds):
    return {key:{'context':st['context'],'landmark':st['landmark'],'cues':st.get('cues',[]),
                 'route':st.get('route',[]),'solid_shelf':bool(st.get('shelf')),
                 **({'landform':list(w['landform'])} if w.get('landform') else {})}
            for key,w in worlds.items() if (st:=w.get('setting'))}
