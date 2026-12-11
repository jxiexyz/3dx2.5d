"""An offline preproduction workbench. Never modifies story, episode or receipts."""
import hashlib
import json
from pathlib import Path
import re
import sys

from . import screenplay, speech
from .model import load, private_file, source_hash, validate
from .story_plan_recipes import CHANNEL_PURPOSE, COVERAGE, LEADS, LIGHT, MOTION, NEEDS, PLACES
from .style import json_read

MAX_SOURCE_BYTES=256_000
MAX_LINES=5000
STORY_FIELDS={'village':'village', 'forest':'forest',
              'mountain':'mountain', 'river':'river', 'lake':'lake'}
HEADING=re.compile(r'^\s{0,3}(?:#{2,4}\s+\S|\d+[.)]\s+(?:INT\.|EXT\.|ADEGAN)|(?:INT\.|EXT\.|INT/EXT\.|ADEGAN\s+\d+|SCENE\s+\d+))',re.IGNORECASE)
STAGE_NEXT=[
    'Transfer accepted intent to the existing screenplay, cast, worlds and treatment. Keep one authoritative screenplay.',
    'Review the drafted screenplay and narrative gate, then run plan → review → contact-sheet --proof → contact-sheet --proof --verify.',
    'A real representative wide and/or reverse establishes depth, orientation, contacts and phone-size reading. Stills do not verify movement or audio.',
    'Before final, review the current cut in motion with any legally imported takes. Use the existing approvals; this note never approves or renders.'
]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(path, label):
    if not path.is_file():
        raise ValueError(f'{label}: point to a regular UTF-8 file')
    with path.open('rb') as f:
        return bounded(f.read(MAX_SOURCE_BYTES+1),label)


def bounded(raw,label):
    if len(raw)>MAX_SOURCE_BYTES:
        raise ValueError(f'{label}: cap at {MAX_SOURCE_BYTES} bytes; use a sequence of scenes rather than an entire novel')
    try:text=raw.decode('utf-8')
    except UnicodeDecodeError as e:raise ValueError(f'{label}: use UTF-8 text') from e
    if '\x00' in text or not text.lstrip('\ufeff').strip():raise ValueError(f'{label}: give nonempty UTF-8 text')
    return raw,text


def strict_json(path,label):
    raw,text=read(path,label)
    def pairs(entries):
        obj={}
        for k,v in entries:
            if k in obj:raise ValueError(f'{label}: duplicate JSON key {k}')
            obj[k]=v
        return obj
    def nonfinite(_):raise ValueError(f'{label}: numbers must be finite')
    return json.loads(text,object_pairs_hook=pairs,parse_constant=nonfinite),sha(raw)


def optional_read(ep,name):
    path=ep/name
    if path.exists() or path.is_symlink():return private_file(ep,name)
    return None


def segment(lines):
    found=[]
    fence=None
    for i,ln in enumerate(lines,1):
        f=re.match(r'^\s{0,3}(\x60{3,}|~{3,})',ln)
        if f:
            key=f[1]
            if not fence:fence=key
            elif key[0]==fence[0] and len(key)>=len(fence):fence=None
            continue
        if not fence and HEADING.match(ln.lstrip('\ufeff')):found.append(i)
    if not found:return [(1,len(lines),None)]
    # Title or prose before its first heading remains in the full source.
    return [(i,j-1,lines[i-1].strip().lstrip('#').strip())
            for i,j in zip(found,[*found[1:],len(lines)+1])]


def clip(lines,ref):
    i,j=ref
    if not (1<=i<=j<=len(lines)):
        raise ValueError(f'story plan: line range {i}–{j} lies outside the supplied story or is reversed')
    s=''.join(lines[i-1:j])
    if not s.strip():raise ValueError(f'story plan: line range {i}–{j} does not contain story text')
    return dict(lines=[i,j],text=s)


