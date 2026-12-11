"""Episode-local ghost casting and metric apparition movement."""
from copy import deepcopy
import math

from .motion import action_at, clamp, ease, sample
from .style import ROOT, json_read

RIG = 'apparition'
EXPRESSIONS = {'still': (0.,0.,0.), 'sorrow': (-.67,.26,-.43),
               'menace': (.82,.35,.75), 'hushed': (.23,-.47,-.2)}


def is_ghost(design):
    return design.get('rig') == RIG


def build_cast(document,registry=None):
    from .model import ids, validate
    validate('ghost', document)
    from .ghost_registry import Registry
    registry=registry or Registry.load()
    cast, notes = [], []
    for ident, spec in ids(document['ghosts'], 'ghost blueprint').items():
        key=spec['preset']
        if key not in registry.art:raise ValueError(f'{key}: unregistered ghost; run ghost-library and research or author its profile first')
        art=deepcopy(registry.art[key])
        g=art['ghost']
        name, role = spec['name'].strip(), spec['role'].strip()
        if not name or len(role) < 8:
            raise ValueError(f'{ident}: give the apparition a name and a specific story purpose')
        art.update(id=ident, name=name, rig=RIG)
        art.update({k:spec[k] for k in ('height','build') if k in spec})
        if g['form']!='detached_head' and not 1.05<=art['height']<=2.10:
            raise ValueError(f'{ident}: full-length ghost blueprint must be 1.05–2.10 m')
        art.update({k:v for k,v in spec.get('colors',{}).items() if k!='accent'})
        g.update(spec.get('face',{}))
        if 'accent' in spec.get('colors',{}):
            g['accent'] = spec['colors']['accent']
        if 'motion' in spec:
            g['motion'] = spec['motion']
        if g['motion']=='still':
            g.pop('lift_m',None)
            if 'lift_m' in spec:
                raise ValueError(f'{ident}: a stationary apparition cannot have lift_m')
        elif 'lift_m' in spec:
            g['lift_m'] = spec['lift_m']
        cast.append(art)
        notes.append(dict(id=ident, role=role, preset=spec['preset'],form=g['form'],
                          movement=g['motion'], height_m=art['height']))
        if g.get('species'):
            notes[-1].update(species=g['species'],definition_hash=g['definition_hash'],
                            research=registry.coverage[key],status=registry.rows[key]['status'])
    validate('cast',cast)
    return cast,notes


def leaps(track):
    """One well-bounded flight per moving segment, no slipping between repeats."""
    return [(a,b) for a,b in zip(track,track[1:]) if math.dist(a['at'],b['at'])>.0002]


def elevation(actor, design, t, elapsed):
    """Metres above support, and normalized body compression at the two contacts."""
    g=design['ghost']
    if g['motion']=='drift':
        strength=g.get('modules',{}).get('bob_m',.026)
        return g['lift_m']+strength*math.sin(2.35*elapsed+.38),0.
    if g['motion']!='hop':
        return 0.,0.
    press=0.
    for a,b in leaps(actor['path']):
        start,end=a['t'],b['t']
        if start<t<end:
            u=clamp((t-start)/(end-start))
            compression=.024*(1.-math.sin(math.pi*u))**3
            return g['lift_m']*4*u*(1-u),compression
        if start-.25<t<=start:
            press=max(press,.024*ease((t-start+.25)/.25,'smooth'))
        if end<=t<end+.30:
            press=max(press,.024*(1-ease((t-end)/.30,'smooth')))
    return 0.,press


def expression(actor,t):
    events=actor['acting']
    n=max((i for i,e in enumerate(events) if e['t']<=t),default=0)
    target=EXPRESSIONS[events[n].get('expression','still')]
    if n==0:return target
    a=EXPRESSIONS[events[n-1].get('expression','still')]
    u=ease((t-events[n]['t'])/.32,'smooth')
    return tuple(x+(y-x)*u for x,y in zip(a,target))


def anchors(world,design,actor,t,elapsed):
    x,z=sample(actor['path'],t,'at')
    y=world.path_support((x,z))
    rise,press=elevation(actor,design,t,elapsed)
    h=design['height']*(1.-press)
    detached=design['ghost']['form']=='detached_head'
    return dict(ground=(x,y,z),base=(x,y+rise,z),crown=(x,y+rise+h,z),
                head=(x,y+rise+(.74 if detached else .88)*h,z),
                chest=(x,y+rise+(.51 if detached else .65)*h,z),rise=rise)


