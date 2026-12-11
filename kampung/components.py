"""Episode-local, declarative reuse of the existing measured scenery primitives."""
from copy import deepcopy
from math import isfinite
import json

from . import composition, object_materials

FILE='components.json'
MAX_BYTES=1024*1024


def catalog(ep):
    from .model import private_file,validate,ids
    f=ep/FILE
    if not (f.exists() or f.is_symlink()):return {}
    path=private_file(ep,FILE)
    if path.stat().st_size>MAX_BYTES:raise ValueError('components.json: maximum source size is 1 MiB')
    def reject(p):
        raise ValueError(f'components.json: disallowed {p}')
    raw=json.loads(path.read_text(encoding='utf-8'),parse_constant=reject)
    validate('components',raw)
    specs=ids(raw['components'],'components.json')
    for label,d in specs.items():
        if not d['description'].strip():raise ValueError(f'{label}.component: describe what the object is used for')
        parts=ids(d['parts'],label+'.parts')
        sockets=ids(d.get('sockets',[]),label+'.sockets')
        palette=d['materials']
        used=set()
        for p in parts.values():
            role=p['material']
            if role not in palette:raise ValueError(f'{label}/{p["id"]}: unknown material role {role}')
            used.add(role)
        if set(palette)-used:
            raise ValueError(f'{label}.component: unused material roles {", ".join(sorted(set(palette)-used))}')
        from .model import validate
        compiled=build(d,dict(id=label,at=[0,0]))
        # Validate even unused designs through the same measured world art.
        validate('worlds',[dict(id='component_probe',objects=[compiled])])
        composition.check_objects([compiled])
        for s in sockets.values():
            if s['part'] not in parts:
                raise ValueError(f'{label}/{s["id"]}: socket refers to an unknown part')
            p=next(x for x in compiled['parts'] if x['id']==s['part'])
            xyz=composition.source_points(p)
            if any(not min(v)-.045<=k<=max(v)+.045 for k,v in zip(s['at'],zip(*xyz))):
                raise ValueError(f'{label}/{s["id"]}: socket must touch its owning part bounds (within 4.5 cm)')
    return specs


def build(definition,row):
    label=row['id']; paint={**definition['materials']}
    overrides=row.get('materials',{})
    if extras:=set(overrides)-set(paint):
        raise ValueError(f'{label}.instance: unknown material overrides {", ".join(sorted(extras))}')
    changes=row.get('motion',{})
    if shift:=row.get('shift'):
        if changes:
            raise ValueError(f'{label}.instance: use rigid shift or per-part motion, not both')
        if any(abs(x)>1.e-9 for x in shift[0]['at']):
            raise ValueError(f'{label}.instance: rigid shift starts at the placed origin')
        changes={p['id']:dict(offset_keys=shift) for p in definition['parts']}
    known={p['id'] for p in definition['parts']}
    if extra:=set(changes)-known:
        raise ValueError(f'{label}.instance: motion refers to unknown parts {", ".join(sorted(extra))}')
    parts=[]
    for p in definition['parts']:
        q=deepcopy(p)
        role=q.pop('material');selected=paint[role]
        if isinstance(selected,dict):
            try:spec=object_materials.material(selected,overrides.get(role))
            except ValueError as err:raise ValueError(f'{label}/{role}: {err}') from err
            q['color']=spec.color
            q['finish']={k:v for k,v in selected.items() if k!='color'}
        else:q['color']=overrides.get(role,selected)
        if move:=changes.get(p['id']):
            q.update(deepcopy(move))
            if 'turn' in move and move.get('pivot') is None:
                raise ValueError(f'{label}/{p["id"]}.instance: a rotation needs its measured pivot')
            if ('pivot' in move or 'axis' in move) and 'turn' not in move:
                raise ValueError(f'{label}/{p["id"]}.instance: pivot/axis apply only to turn')
            for k,param in (('turn','deg'),('offset_keys','at')):
                if k not in move:continue
                keys=move[k];times=[x['t'] for x in keys]
                if any(not isfinite(t) for t in times) or times[0]!=0 or any(y-x<.08 for x,y in zip(times,times[1:])):
                    raise ValueError(f'{label}/{p["id"]}.instance: start at episode second 0 and space motion keys by .08 s')
                if any(x.get('ease')=='hold' for x in keys[1:]):
                    raise ValueError(f'{label}/{p["id"]}.instance: use repeated values to hold, not a hard jump')
        parts.append(q)
    dst=dict(id=label,kind='authored',at=row['at'],parts=parts,
             **{k:row[k] for k in ('yaw','scale','lift','anchor','room_anchor') if k in row})
    return dst