def sorted_notes(notes,lines,auth):
    scenes={};last=0;all_beats=set()
    for s in notes.get('scenes',[]):
        k=s['id']
        if k in scenes:raise ValueError(f'story plan: duplicate scene note {k}')
        if auth and k not in auth:
            raise ValueError(f'story plan: scene note {k} must reference an existing screenplay scene ID')
        r=s.get('lines')
        if not r and not auth:raise ValueError(f'story plan: source lines required for proposed scene {k}')
        if r:
            clip(lines,r)
            if r[0]<=last:raise ValueError(f'story plan: scene line ranges overlap or are out of source order at {k}')
            last=r[1]
        beats={}; prior=0
        for b in s.get('beats',[]):
            bid=b['id'];sr=b.get('lines')
            if bid in all_beats:raise ValueError(f'story plan: duplicate beat note {bid}')
            if auth and bid not in {x['id'] for x in auth[k]['beats']}:
                raise ValueError(f'story plan: beat {bid} is not in screenplay scene {k}')
            if not auth and not sr:raise ValueError(f'story plan: source lines required for proposed beat {bid}')
            if sr:
                clip(lines,sr)
                if (r and not r[0]<=sr[0]<=sr[1]<=r[1]) or prior>sr[0]:
                    raise ValueError(f'story plan: beat line range {bid} must stay in its scene and follow source order')
                prior=sr[0]
            if b.get('motion')=='walking_pov' and b.get('purpose') not in (None,'subjective'):
                raise ValueError(f'story plan: {bid} walking_pov needs subjective purpose')
            all_beats.add(bid);beats[bid]=b
        scenes[k]={**s,'beats':beats}
    return scenes


def existing_worlds(ep):
    p=optional_read(ep,'worlds.json')
    if not p:return {}
    value,_=strict_json(p,'worlds')
    validate('worlds',value)
    out={w['id']:w for w in value}
    if len(out)!=len(value):raise ValueError('story plan: duplicate world IDs')
    return out


def authored_place(w):
    # Timber geometry alone does not tell us whether the scene is inside.
    context=w.get('setting',{}).get('context')
    intent=w.get('setting',{}).get('settlement',{}).get('intent')
    if context in ('home','village') and intent=='isolated':return 'isolated_home'
    if context:return STORY_FIELDS.get(context)
    if w.get('fields') and w.get('paths'):return 'rice_fields'
    return None


def gear_choices(names,place):
    options=[]
    for name in names:
        row=dict(id=name,**NEEDS[name])
        if name=='grass' and place in {'timber_room','bilik_room','urban'}:
            row['caution']='Only outside on intentional soil, a planter/verge, or through a real opening. Keep floor, pavement and circulation clean.'
        options.append(row)
    return options