def verify(shot,actor,design,world,fps):
    ident=f"{shot['id']}/{actor['id']}"
    events=actor['acting']; path=actor['path']
    if not is_ghost(design):
        if any(x['act']=='haunt' or 'expression' in x for x in events):
            raise ValueError(f'{ident}: haunt and apparition expression require rig: apparition')
        return
    if 'heading' not in actor:
        raise ValueError(f'{ident}: write one explicit world heading for the apparition across angles')
    if actor.get('step_m') is not None:
        raise ValueError(f'{ident}: apparition motion has no human step_m')
    if any(e['act'] not in ('idle','look','haunt') or
           set(e)-{'t','act','face','expression'} or e['face']!=events[0]['face'] for e in events):
        raise ValueError(f'{ident}: use idle/look/haunt and expression; no separate head flip, furniture or human gait')
    if any(abs(a['t']-b['t'])<.32-1e-7 for a,b in zip(events,events[1:])):
        raise ValueError(f'{ident}: hold apparition expression keys at least .32 s')
    for a,b in zip(path,path[1:]):
        d=math.dist(a['at'],b['at'])
        if d<=.0002:continue
        dt=b['t']-a['t']; move=design['ghost']['motion']
        if move=='still':
            raise ValueError(f'{ident}: a stationary apparition cannot change XZ position')
        if b.get('ease','linear')!='smooth':
            raise ValueError(f'{ident}: apparition travel needs smooth path keys and deliberate stops (no jumps/cuts)')
        probes=[a['t']+.002,(a['t']+b['t'])*.5,b['t']-.002]
        probes += [e['t'] for e in events if a['t']<=e['t']<b['t']]
        if any(action_at(actor,t).get('act')!='haunt' for t in probes):
            raise ValueError(f'{ident}: author haunt during each moving portion, idle/look when settled')
        if move=='hop':
            if not (.30<=dt<=.76 and .065<=d<=.56 and d/dt<=1.15):
                raise ValueError(f'{ident}: each hop needs .30–.76 s and .065–.56 m; keep speed below 1.15 m/s')
            marks=[sample((a,b),a['t']+dt*i/8.,'at') for i in range(9)]
            heights=[world.path_support(m) for m in marks]
            if max(heights)-min(heights)>.036:
                raise ValueError(f'{ident}: tied feet need a level landing; do not take these hops across steps')
        elif dt<.24 or d/dt>.72:
            raise ValueError(f'{ident}: drift keys need at least .24 s and no more than .72 m/s; use a steady move')
    if design['ghost']['motion']=='hop':
        flight=leaps(path); end=round(shot['duration']*fps)/fps
        if flight and (flight[0][0]['t']<.24 or end-flight[-1][1]['t']<.26):
            raise ValueError(f'{ident}: give the first takeoff and final landing .24/.26 s of planted screen time')
        if any(b[0]['t']-a[1]['t']<.34-1.e-7 for a,b in zip(flight,flight[1:])):
            raise ValueError(f'{ident}: hold the landing mark at least .34 s between hops')


def create(ep,blueprint,palette=None,apply=False):
    from .model import ids, private_file, validate, write
    from .ghost_sheet import build_sheet
    from .ghost_registry import Registry
    cast,notes=build_cast(json_read(private_file(ep,blueprint)),Registry.load(ep))
    project=json_read(private_file(ep,'project.json'));validate('project',project)
    pal=palette or project['palette']
    if pal not in json_read(ROOT/'configs'/'palettes.json'):
        raise ValueError(f'unknown palette: {pal}')
    existing=private_file(ep,'cast.json');original=json_read(existing)
    validate('cast',original)
    if apply:
        duplicates=sorted(set(ids(original,'cast'))&{x['id'] for x in cast})
        if duplicates:raise ValueError('ghost never replaces existing cast IDs: '+', '.join(duplicates))
        validate('cast',original+cast)
    out=ep/'build'/'ghost'
    sheets=[str(build_sheet(ep,a,pal,out/'design').relative_to(ep)) for a in cast]
    write(out/'cast-fragment.json',cast)
    if apply:write(existing,original+cast)
    write(out/'receipt.json',dict(ghosts=notes,apply=apply,turnarounds=sheets,palette=pal))
    return out/'receipt.json'
