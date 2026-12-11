"""Explicit world-space Hybrid material art direction; never a scene grade."""
import hashlib
from dataclasses import dataclass
from functools import lru_cache

from .style import ROOT, colour, json_read

FAMILIES = ('earth','timber','plaster','clay','metal','plastic','foliage')
BUILDINGS = {'house','neighbor_house','timber_house','bilik_house'}
PROPERTY = {
    'wall':{'plaster','timber'},'roof':{'clay','metal','timber'},
    'leaf_color':{'foliage'},'stem_color':{'timber','foliage'},
    'leaf':{'foliage'},'stem':{'timber','foliage'},'color':{'earth','clay','plaster'},
}
SOURCE = ROOT/'configs'/'environment-materials.json'
FINISH = {'earth':.48,'timber':.51,'plaster':.33,'clay':.35,'metal':.38,'plastic':.27,'foliage':.19}


@lru_cache(maxsize=1)
def catalog():
    return json_read(SOURCE)


def world_spec(raw):
    return raw.get('environment',{}).get('material_design',{})


def contact_digest(worlds):
    if any(world_spec(w) for w in worlds):
        return b'kitkampung:surface-direction-1\0'+hashlib.sha256(SOURCE.read_bytes()).digest()
    return b''


@dataclass(frozen=True)
class Swatch:
    name: str
    family: str
    color: str
    strength: float

    def stamp(self,key):
        # Deterministic mesh-space phase, not a color lottery or grain.
        number=int.from_bytes(hashlib.sha256(key.encode()).digest()[:2],'little')
        return FAMILIES.index(self.family)+1, self.strength, round(number/65535.*6.2832,4)


class Plan:
    def __init__(self,world):
        self.spec=spec=world_spec(world.data)
        self.targets={}
        if not spec:return
        label=world.data['id']+'.material_design'
        if not world.data.get('environment',{}).get('look'):
            raise ValueError(f'{label}: use environment.look for a real lit surface pass')
        local=spec.get('swatches',{})
        if set(local)&set(catalog()):
            raise ValueError(f'{label}: custom swatch names must not shadow built-ins')
        inventory={**catalog(),**local}
        def swatch(name,allowed=None):
            if name not in inventory:
                raise ValueError(f'{label}: unknown material swatch {name!r}')
            raw=inventory[name]; f=raw['family']
            if allowed and f not in allowed:
                raise ValueError(f'{label}: {f} is not compatible with this material slot')
            return Swatch(name,f,raw['color'],raw.get('strength',FINISH[f]))

        self.earth=swatch(spec['earth'],{'earth'}) if 'earth' in spec else None
        self.cover=swatch(spec['cover'],{'foliage'}) if 'cover' in spec else None
        if self.earth and 'earth_material' not in world.data:
            raise ValueError(f'{label}: earth binding requires an authored earth_material for the shared soil shader')
        if self.cover and not (world.cover and world.cover.grass is not None):
            raise ValueError(f'{label}: cover binding requires native ground_cover.grass')
        groves={o['id'] for o in world.data.get('environment',{}).get('groves',())}
        paths={o['id']:o for o in world.data.get('paths',())}
        for row in spec.get('bindings',()):
            key=row['target']
            if key in self.targets:
                raise ValueError(f'{label}: repeated target {key!r}; keep one entry per object')
            obj=world.objects.get(key)
            kind=obj.get('kind') if obj else None
            if 'slots' in row:
                valid={'wall','roof'} if kind in BUILDINGS else (
                       {'leaf_color','stem_color'} if kind in ('tree','bamboo') and not obj.get('old_growth') else (
                       {'leaf','stem'} if key in groves else {'color'} if key in paths else set()))
                if set(row['slots'])-valid:
                    raise ValueError(f'{label}/{key}: missing surface or unsupported slot for this geometry')
                self.targets[key]={k:swatch(v,PROPERTY[k]) for k,v in row['slots'].items()}
            else:
                if kind!='authored':
                    raise ValueError(f'{label}/{key}: part/role bindings require an existing authored component')
                parts={q['id'] for q in obj['parts'] if q['kind']!='line'}
                roles=(obj.get('_component') or {}).get('roles',{})
                if 'roles' in row:
                    if set(row['roles'])-set(roles.values()):
                        raise ValueError(f'{label}/{key}: material role not present in resolved component')
                    self.targets[key]={k:swatch(row['roles'][v]) for k,v in roles.items()
                                       if v in row['roles'] and k in parts}
                    if set(row['roles'])-{roles[k] for k in self.targets[key]}:
                        raise ValueError(f'{label}/{key}: role only covers unsupported line art')
                else:
                    if set(row['parts'])-parts:
                        raise ValueError(f'{label}/{key}: unknown solid part id in material binding')
                    self.targets[key]={k:swatch(n) for k,n in row['parts'].items()}

    def active(self,p):
        return self if self.spec and (not p.get('night') or self.spec.get('apply_at_night',False)) else None

    def surface(self,obj,slot):
        return self.targets.get(obj,{}).get(slot)

    def color(self,obj,slot,default=None):
        v=self.surface(obj,slot)
        return v.color if v else default

    def soil(self,raw):
        return {**raw,'color':self.earth.color} if self.earth else raw

    def backdrop(self):
        return dict(shade=self.spec.get('cool_shadows',.55),haze=self.spec.get('air'))

    def describe(self):
        rows=[]
        def put(target,part,value):
            rows.append(dict(target=target,slot=part,swatch=value.name,family=value.family,
                             color=value.color,pattern=value.strength))
        if self.earth:put('terrain','earth',self.earth)
        if self.cover:put('ground_cover','grass',self.cover)
        for key,slots in self.targets.items():
            for slot,val in slots.items():put(key,slot,val)
        return rows


def for_palette(world,p):
    v=getattr(world,'material_plan',None)
    return v.active(p) if v else None


def presentation_data(world,p):
    """Three.js native background payload; never change rig, source or support."""
    effect=for_palette(world,p)
    raw=world.data
    if not effect:return raw
    out=dict(raw)
    if 'earth_material' in out:out['earth_material']=effect.soil(out['earth_material'])
    out['objects']=[{**row,**{k:v.color for k,v in effect.targets.get(row['id'],{}).items()
                            if k in ('wall','roof','leaf_color','stem_color')}} for row in raw.get('objects',())]
    # Native flat paths only. Graded/paved paths use the same swatch in their
    # metric exporter, with no changes to the path footprint.
    out['paths']=[{**row,**({'color':value.color} if (value:=effect.surface(row['id'],'color')) else {})}
                  for row in raw.get('paths',())]
    return out