def beat_plan(beat,note,lines,scene,bound=None,first_beat=False):
    b=beat or {}
    e=b.get('evidence',{})
    lead=b.get('channel') or note.get('lead')
    if b and note.get('lead',lead)!=lead:
        raise ValueError(f'story plan: {b["id"]} lead must agree with the authoritative screenplay channel')
    if 'attention' in note:
        watch=note['attention']; origin='direction note'
    else:
        watch={k:v for k,v in e.get('target',{}).items() if k in ('id','kind','part')} or None
        origin='screenplay evidence' if watch else None
    if watch and b and watch['kind']=='actor' and watch['id'] not in scene['cast']:
        raise ValueError(f'story plan: {b["id"]} attention actor is not in the screenplay scene cast')
    if watch and b and watch['kind']=='world' and watch['id']!=scene['world']:
        raise ValueError(f'story plan: {b["id"]} attention world differs from screenplay world')
    purpose=note.get('purpose')
    pick='direction note' if purpose else 'from authored channel/evidence'
    if not purpose and lead:
        if lead=='environment' and watch and watch['kind']!='world':
            purpose='action'
        elif lead=='image' and watch and watch['kind']=='prop':
            purpose='detail'
        elif lead=='image' and watch and watch['kind']=='world':
            purpose='place'
        else:
            purpose=CHANNEL_PURPOSE.get(lead)
    motion=note.get('motion')
    if motion=='walking_pov' and purpose not in (None,'subjective'):
        raise ValueError(f'story plan: {note["id"]} walking_pov requires a subjective, not {purpose}, setup')
    if motion=='walking_pov':purpose='subjective';pick='direction note'
    caution=[]
    if not lead:caution.append('Choose whether picture, action, dialogue, purposeful narration, sound or stillness carries this change.')
    if not purpose:caution.append('Pin down what changes and what to look at before comparing angles; no shot inferred.')
    if not watch:caution.append('Name a measurable world, actor or prop target before claiming framing or a matched cut.')
    if purpose=='subjective':
        caution.append('Identify the observer and eyeline, then retain objective geography as needed. The pictured target is not necessarily the observer.')
    if not lead and purpose=='place':
        caution.append('A stable opening can show place; only add context VO if it contributes new information.')
    if first_beat and purpose not in (None,'place'):
        caution.append('This is not a place-first opening. Plan the motivated cold open and show geography when needed.')
    if purpose=='reaction' and lead=='sound':
        caution.append('Name the heard source in production notes, not in the picture or narration if it must stay hidden.')
    if note.get('withhold') or b.get('reveal'):
        caution.append('Check first audience access in the real frames/audio. Do not expose it earlier via the approach, VO, sharp focus or insert.')
    if b and watch and e.get('target') and (watch['kind'],watch['id'])!=(e['target']['kind'],e['target']['id']):
        caution.append('Camera attention differs from screenplay evidence. Keep both readable or change the coverage intentionally without overriding the evidence.')
    picture=None
    if purpose:
        framing,alternative,advice,compare=COVERAGE[purpose]
        picture=dict(purpose=purpose,selection=pick,shot_type=framing,alternative_shot_type=alternative,
                     proposal=advice,compare=compare,guide='docs/coverage.md',
                     coverage_example=dict(purpose=purpose,watch=watch,reason=note['intent'])
                         if watch and note.get('intent') else None)
        profile={'place':'establishing','action':'medium','exchange':'dialogue',
                 'reaction':'close','detail':'close','subjective':'pov','hold':'wide'}[purpose]
        reason=('Keep the geography deep until the viewer understands the place.' if purpose=='place' else
                'Try sharpening the authored picture subject, not necessarily the current voice. Keep the scene legible.')
        if note.get('withhold') or b.get('reveal'):
            reason+=' Do not use focus to lead protected evidence; prefer a hold until its actual beat.'
        picture['lens_focus']=dict(profile=profile,optional=True,proposal=reason,guide='docs/depth-focus.md')
    data=dict(id=b.get('id') or note.get('id'),source_excerpt=clip(lines,note['lines']) if 'lines' in note else None,
              provenance='screenplay' if beat else 'proposed notes',
              action=b.get('action'),change=b.get('change'),causes=b.get('because',[]),release_facts=b.get('reveal',[]),
              direction=note.get('intent'),withhold=note.get('withhold'),
              attention=watch,attention_source=origin,lead=lead,picture=picture,
              blocking=LEADS[lead][1] if lead else None, blocking_intent=note.get('blocking_intent'),
              sound=dict(proposal=LEADS[lead][0] if lead else None,intent=note.get('sound_intent'),
                         guide='docs/voice-first-experience.md' if lead in ('narration','sound')
                         else 'docs/authoring.md') if lead or note.get('sound_intent') else None,
              motion=dict(kind=motion,guide=MOTION[motion][0],proposal=MOTION[motion][1]) if motion else None,
              review=caution)
    if bound:
        data['bound_picture']=bound
        performed=(bound.get('authored_coverage') or {}).get('watch')
        watch_key=lambda q:(q['kind'],q['id'],q.get('part'))
        if watch and performed and watch_key(watch)!=watch_key(performed):
            caution.append('The staged coverage watches a different target. Verify the deliberate choice against the current proof; no shot was changed.')

    return data


def one_scene(s,note,lines,worlds,bindings,first=False):
    w=worlds.get(s['world'],{}) if s else {}
    actual=authored_place(w)
    suggested=note.get('setting',actual)
    lum=note.get('light')
    place=dict(id=suggested,selection='direction note' if note.get('setting') else 'declared world metadata',
               **PLACES[suggested]) if suggested else None
    light=dict(palette=LIGHT[lum][0],proposal=LIGHT[lum][1],selection='direction note') if lum in LIGHT else None
    problems=[]
    if place is None:problems.append('Declare the real kind of place, useful landmark, routes and circulation; raw story language did not choose assets.')
    if light is None:problems.append('Choose the scene’s day/dusk/night treatment and physical light source after reading the original.')
    if actual and note.get('setting') and suggested!=actual:
        problems.append(f'Directed recipe {suggested} differs from existing {actual} context; confirm this is an intentional view/room of the same world.')
    if not note.get('activity') and not s:
        problems.append('Name what is already happening at the first frame; people do not wait for the camera.')
    beats=[]
    d=note.get('beats',{})
    for j,b in enumerate(s['beats'] if s else d.values()):
        details=(d.get(b['id'],{}) if s else b)
        bound=(bindings or {}).get(b['id'])
        beats.append(beat_plan(b if s else None,details,lines,s,bound,first and j==0))
    if not beats:
        problems.append('Mark at least the meaningful changes and what each beat lets the audience see or hear.')
        if first:problems.append('Compare a stable place-first wide with a motivated detail or cold open. Choose from the prose; neither is applied by default.')
    return dict(id=s['id'] if s else note.get('id'),label=note.get('label'),
                provenance='screenplay' if s else ('source heading' if note.get('label') else 'proposed notes'),
                source_excerpt=clip(lines,note['lines']) if 'lines' in note else None,
                world=s['world'] if s else None,time_of_day=s['time_of_day'] if s else None,
                activity=note.get('activity'),layout_intent=note.get('layout_intent'),light_intent=note.get('light_intent'),
                objective=s.get('objective') if s else None,
                scene_conflict=s.get('conflict') if s else None,cast=s.get('cast') if s else None,
                actual_setting=actual,setting=place,lighting=light,kit=gear_choices(note.get('needs',()),suggested),
                beats=beats,review=problems)


