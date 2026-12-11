"""Export KitKampung's shared metric geometry, not projected legacy plates."""
import math
from copy import copy
from dataclasses import replace
from . import bilik, bilik_art, composition, door_art, dressing_art, earth, furniture, landform_art, place, timber, timber_art
from .style import colour, tint
from . import three_ground, environment_materials, object_materials

ENCLOSURES = set(timber.ENCLOSURES)
STATIC = {'practical', *ENCLOSURES, 'bench', 'chair', 'bed', 'outcrop'}


def face(pts, col, weave=None, receiver=0, finish=None):
    row = [[tuple(round(float(v), 6) for v in p) for p in pts], tuple(int(x) for x in col)]
    if weave is not None or receiver or finish:
        row.append(weave)
    if receiver or finish:row.append(receiver)
    if finish:row.append(finish)
    return row


def enclosure(deck, objects, p, index=0):
    rows=[]
    def add(pts,col,weave=None,receiver=0): rows.append(face(pts,col,weave,receiver))
    def panel(pts, fill, detail):
        if detail is None:
            add(pts,fill)
            return
        if detail[0]=='wood_floor':
            _,za,zb,trim,bright=detail
            add([(a,b-.002,c) for a,b,c in pts],fill)
            timber_art.floor_faces(deck,za,zb,fill,trim,bright,
                lambda pts,col:add([(a,b+.001,c) for a,b,c in pts],col))
            return
        side, rect, _=detail
        receptor=1+4*index+bilik.SIDES.index(side)
        a,b,l,h=rect
        def wall(box, padding):
            u,v,L,H=box
            return [deck.point(*( (x,deck.floor+y,-deck.hd-padding) if side=='front'
                                  else (x,deck.floor+y,deck.hd+padding) if side=='back'
                                  else (deck.hw+padding,deck.floor+y,x) if side=='right'
                                  else (-deck.hw-padding,deck.floor+y,x)))
                    for x,y in ((u,L),(v,L),(v,H),(u,H))]
        for sign in (-1,1):
            outside=sign==1
            col=fill if outside else tint(fill,p['trim'],.19)
            if 'timber' in deck.source:
                add(wall(rect,sign*.002),col,receiver=receptor)
                timber_art.board_faces(deck,side,rect,col,
                    lambda box,k:add(wall(box,sign*.004),k,receiver=receptor))
            else:
                pitch=deck.source['bilik'].get('pitch',.066)
                uv=[(x/(2*pitch),y/(2*pitch)) for x,y in ((a,l),(b,l),(b,h),(a,h))]
                pitch_flip=bilik.SIDES.index(side)%2 ^ int(not outside)
                if pitch_flip:uv=[(x+.5,y) for x,y in uv]
                add(wall(rect,sign*.002),col,uv,receiver=receptor)
    bilik_art.paint(None,None,None,p,deck,objects,emit_surface=panel)
    return rows


def authored(world,obj,p,elapsed):
    rows,lines=[],[]
    plan=environment_materials.for_palette(world,p)
    for pts,part,side in composition.sample_planes(world,obj,None,elapsed):
        k=part['kind']
        swatch=plan.surface(obj['id'],part['id']) if plan else None
        color=colour(swatch.color if swatch else part['color'])
        if k=='line':
            lines.append([pts,color,part.get('stroke',.023)])
        else:
            shade=(0.,.17,0.,.25,.10,.26)[side] if k=='box' else 0.
            finish=swatch.stamp(obj['id']+'/'+swatch.name) if swatch else (
                object_materials.stage(part['finish'],p.get('night',False))
                if 'finish' in part else None)
            rows.append(face(pts,tint(color,p['ink'],shade),finish=finish))
    return rows,lines


def dynamic_prop(o):
    return any(x.get('turn') or x.get('offset_keys') for x in o['parts'])


