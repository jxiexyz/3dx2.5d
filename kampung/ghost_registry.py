"""Offline, exact ghost discovery and reviewable documentary projection.

Sources are authored records. The compiler cannot attest cultural accuracy or
authenticate a URL; a research agent must actually read and compare the works.
No provider, crawl, import of executable art, or name-to-folklore guessing.
"""
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit
from .style import ROOT,json_read

FAMILIES={
    'bound_shroud':{'shape':'tied textile silhouette','motions':['still','hop']},
    'loose_veil':{'shape':'connected cloth and hair silhouette','motions':['still','drift']},
    'detached_head':{'shape':'compact head with optional trailing forms, without torso or limbs','motions':['drift']},
}
STATES=('hidden','faint','partial','soft','distant','full','close','threat','fade')
PRIMARY={'primary_archive','primary_fieldwork','community_account'}


def norm(value):
    s=unicodedata.normalize('NFKC',value).casefold().replace('_',' ')
    return ' '.join(re.findall(r'[^\W_]+',s))


def distinct(rows,tag):
    keys={r['id']:r for r in rows}
    if len(keys)!=len(rows):raise ValueError(f'{tag}: IDs must be unique')
    return keys


def provenance(row):
    id=row['id']; tag=f'{id} research'
    source=distinct(row['sources'],tag)
    claims=distinct(row['claims'],tag)
    urls=set();works=set()
    for s in source.values():
        u=urlsplit(s['url'])
        host=(u.hostname or '').removeprefix('www.')
        if u.scheme!='https' or not host or u.username or u.password or u.port is not None:
            raise ValueError(f'{tag}: use a public HTTPS source without credential or port')
        key=(host,u.path.rstrip('/'))
        work=norm(s['work'])
        if key in urls or work in works:
            raise ValueError(f'{tag}: repeated work or same publication path does not corroborate itself')
        urls.add(key);works.add(work)
    status=row['status']
    if status=='existing_kit':
        if source or claims:raise ValueError(f'{tag}: existing snapshots do not imply new research')
    elif status=='fictional':
        if not claims or any(c['status']!='design_inference' for c in claims.values()):
            raise ValueError(f'{tag}: record creative decisions as design_inference only for a fictional design')
    elif not any(s['kind'] in PRIMARY for s in source.values()):
        raise ValueError(f'{tag}: include at least one directly consulted archive, fieldwork or community account')
    for c in claims.values():
        ids=set(c['sources'])
        if ids-source.keys():
            raise ValueError(f'{tag}/{c["id"]}: unknown supporting source')
        if c['status']!='design_inference':
            if not ids:
                raise ValueError(f'{tag}/{c["id"]}: attested or regional claims need evidence')
            if status=='documented' and c['status']=='attested' and c['facet'] in ('identity','silhouette','motion') and (
                len(ids)<2 or not any(source[i]['kind'] in PRIMARY for i in ids)
            ):
                raise ValueError(f'{tag}/{c["id"]}: core claims in a documented profile need two works, including a primary source')
    if status in ('documented','provisional'):
        expected={'identity','silhouette','motion'}
        solid={c['facet'] for c in claims.values() if c['status']=='attested'}
        described={c['facet'] for c in claims.values()}
        if not expected<=(solid if status=='documented' else described):
            raise ValueError(f'{tag}: record identity, shape and motion; mark a sparse or inferred account provisional')
        if not any(c['status']=='design_inference' for c in claims.values()):
            raise ValueError(f'{tag}: distinguish an actual design choice from folklore')
    return dict(attested=sum(c['status']=='attested' for c in claims.values()),
                variants=sum(c['status']=='regional_variant' for c in claims.values()),
                inferences=sum(c['status']=='design_inference' for c in claims.values()),works=len(source))


def digest(payload):
    data=json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
    return sha256(data.encode('utf-8')).hexdigest()


