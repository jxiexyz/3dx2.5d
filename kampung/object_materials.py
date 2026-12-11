"""Opt-in object surface choices on the existing component/Hybrid mesh path."""
from functools import lru_cache
from hashlib import sha256
from . import environment_materials as env
from .style import ROOT, json_read, colour

SOURCE=ROOT/'configs'/'object-materials.json'
# Public order is the native shader's object family ABI. IDs 1–7 below 20
# remain the independent environment look's surface ABI.
FAMILIES=(*env.FAMILIES,'enamel','rubber','steel','glass','fabric')
PATTERNS={**env.FINISH,'enamel':.56,'rubber':.30,'steel':.55,'glass':.64,'fabric':.52}
OFFSET=21


@lru_cache(maxsize=1)
def catalog():
    return {**env.catalog(),**json_read(SOURCE)}


def material(reference, color_override=None):
    name=reference['swatch']
    try:raw=catalog()[name]
    except KeyError as exc:raise ValueError(f'unknown object material swatch {name!r}') from exc
    family=raw['family']
    return env.Swatch(name,family,color_override or reference.get('color',raw['color']),
                      reference.get('strength',raw.get('strength',PATTERNS[family])))


def stage(reference,night=False):
    if night and not reference.get('night_finish',False):return None
    swatch=material(reference)
    # Keep a stable finish through all world/part transforms; no screen UVs
    # or per-frame variation. The component shader only uses face orientation.
    index=FAMILIES.index(swatch.family)+OFFSET
    return (index,swatch.strength,0.)


def has_finish(world):
    return any('finish' in p for ob in world.get('objects',()) if ob['kind']=='authored' for p in ob['parts'])


def contact_digest(raw_worlds,raw_components):
    if any(has_finish(w) for w in raw_worlds) or any(
            isinstance(value,dict) for d in (raw_components.get('components',()) if isinstance(raw_components,dict) else ())
            for value in d['materials'].values()):
        return (b'kitkampung:object-finish-1\0'+sha256(SOURCE.read_bytes()).digest()
                +sha256(env.SOURCE.read_bytes()).digest())
    return b''


def report(obj,soil=None):
    """Paint and broad geometric context, not a prediction of lit pixels."""
    refs={}
    roles=(obj.get('_component') or {}).get('roles',{})
    for p in obj['parts']:
        if 'finish' not in p:continue
        sw=material(p['finish'],p['color'])
        key=roles.get(p['id'],p['id'])
        refs[key]=dict(swatch=sw.name,family=sw.family,paint=sw.color,
                       finish_strength=sw.strength,night_finish=p['finish'].get('night_finish',False))
    if not refs:return None
    advisory=[]
    if soil and soil.get('color'):
        target=colour(soil['color'])
        def luminance(x):return .2126*x[0]+.7152*x[1]+.0722*x[2]
        for role,row in refs.items():
            cur=colour(row['paint'])
            if abs(luminance(cur)-luminance(target))<=24 and max(abs(a-b) for a,b in zip(cur,target))<=45:
                advisory.append(f'{role}: stock paint is close to authored soil; check silhouette, physical lighting or placement in the actual shot')
    return dict(roles=refs,advisories=advisory)