def geometry(world,p,tracked=()):
    surface,terrain,lines,lamps,tufts=[],[],[],[],[]
    earth_faces,verges,grass_blades=[],[],[]
    def draw(pts,col):surface.append(face(pts,col))
    w=world.data
    plan=environment_materials.for_palette(world,p)
    soil=w.get('earth_material')
    if plan and plan.earth:soil=plan.soil(soil)
    lake=None
    native_earth=bool(soil is not None and world.landform and world.landform.terrain)
    if world.landform:
        mesh=world.landform.terrain
        if mesh:
            base=earth.tone(soil,p) if native_earth else colour(mesh.colour or p['soil'])
            for tri,dx,dz in mesh.faces:
                mid=sum(q[1] for q in tri)/3.
                grade=max(0.,min(.28,.06+dx*.19+dz*.13))
                col=tint(tint(base,p['seed'],min(.33,max(0.,mid*.042))),p['ink'],grade)
                finish=plan.earth.stamp('soil') if plan and plan.earth else None
                (earth_faces if native_earth else terrain).append(face(tri,col,finish=finish))
        for route in w.get('paths',()):
            if route['id'] in world.paving:continue
            col=colour(plan.color(route['id'],'color',route.get('color',p['bund'])) if plan else route.get('color',p['bund']))
            terrain.extend(face(panel,col) for panel in landform_art.path_panels(world.landform,route))
        if water:=world.landform.water:
            landform_art.banks(None,None,p,world.landform,lambda pts,c: terrain.append(face(pts,c)))
            if b:=world.landform.bridge:
                landform_art.bridge_items(None,p,b,water,emit=draw)
            body=colour(water.color or tint(p['paddy'],p['sky_mid'],.27))
            if water.color and p.get('night'):body=tint(body,p['paddy'],.56)
            lake=dict(level=water.level,patches=water.patches,tone=body,reflection=water.reflection,
                      sky=p['sky_horizon'],ripple=water.ripple,seed=water.seed,
                      flow=water.flow if water.mode=='river' else 0.,axis=(water.sn,water.cs),
                      mid=(water.cs,-water.sn),mode=water.mode)
    if world.yard:
        timber_art.yard_faces({**p, "soil":earth.tone(soil,p)} if soil else p,world.yard,soil,
                              lambda pts,c: terrain.append(face(pts,c)))
    for idx,deck in enumerate(world.decks):
        if deck.source['kind'] in ENCLOSURES:
            if plan and deck.source['id'] in plan.targets:
                stage=replace(deck,source={**deck.source,**{slot:v.color for slot,v in plan.targets[deck.source['id']].items()}})
            else:stage=deck
            surface.extend(enclosure(stage,world.objects.values(),p,idx))
    skirt=-8. if w.get('environment') else -.18
    for ridge in w.get('setting',{}).get('ridges',()):
        col=tint(colour(ridge.get('color',p['hill_far'])),p['haze'],.34)
        for a,b in zip(ridge['crest'],ridge['crest'][1:]):
            draw(((a[0],skirt,a[2]),(b[0],skirt,b[2]),b,a),col)
    for o in world.objects.values():
        k=o['kind']
        if k=='practical':
            if '_mount' in o:
                timber_art.lamp(None,None,None,p,o,emit_surface=draw)
                host,m=o['_host'],o['_mount']
                a=timber.lamp_point(host,m,0,0,0.)
                b=o['_world_origin']
                r=math.dist(a,b) or 1
                normal=tuple((v-u)/r for u,v in zip(a,b))
                pos=(b[0],b[1]+.025,b[2])
            else:
                a=None;normal=None
                x,z=o['at']
                pos=(x,world.path_support((x,z))+o['height'],z)
            lamps.append(dict(pos=pos,wall=a,normal=normal,radius=o.get('radius',1.5),
                              intensity=o.get('intensity',.75),mount=bool(o.get('_mount'))))
        elif k=='outcrop':
            x,z=o['at']; base=colour(o.get('color',p['dry']))
            lo,mid,hi=place.rock_shape(o,world.path_support((x,z)))
            lo=[(a,min(y,world.path_support((a,c)))-.009,c) for a,y,c in lo]
            for i in range(len(lo)):
                j=(i+1)%len(lo)
                dx,dz=lo[j][2]-lo[i][2],lo[i][0]-lo[j][0]
                light=(.52*dx-.85*dz)/(math.hypot(dx,dz) or 1.)
                col=tint(base,p['ink'],.34-light*.13)
                draw((lo[i],lo[j],mid[j],mid[i]),col)
                draw((mid[i],mid[j],hi[j],hi[i]),tint(col,base,.26))
            draw(hi,tint(base,p['haze'],.11))
        elif k in {'bench','chair','bed'}:
            furniture.draw(None,None,p,world,o,emit_surface=draw)
        elif k=='authored' and o['id'] not in tracked and not dynamic_prop(o):
            a,b=authored(world,o,p,0.);surface.extend(a);lines.extend(b)
    for home in world.neighbors.values():
        if plan and home.id in plan.targets:
            paint=copy(home)
            paint.src={**home.src,**{slot:v.color for slot,v in plan.targets[home.id].items()}}
        else:paint=home
        for pts,col in paint.mesh(p):draw(pts,col)
        if light:=home.lamp():lamps.append(light)
    for prop in world.dressing:
        for _,shape,pts,col,stroke in dressing_art.geometry(None,p,prop).faces:
            if shape=='line':lines.append([pts,col,stroke])
            else:draw(pts,col)
    for route in world.paving.values():
        swatch=plan.surface(route.spec['id'],'color') if plan else None
        if route.worn:
            paints=route.worn_mesh(world,p,soil=soil,swatch=swatch.color if swatch else None)
            dest=(earth_faces if native_earth else terrain)
            for row in paints:
                if swatch:row.extend((None,0,swatch.stamp(route.spec['id'])))
                dest.append(row)
        else:
            for pts,c in route.mesh(p,paint=swatch.color if swatch else None):draw(pts,c)
    if world.cover and world.cover.grass is not None:
        verges,grass_blades=three_ground.lawn(world,p,paint=plan.cover.color if plan and plan.cover else None)
    elif world.cover:
        grass=tint(p['leaf'],p['seed'],.24 if p.get('night') else .36)
        base=earth.tone(soil,p) if soil else p['soil']
        for patch in world.cover.patches:
            for k,ring in enumerate(patch.rings):
                col=tint(base,grass,world.cover.pigment*patch.value*(.14,.36,.63,.88)[k])
                def raised(a):return (a[0],a[1]+.0015*k,a[2])
                for i,a in enumerate(ring):
                    terrain.append(face([raised(patch.center),raised(a),raised(ring[(i+1)%len(ring)])],col))
            col=tint(base,grass,.64)
            for (x,y,z),h,q in patch.tufts:
                tufts.append(((x,y,z),h,q,col))
    signs=[dict(id=s.id,panel=s.points(world,0.),map=s.image(p),receiver=s.receiver) for s in world.signs]
    e=world.environment
    if e:
        for pts,colors in e.banks(p,soil=soil):
            terrain.append([pts,colors])
    env=dict(paddies=e.rice(p),contacts=e.contacts,growth=e.growth,look=e.spec.get("look")) if e else None
    if plan:
        env['materialDesign']=plan.backdrop()
        if plan.earth:env['materialDesign']['earthFinish']=plan.earth.stamp('soil')
        env['growth']=[{**g,**{k:v.color for k,v in plan.targets.get(g['group'],{}).items() if k in ('leaf','stem')}}
                       for g in e.growth]
    soil_tone=earth.tone(soil,p) if soil is not None else p['soil']
    return dict(environment=env,objectFinish=object_materials.has_finish(w),terrainTone=soil_tone,signs=signs,surface=surface,terrain=terrain,lines=lines,lamps=lamps,tufts=tufts,architecture=bool(world.decks),
                upland=bool(world.landform and world.landform.terrain),water=lake,metricPath=bool(world.landform),
                nativeEarth=native_earth,earthFaces=earth_faces,verges=verges,grassBlades=grass_blades,
                windows=world.window_lights, debris=world.debris.visual() if world.debris else (),
                oldTrees=[face for tree in world.old_trees.values() for face in tree.mesh(p)],
                plantBase={id:world.path_support(o['at']) for id,o in world.objects.items()
                           if world.landform and o['kind'] in ('tree','bamboo')})