@dataclass(frozen=True)
class Registry:
    rows:dict
    art:dict
    hashes:dict
    coverage:dict

    @classmethod
    def load(cls,ep=None):
        from .model import validate,private_file
        base=json_read(ROOT/'configs'/'ghost-library.json')
        validate('ghost-library',base)
        legacy=json_read(ROOT/'configs'/'ghost-presets.json')
        entries=distinct(base['profiles'],'ghost library')
        if ep is not None:
            where=Path(ep)/'ghost-species.json'
            if where.exists() or where.is_symlink():
                if where.is_symlink():raise ValueError('ghost-species.json must be an ordinary episode-local file')
                if where.stat().st_size>192_000:raise ValueError('ghost-species.json exceeds the authoring size limit')
                raw=json_read(private_file(ep,'ghost-species.json'))
                validate('ghost-library',raw)
                for id,v in distinct(raw['profiles'],'episode ghost library').items():
                    if id in entries:raise ValueError(f'{id}: episode library cannot replace a kit profile')
                    if v['kind']=='legacy' or v['status']=='existing_kit':
                        raise ValueError(f'{id}: episode profiles cannot declare themselves built-in')
                    entries[id]=v
        if set(legacy)!={i for i,r in entries.items() if r['kind']=='legacy'}:
            raise ValueError('ghost library legacy profiles must exactly cover existing presets')
        resolved={};hashes={};coverage={};visiting=set()
        def compile_row(id):
            if id in resolved:return resolved[id]
            if id in visiting:raise ValueError(f'{id}: variant inheritance cycle')
            r=entries.get(id)
            if r is None:raise ValueError(f'{id}: unknown inherited ghost profile')
            visiting.add(id)
            coverage[id]=provenance(r)
            kind=r['kind'];parent=r.get('inherits')
            if kind=='legacy':
                if r['status']!='existing_kit' or parent or 'art' in r:
                    raise ValueError(f'{id}: legacy registry entries cannot alter their preset')
                design=deepcopy(legacy[id])
            elif kind=='species':
                if parent or 'art' not in r or r['status']=='existing_kit':
                    raise ValueError(f'{id}: a new species needs its own checked art and research status')
                design=deepcopy(r['art'])
            else:
                if not parent or 'art' not in r:
                    raise ValueError(f'{id}: a family variant needs an explicit parent and distinct art')
                ancestor=deepcopy(compile_row(parent))
                ancestor['ghost'].pop('species',None);ancestor['ghost'].pop('definition_hash',None)
                patch=deepcopy(r['art'])
                overrides=patch.pop('ghost',{})
                if not isinstance(overrides,dict) or ('form' in overrides and overrides['form']!=ancestor['ghost']['form']):
                    raise ValueError(f'{id}: variant cannot switch its base silhouette family')
                design={**ancestor,**patch,'ghost':{**ancestor['ghost'],**overrides}}
                if design['ghost'].get('motion')=='still':design['ghost'].pop('lift_m',None)
                if design==ancestor:raise ValueError(f'{id}: choose an actual visible variant, not a new name alone')
            g=design.get('ghost')
            if not isinstance(g,dict) or set(g)&{'species','definition_hash'}:
                raise ValueError(f'{id}: define the art modules; the compiler supplies registry metadata')
            if g.get('form') not in FAMILIES or g.get('motion') not in FAMILIES[g['form']]['motions']:
                raise ValueError(f'{id}: art does not match an implemented motion family')
            for name in ('height','build','skin','shirt','bottom','hair_color'):
                if name not in design:raise ValueError(f'{id}: art is missing {name}')
            if kind!='legacy':
                hashes[id]=digest({'profile':r,'art':design,'parent_digest':hashes.get(parent)})
                design['ghost']={**g,'species':id,'definition_hash':hashes[id]}
            else:hashes[id]=digest({'profile':r,'art':design})
            validate('cast',[dict(id=id,name=r['name'],rig='apparition',**design)])
            if m:=g.get('modules'):
                if m['trail']=='none' and m['trail_length']!=0.:
                    raise ValueError(f'{id}: no trail needs trail_length zero')
                if m['trail']!='none' and m['trail_length']<.16:
                    raise ValueError(f'{id}: a trail needs a visible supported length or choose none')
            resolved[id]=design
            visiting.remove(id)
            return design
        for id in entries:compile_row(id)
        return cls(entries,resolved,hashes,coverage)

    def lookup(self,request,region=None,form=None):
        q=norm(request); r=norm(region) if region else ''
        if not q:raise ValueError('name the requested ghost or use --list')
        if form is not None and form not in FAMILIES:raise ValueError('shape hint is not an implemented family')
        if r and not any(ch.isalnum() for ch in r):raise ValueError('region must contain a name')
        matched=[v for id,v in self.rows.items() if q in {norm(id),norm(v['name']),*(norm(a) for a in v['aliases'])}]
        rows=[x for x in matched if not r or r in {norm(a) for a in x['region_tags']}]
        if len(rows)>1:
            return dict(request=request,classification='ambiguous',candidates=[dict(id=x['id'],region=x['region']) for x in rows],
                        next='Do not infer identities from appearance. Choose the evidenced regional profile explicitly.')
        if rows:
            x=rows[0];id=x['id']; art=deepcopy(self.art[id])
            return dict(request=request,classification='family_variant' if x['kind']=='variant' else 'existing_species',
                        profile=x,art=art,source_review=self.coverage[id],compatibility=FAMILIES[art['ghost']['form']],
                        next=f'Use preset {id} in the local ghost blueprint. Review the named sources before adapting cultural claims.')
        status='derivable' if form else 'research_required'
        return dict(request=request,classification=status,
                    explicit_family_hint=dict(id=form,**FAMILIES[form]) if form else None,
                    candidates_removed_for_region=[v['id'] for v in matched if v not in rows],
                    research_fields=['identity and variants','region and primary source','silhouette','movement',
                                     'environment and behavior','what remains inferred'],
                    next='Consult sources first. Record a new regional profile or label a sparse version provisional; this command does not research the name.')

    def verify_cast(self,cast):
        for d in cast.values():
            g=d.get('ghost',{})
            id=g.get('species')
            if id is None:continue
            if id not in self.art or self.rows[id]['kind']=='legacy':
                raise ValueError(f'{d["id"]}: unknown registered ghost species {id}')
            expected=self.art[id]['ghost']
            if g['definition_hash']!=expected['definition_hash']:
                raise ValueError(f'{d["id"]}: ghost definition changed; recompile the blueprint before planning')
            for key in ('form','modules'):
                if g.get(key)!=expected.get(key):
                    raise ValueError(f'{d["id"]}: {key} must match its registered species; edit the profile and recompile')


