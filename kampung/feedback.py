"""Reviewer-written notes from actual storyboard evidence, with explicit opt-in reuse."""
from hashlib import sha256
import json
from pathlib import Path
from .editorial import optional,fresh_storyboard
from .model import private_file,write
from .style import json_read
from .motion import clamp

CATEGORIES=('framing','timing','continuity','story','assets','sound')
STORES='feedback.json'
def clean(s,label):
    if not s or len(s.strip())<3 or len(s)>820:
        raise ValueError(f"{label}: add a meaningful short reviewer note")
    return s.strip()

def read(ep):
    p=ep/STORES
    if not p.exists() and not p.is_symlink():return []
    raw=json_read(private_file(ep,STORES))
    if raw.get('schema_version')!=1 or not isinstance(raw.get('notes'),list):raise ValueError("bad feedback file")
    return raw['notes']

def snap(ep,p,beat):
    board=fresh_storyboard(ep,p)
    f=next((r for r in board['evidence'] if r['beat']==beat),None)
    if f is None:raise ValueError("unknown evidence beat")
    return {k:f[k] for k in ('beat','shot','world','target','time','path','sha256','issues')}|{'source_hash':p['source_hash']}

def learn(ep,p,beat,reviewer,category,problem,correction,reuse=False,issue=None):
    idea=optional(ep)
    if idea is None:
        from .screenplay import optional as screenplay
        script=screenplay(ep)
        if script is None:raise ValueError("learn requires an editorial or screenplay episode and its evidence frames")
        idea=script['brief']
    r=clean(reviewer,'reviewer')
    a=clean(problem,'problem');b=clean(correction,'correction')
    if category not in CATEGORIES:raise ValueError("missing or invalid feedback category")
    s=snap(ep,p,beat)
    if issue and issue not in s['issues']:raise ValueError(f"reported technical issue is not present in the checked storyboard: {issue}")
    items=read(ep)
    note=dict(observed=s,reviewer=r,category=category,problem=a,correction=b,issue=issue,
              tags=idea['tags'],status='observed',reuse=bool(reuse))
    ident=sha256(json.dumps(note,sort_keys=True).encode()).hexdigest()[:12]
    if any(row['id']==ident for row in items):raise ValueError("feedback is already recorded")
    note['id']=ident
    write(ep/STORES,dict(schema_version=1,notes=items+[note]))
    return note

def resolve(ep,p,id,reviewer,verification):
    items=read(ep); entry=next((x for x in items if x['id']==id),None)
    if entry is None or entry['status']!='observed':raise ValueError("unknown or already verified feedback")
    old=entry['observed']
    s=snap(ep,p,old['beat'])
    if s['source_hash']==old['source_hash'] or s['sha256']==old['sha256']:
        raise ValueError("verify on a revised source and a changed evidence image")
    if s['target']!=old['target']:raise ValueError("fix must preserve the intended evidence target")
    if entry['issue'] and entry['issue'] in s['issues']:
        raise ValueError("reported technical issue still exists")
    if any(c in s['issues'] for c in ('EVIDENCE_OUTSIDE_SAFE_FRAME','EVIDENCE_TOO_SMALL','ACTION_NOT_ACTIVE')):
        raise ValueError("revised evidence still fails a required projection check")
    entry.update(status='verified',verified=dict(s,reviewer=clean(reviewer,'reviewer'),
        note=clean(verification,'verification')),evidence_scope='reviewer-attested; no audience/user certification')
    write(ep/STORES,dict(schema_version=1,notes=items))
    return entry

def latest_source(ep):
    from .model import source_hash
    try:return source_hash(ep)
    except (OSError,ValueError,KeyError):return None

def relevant(ep,tags,evidence_types,limit=6):
    """A note can transfer only with overlap, opt-in, verified revision and fresh file evidence."""
    found=[]
    for p in sorted(ep.parent.iterdir()):
        if not p.is_dir() or p.is_symlink() or p==ep or (p/STORES).is_symlink():continue
        try: notes=read(p)
        except (OSError,ValueError,TypeError):continue
        if not notes:continue
        h=latest_source(p)
        for item in notes:
            try:
                v=item.get('verified',{})
                overlap=sorted(set(item['tags'])&set(tags))
                target=v.get('target',{}).get('kind')
                if not (item['reuse'] is True and item['status']=='verified' and h and h==v.get('source_hash') and overlap and target in evidence_types):
                    continue
                from .editorial import hash_frame
                if hash_frame(private_file(p,v['path']))!=v['sha256']:continue
                rec={k:item[k] for k in ('id','category','problem','correction')}
                if not all(isinstance(x,str) for x in rec.values()):continue
                rec.update(episode=p.name,shot=v['shot'],shared_tags=overlap,evidence_type=target)
                found.append((-len(overlap),p.name,item['id'],rec))
            except (KeyError,ValueError,OSError,TypeError):continue
    return [a[-1] for a in sorted(found,key=lambda row:row[:3])[:limit]]