def movement(world,p,elapsed,leaves,moved,gear=()):
    rows,lines=[],[]
    for id,leaf in world.doors.items():
        angle,press=leaves[id]
        door_art.paint(None,None,p,leaf,angle,press,
                       emit_surface=lambda pts,col:rows.append(face(pts,col)))
    for id,o in world.objects.items():
        if o['kind']=='authored' and (id in moved or dynamic_prop(o)):
            a,b=authored(world,moved.get(id,o),p,elapsed)
            rows.extend(a);lines.extend(b)
    for item in gear:
        a,b=authored(world,item,p,elapsed)
        rows.extend(a);lines.extend(b)
    signs=[dict(id=s.id,panel=s.points(world,elapsed,moved)) for s in world.signs
           if s.part and (s.moving or s.host['id'] in moved)]
    return dict(surface=rows,lines=lines,signs=signs)


def weather(world,c,time):
    climate=world.weather
    if not climate:return None
    condition=climate.conditions(time)
    rain=[]
    for head,tail,edge in climate.rain_segments(world,time,condition):
        if world.landform and head[1]<=world.landform.base(head[::2])+.035:continue
        dep=c.depth(head)
        if not 1.1<dep<38.:continue
        a,b=c.point(head),c.point(tail)
        if a is None or b is None or math.dist(a,b)<2.7:continue
        if max(a[0],b[0])<-6 or min(a[0],b[0])>c.width+6 or max(a[1],b[1])<-6 or min(a[1],b[1])>c.height+6:continue
        alpha=.36*edge*min(1.,(dep-1.1)/2.)*max(.13,1.-dep/42.)
        if alpha>.009:rain.append((head,tail,alpha))
    bolt=[]
    if condition.strike:
        age,strike=condition.strike
        if strike.get('bolt') and .041<=age<=.145 and condition.flash>.08:
            bolt=strike['chain']
    return dict(cloud=condition.cloud,flash=condition.flash,wind=condition.wind,
                direction=climate.dir,phase=climate.phase,rain=rain,bolt=bolt,
                debris=world.debris.frame(time) if world.debris else ())


def receivers(world,torch):
    """Aim is already blocked by the shared door/wall ray check in pov.lights."""
    by_id={d.source['id']:(i,d) for i,d in enumerate(world.decks)}
    rows=[]
    for b in torch:
        if b['building'] not in by_id:continue
        i,d=by_id[b['building']]
        rows.append(dict(id=1+4*i+bilik.SIDES.index(b['side']),target=bilik.p(d,b['side'],*b['at']),
                         strength=b['strength'],radius=b['radius']))
    return rows