def resolve(ep,worlds,treatment=None,fps=None):
    from .model import validate,ids
    definitions=catalog(ep)
    if not any(w.get('instances') for w in worlds):return worlds
    n=sum(round(s['duration']*fps) for s in treatment['shots'])/fps if treatment is not None else None
    expanded=[]
    for w in worlds:
        placements=w.get('instances',[])
        if not placements:
            expanded.append(w)
            continue
        covered=set()
        for group in ('paths','ground','fields','objects','handheld'):
            covered.update(o['id'] for o in w.get(group,[]))
        land=w.get('landform',{})
        covered.update(land[k]['id'] for k in ('bridge','water') if k in land and 'id'in land[k])
        out={k:v for k,v in w.items() if k!='instances'}
        out['objects']=list(w.get('objects',()))
        metadata={}
        if len(placements)>24:raise ValueError(f'{w["id"]}: maximum 24 component placements per world')
        for q in placements:
            ident=q['id']; label=f'{w["id"]}/{ident}'
            if ident in covered:raise ValueError(f'{label}.instance: use a unique world ID')
            covered.add(ident)
            spec=definitions.get(q['component'])
            if not spec:raise ValueError(f'{label}.instance: unknown component {q["component"]!r} in {FILE}')
            obj=build(spec,q)
            out['objects'].append(obj)
            metadata[ident]=dict(component=q['component'],description=spec['description'],
                                 sockets=ids(deepcopy(spec.get('sockets',[])),label+'.sockets'))
            if w.get('environment',{}).get('material_design') or any(isinstance(m,dict) for m in spec['materials'].values()):
                metadata[ident]['roles']={part['id']:part['material'] for part in spec['parts']}
            if n is not None and any(k[-1]['t']>n+1e-7 for p in obj['parts']
                    for k in (p.get('turn'),p.get('offset_keys')) if k):
                raise ValueError(f'{label}.instance: part motion extends past the episode')
            motion_marks={0., *(k['t'] for p in obj['parts'] for tr in ('turn','offset_keys') for k in p.get(tr,()))}
            limit=w.get('extent',75.)
            # A room resolves the local marks to its real floor and checks
            # every moving part against the walls in set_direction.fixed_props.
            # The same component must not be accepted on a globally invalid
            # shell; the ordinary world extent checks still own that shell.
            if 'room_anchor' in obj: continue
            # Ground height does not change a placement's X/Z extents.
            local_obj={**obj,'_world_origin':(q['at'][0],q.get('lift',0.),q['at'][1])}
            for mark in sorted(motion_marks):
                if any(max(abs(px),abs(pz))>limit for p in obj['parts']
                    for px,_,pz in (composition.transform(None,local_obj,v,p,mark) for v in composition.source_points(p))):
                    raise ValueError(f'{label}.instance: measured outline leaves the world extent')
        validate('worlds',[out])
        composition.check_objects(out['objects'])
        for o in out['objects']:
            if o['id'] in metadata:
                o['_component']=metadata[o['id']]
        expanded.append(out)
    return expanded


def socket(world,reference,t,moved=None):
    obj=world.objects.get(reference['object'])
    label=f'{world.data["id"]}/{reference["object"]}.{reference["socket"]}'
    point=(obj or {}).get('_component',{}).get('sockets',{}).get(reference['socket'])
    if not point:
        raise ValueError(f'{label}: unknown component socket in this world')
    if moved and obj['id'] in moved:
        raise ValueError(f'{label}: use the carry/handoff grip lane for a moving-owner object, not a second wrist constraint')
    part=next(x for x in obj['parts'] if x['id']==point['part'])
    return composition.transform(world,obj,point['at'],part,t)


def inventory(ep):
    from .model import private_file,validate
    from .style import json_read
    from .world import World
    src=json_read(private_file(ep,'worlds.json'))
    validate('worlds',src)
    defs=catalog(ep)
    items=[]
    for raw in resolve(ep,src):
        if not any('_component' in o for o in raw.get('objects',())):continue
        world=World(raw)
        for obj in world.objects.values():
            if not (info:=obj.get('_component')):continue
            xyz=[composition.transform(world,obj,x,p,0.) for p in obj['parts'] for x in composition.source_points(p)]
            span=[[round(min(l),3),round(max(l),3)] for l in zip(*xyz)]
            preview=object_materials.report(obj,raw.get('earth_material'))
            items.append(dict(world=raw['id'],id=obj['id'],component=info['component'],
                bounds_m=dict(zip('xyz',span)),sockets_m={key:socket(world,dict(object=obj['id'],socket=key),0.)
                                         for key in sorted(info['sockets'])},**({'material_review':preview} if preview else {})))
    one_off=[dict(world=data['id'],id=o['id'],material_review=review)
             for data in src for o in data.get('objects',()) if o['kind']=='authored'
             and (review:=object_materials.report(o,data.get('earth_material')))]
    return dict(**({'authored_finishes':one_off} if one_off else {}),components=[dict(id=k,description=v['description'],parts=len(v['parts'])) for k,v in defs.items()],
                placements=items,limits='Metric extents and socket positions at episode t=0. Review moving geometry, floor support and occlusion in playback.')