def state_recipe(profile,state,start=0.,end=1.):
    """Compile a named directorial state to the original timeline's fields."""
    if state not in STATES:raise ValueError('unknown apparition state')
    plan=profile['stage']
    if state=='hidden':
        return dict(apparition={'stage':'hidden'},expression='still',picture='show reaction, sound or empty space')
    if not 0<=start<end<=720:raise ValueError('state limits must be finite, ordered seconds')
    if state in ('faint','partial','soft','distant'):
        if not .24-1e-8<=end-start<=1.25+1e-8:
            raise ValueError('glimpse needs .24–1.25 s including fade')
        shape=plan['hint'] if state=='faint' else 'distant' if state=='distant' else plan['fragment']
        block=dict(stage='glimpse',start=start,end=end,fragment=shape)
        if state=='soft' and plan['soft']:block['soft_glimpse']=True
        return dict(apparition=block,expression='still',picture='keep the face unknown; use real distance or world occlusion when appropriate')
    if end-start<.42:raise ValueError('full reveal window must be at least .42 s')
    block=dict(stage='reveal',start=start,end=end,entry=plan['entry'] if start==0 else 'emerge')
    if state=='fade':
        leave=plan['fade_out']
        rise=.18 if block['entry']=='emerge' else 0.
        if end-start<leave+.42+rise-1.e-7:raise ValueError('leave .42 s of reveal in addition to emergence and fade')
        block['fade_out']=leave
    decision={'full':'climax framing','close':'frame the existing visual subject close only after the reveal beat',
              'threat':'hold on the reaction; author actor path and screen direction separately',
              'fade':'show the absence after a stable withdrawal'}[state]
    expression=plan.get('threat_expression','menace') if state=='threat' else 'menace' if state=='close' else 'still'
    return dict(apparition=block,expression=expression,picture=decision)