def run(ep,source=None,notes_input=None,check_picture=False):
    project=json_read(private_file(ep,'project.json'))
    validate('project',project)
    if source=='-':
        raw,text=bounded(sys.stdin.buffer.read(MAX_SOURCE_BYTES+1),'stdin')
        label='stdin verbatim'
    else:
        p=Path(source) if source else private_file(ep,'story.md')
        label='provided file' if source else 'episode story.md'
        raw,text=read(p,label)
    lines=text.splitlines(keepends=True)
    if len(lines)>MAX_LINES:raise ValueError(f'story plan: at most {MAX_LINES} source lines')
    notes={}; note_sha=None
    if notes_input:
        notes,note_sha=strict_json(Path(notes_input),'direction notes')
        validate('story-plan-notes',notes)
        if notes.get('source_sha256',sha(raw))!=sha(raw):
            raise ValueError('story plan: the notes refer to a different text revision; review the line anchors before updating the digest')
    script=screenplay.optional(ep)
    auth=screenplay.inspect_story(script)['scenes'] if script else {}
    n=sorted_notes(notes,lines,auth)
    worlds=existing_worlds(ep)
    timeline=None
    bound=None
    if check_picture:
        if not script:raise ValueError('story plan: --check-picture needs the existing screenplay.json and a staged treatment')
        vals=load(ep)
        _,_,bound,cues,warnings,seconds=screenplay.bind(script,*vals,speech.optional(ep))
        staged={s['id']:s for s in vals[3]['shots']}
        for beat_info in bound.values():
            shot=staged[beat_info['shot']]
            beat_info['authored_shot_type']=shot['type']
            beat_info['authored_coverage']=shot.get('coverage')
            lens=getattr(vals[3],'focus_plan',{}).get(shot['id'])
            if lens:
                t=beat_info['frame']/vals[0]['fps']-lens.on
                depth,target,progress=lens.state(t,lens.camera(t))
                beat_info['authored_lens_focus']=dict(profile=lens.spec['profile'],focus_m=round(depth,3),
                                                       target=target,transition_mix=round(progress,3))
        timeline=dict(source_hash=source_hash(ep),fps=vals[0]['fps'],seconds=seconds,
                      spoken_cues=cues,warnings=warnings,
                      status='Bound to authored frame and local cue rows; no AV playback, asset generation or approval.')
    if auth or n:
        scenes=[one_scene(auth.get(k),n.get(k,{}),lines,worlds,bound,i==0)
                for i,k in enumerate(auth or n)]
        segmentation='screenplay' if auth else 'direction notes'
    else:
        scenes=[one_scene(None,dict(lines=[a,b],label=heading),lines,worlds,None)
                for a,b,heading in segment(lines)]
        segmentation='rough source headings; verify by hand'
    issues=[]
    if project.get('renderer','legacy')!='threejs':
        issues.append('Recipes target Hybrid. This episode selects legacy; use a fresh init --renderer threejs --living or explicitly review a migration before using native fields.')
    if not (auth or n):
        issues.append('Raw prose has not been interpreted: verify the sections and supply explicit notes for scene/beat-specific choices.')
    if source and auth:
        issues.append('Imported text is a reference. Compare it with the authoritative screenplay before adopting or changing any source.')
    if notes_input and 'source_sha256' not in notes and any(
            a.get('lines') or any(b.get('lines') for b in a.get('beats',())) for a in notes['scenes']):
        issues.append('Notes do not pin a source revision. Verify the source-line ranges, then optionally record the reported source SHA256.')
    if timeline is None:
        issues.append('Unbound plan: no invented seconds, audio file, recording, motion keyframes or episode IDs. Set timing in the existing sources.')
    return dict(schema_version=1,kind='production_options_not_screenplay',source=dict(kind=label,sha256=sha(raw),text=text,
                line_count=len(lines)),screenplay_sha256=sha(private_file(ep,'screenplay.json').read_bytes()) if auth else None,
                notes_sha256=note_sha,segmentation=segmentation,renderer=project.get('renderer','legacy'),scenes=scenes,
                picture_binding=timeline,review=issues,next=STAGE_NEXT,approval=False)


def markdown(result):
    def plain(s):
        s=str(s).replace('\r',' ').replace('\n',' ').replace('<','&lt;').replace('>','&gt;')
        return re.sub(r'([\[\]*_~\x60])', lambda m:chr(92)+m[0],s)
    out=['# Story-to-video options','',f'Source SHA256: {result["source"]["sha256"]}',
         f'Sections: {result["segmentation"]}. Suggested staging, not an approved screenplay.','']
    def add(name,n):
        if n:out.append(f'- **{name}:** {plain(n)}')
    def recipe(name,r):
        if r:
            add(name, (r.get('id','')+' — ' if r.get('id') else '')+r['suggestion']+
                f' {r["compare"]} See {r["guide"]}.')
            add('Caution',r.get('caution'))
    for i,s in enumerate(result['scenes'],1):
        out+=['',f'## {plain(s["id"] or s["label"] or f"Section {i}")}']
        ref=s['source_excerpt']
        if ref:
            add('Source',f'lines {ref["lines"][0]}–{ref["lines"][1]}')
            for line in ref['text'].splitlines():out.append('> '+plain(line))
        add('Declared world / time', ' / '.join(x for x in (s['world'],s['time_of_day']) if x))
        add('Scene objective',s['objective']);add('Initial activity',s['activity'])
        recipe('Set and geography',s['setting']);add('Local layout',s['layout_intent'])
        if s['lighting']:add('Lighting',s['lighting']['palette']+': '+s['lighting']['proposal'])
        add('Physical light source',s['light_intent'])
        for r in s['kit']:recipe(r['route'],r)
        for issue in s['review']:add('To resolve',issue)
        for b in s['beats']:
            out+=['',f'### {plain(b["id"])}']
            if b['source_excerpt']:
                a,z=b['source_excerpt']['lines'];add('Source',f'lines {a}–{z}')
            add('Story action',b['action']);add('Change',b['change']);add('Direction',b['direction'])
            if b['attention']:add('Watch',b['attention']['kind']+' '+b['attention']['id'])
            if b['picture']:
                add('Picture alternatives',b['picture']['proposal']+' '+b['picture']['compare'])
                f=b['picture'].get('lens_focus')
                if f:add('Optional lens focus',f['profile']+' · '+f['proposal']+' See '+f['guide']+'.')
            if b['motion']:add('Optional motion',b['motion']['proposal']+' See '+b['motion']['guide']+'.')
            add('Blocking and performance',b['blocking']);add('Local blocking',b['blocking_intent'])
            if b['sound']:
                add('Sound and voice',b['sound']['proposal']);add('Specified cue or quiet',b['sound']['intent'])
            add('Keep hidden',b['withhold'])
            if b.get('bound_picture'):add('Bound evidence',f'{b["bound_picture"]["shot"]} / edit frame {b["bound_picture"]["frame"]}')
            for issue in b['review']:add('To resolve',issue)
    if result['picture_binding']:
        binding=result['picture_binding']
        out+=['','## Authored edit schedule']
        add('Scope',binding['status'])
        for cue in binding['spoken_cues']:
            add(cue['id'],f'{cue["playback"]}: edit frames {cue["first_frame"]}–{cue["end_frame_exclusive"]} (exclusive)')
    out+=['','## Handoff']+[f'- {a}' for a in (*result['review'],*result['next'])]
    out.append('\n')
    return '\n'.join(out)
