"""Explicit story/picture contracts, not a generator or literary quality score."""
import json
import math
import re
from .style import ROOT, json_read

SOURCE = 'screenplay.json'
PREVIEW = 'build/screenplay.json'
PACE = {'deliberate':(1.2,2.5),'measured':(1.6,3.2),'ordinary':(1.8,3.9),'quick':(2.3,4.8)}
WORD = re.compile(r"[^\W_]+(?:[-’'][^\W_]+)*",re.UNICODE)
QUALITATIVE = (
    'Does the opening earn curiosity without a misleading promise?',
    'Could each difficult choice arise from this character, and does it cost something?',
    'Does the viewer understand the essential change without hearing the visible action explained?',
    'Read dialogue aloud: register, rhythm, subtext, silence and differing voices.',
    'Does the evidence earn a reveal, shift an earlier interpretation, and leave an ending that matters?',
    'Verify local behavior, culture, terminology, performance, originality and geography with a person.',
    'Watch the actual cut: timing, caption/prop readability, sound, reaction, continuity and unnecessary shots.',
)

class StoryError(ValueError):
    def __init__(self,code,where,why):
        self.code,self.where,self.why=code,where,why
        super().__init__(f'screenplay {code} [{where}]: {why}')


def fail(code,where,why):
    raise StoryError(code,where,why)


def optional(ep):
    path=ep/SOURCE
    if not path.exists() and not path.is_symlink():return None
    from .model import private_file,validate
    p=private_file(ep,SOURCE)
    value=json.loads(p.read_text(encoding='utf-8'),
        parse_constant=lambda k: fail('SCHEMA',SOURCE,f'disallow non-finite number {k}'))
    validate('screenplay',value)
    return value


def unique(rows,label):
    d={}
    for r in rows:
        k=r['id']
        if k in d:fail('DUPLICATE_ID',label,f'{k} already exists')
        d[k]=r
    return d


def linked(a,b,beats):
    """Either may precede the other in an intentionally nonlinear presentation."""
    def ancestors(x,y):
        remaining=[x]; seen=set()
        while remaining:
            k=remaining.pop()
            if k==y:return True
            if k not in seen:
                seen.add(k);remaining.extend(beats[k]['because'])
        return False
    return ancestors(a,b) or ancestors(b,a)


def advise(b,runtime=None):
    c=json_read(ROOT/'configs'/'story-craft.json')
    duration=b['duration_s']
    guide=next(x for x in c['duration_guides'] if duration<=x['max_seconds'])
    g=c['genres'][b['genre']]
    return dict(hook=dict(selected=b['hook'],note=c['hooks'][b['hook']],alternatives=g['hooks']),
                structures=[dict(id=s,note=c['structures'][s]) for s in b['structure']],
                alternative_structures=g['structures'],genre_note=g['review'],
                target_seconds=duration,assembled_seconds=runtime,planning_note=guide['note'],
                principle='Options, not formulas. Use the structure, voice and pace the authored story earns.')


def inspect_story(src):
    """Validate identities, diegetic time and audience knowledge independently."""
    people=unique(src['characters'],'characters')
    facts=unique(src['facts'],'facts')
    qs=unique(src['questions'],'questions')
    states=unique(src['states'],'states')
    scenes=unique(src['scenes'],'scenes')
    cues=unique(src['cues'],'cues')
    beats=unique([b for s in scenes.values() for b in s['beats']],'beats')
    if sum(q['kind']=='central' for q in qs.values())!=1:
        fail('CENTRAL_QUESTION','questions','write exactly one central promise; add secondary threads as needed')
    for q in qs.values():
        if (q['ending']=='ambiguous')!=('bounds' in q):
            fail('AMBIGUITY',q['id'],'leave ambiguity intentional: give two or more competing readings only when marked ambiguous')
    cer=next(q for q in qs.values() if q['kind']=='central')
    if src['brief']['ending'] in ('ambiguous','open') and cer['ending']=='answer':
        fail('ENDING_MISMATCH',cer['id'],'an open ending still needs a transformed question or bounded uncertainty')
    if src['brief']['ending'] not in ('ambiguous','open','unsettling','sting') and cer['ending']=='ambiguous':
        fail('ENDING_MISMATCH',cer['id'],'mark the ending as intentionally uncertain')
    for a in people.values():
        refs=[v['with'] for v in a.get('relationships',[])]
        if a['id'] in refs or len(set(refs))!=len(refs) or not set(refs)<=people.keys():
            fail('RELATIONSHIP',a['id'],'relationship must name a different registered character once')
    narr=src['narration']
    vocal=narr['mode']!='none'
    if vocal!=('voice' in narr):
        fail('NARRATOR','narration','give narration an explicit voice ID, or choose none with no voice fields')
    if not vocal and any(key in narr for key in ('approach','clock','connection')):
        fail('NARRATOR','narration','with narration off, do not declare a narrative voice approach, clock or connection')
    if vocal:
        restricted=narr['mode'] in ('first_person','reflective','internal','unreliable')
        if restricted and narr['voice'] not in people:
            fail('NARRATOR','narration','personal/limited narration must reference a character whose knowledge can be checked')
        if 'clock' in narr and not restricted:
            fail('NARRATOR','narration','a separate telling time is for a declared limited retrospective voice')
        if narr['mode']=='reflective' and 'clock' not in narr:
            fail('NARRATOR','narration','a retrospective voice needs a declared telling clock in story time')
    knowledge={k:set() for k in people}
    for f in facts.values():
        if not set(f['known_to'])<=people.keys():fail('UNKNOWN_PERSON',f['id'],'starting knowledge names someone outside the character cards')
        for actor in f['known_to']:knowledge[actor].add(f['id'])

    if len(beats)>540:fail('WORKBENCH_SIZE','beats','split very long productions into coherent local episodes')
    where={}; time={}; cut_seq=[]
    for s in scenes.values():
        if not set(s['cast'])<=people.keys():fail('UNKNOWN_PERSON',s['id'],'scene cast needs matching character cards')
        prev=-1
        for b in s['beats']:
            i=b['id']; when=b['at']
            if when<=prev:fail('SCENE_CLOCK',i,'scene beats need increasing story-time offsets')
            time[i]=s['clock']+when;where[i]=s;cut_seq.append(i);prev=when
    for b in beats.values():
        k=b['id']
        for cause in b['because']:
            if cause not in beats or time[cause]>=time[k]:
                fail('CAUSAL_CLOCK',k,f'cause {cause} must exist at a strictly earlier story time (it may appear later on screen)')
        if 'cost' in b and 'choice' not in b:
            fail('CHOICE_COST',k,'a stated choice cost needs the decision it belongs to')
    pos={k:i for i,k in enumerate(cut_seq)}
    timeline=sorted(beats,key=lambda k:(time[k],pos[k]))
    learned={}; snapshots={}; history=[]
    conditions={k:v['initial'] for k,v in states.items()}
    simultaneous={}
    for k in timeline:
        b=beats[k]; scene=set(where[k]['cast'])
        base={a:set(v) for a,v in knowledge.items()}
        if time[k] not in simultaneous:simultaneous[time[k]]=base
        base=simultaneous[time[k]]
        changed=set()
        for entry in b.get('learn',[]):
            a=entry['actor'];f=entry['fact'];srcid=entry.get('from')
            if a not in scene or f not in facts:
                fail('KNOWLEDGE_REFERENCE',k,f'{a}/{f}: learner must be in scene and fact must be registered')
            if (a,f) in changed:fail('KNOWLEDGE_DUPLICATE',k,f'{a} learns {f} more than once in one beat')
            changed.add((a,f))
            if entry['via']=='told':
                if srcid not in scene or srcid==a or f not in base.get(srcid,set()):
                    fail('TELLER_NOT_INFORMED',k,f'{srcid} cannot tell {a} {f} before knowing it and being present')
            elif srcid:
                fail('KNOWLEDGE_REFERENCE',k,'only told knowledge names an informing character')
            if entry['via']!='infer':knowledge[a].add(f)
        for u in b.get('relies_on',[]):
            a=u['actor']
            if a not in scene:fail('UNKNOWN_PERSON',k,f'decision-maker {a} is not in the scene')
            certain=set(base.get(a,set()))|{e['fact'] for e in b.get('learn',[]) if e['actor']==a and e['via']!='infer'}
            unknown=set(u['facts'])-certain
            if unknown:fail('UNLEARNED_FACT',k,f'{a} acts on facts not yet known: {", ".join(sorted(unknown))}')
        for change in b.get('state',[]):
            s=change['slot'];old,new=change['before'],change['after']
            if s not in states:fail('UNKNOWN_STATE',k,f'{s} is not in the continuity ledger')
            marker=(time[k],s)
            if marker in learned:
                fail('STATE_COLLISION',k,f'{s} changes twice at the same story instant; give both actions a clear order')
            if conditions.get(s)!=old or old==new:
                fail('STATE_CONTINUITY',k,f'{s}: story-time ledger expects {conditions.get(s)!r}; record a genuine transition from that value')
            learned[marker]=k;conditions[s]=new
            history.append(dict(beat=k,story_time=time[k],slot=s,from_state=old,to_state=new))
        snapshots[k]={a:set(base[a])|{e['fact'] for e in b.get('learn',[]) if e['actor']==a and e['via']!='infer'} for a in people}
    release={f:None for f,v in facts.items() if v['audience']}
    opened={}; planted={}; closed={}
    for k in cut_seq:
        b=beats[k]
        for ask in b.get('opens',[]):
            if ask not in qs or ask in opened:fail('QUESTION_OPEN',k,f'{ask} must be a declared, not already opened question')
            opened[ask]=k
        for ask in b.get('set_up',[]):
            if ask not in qs or ask in closed:fail('SETUP_ORDER',k,f'{ask}: setup only belongs to a declared unresolved thread')
            planted.setdefault(ask,[]).append(k)
        for f in b.get('reveal',[]):
            if f not in facts or f in release:
                fail('REVEAL_DUPLICATE',k,f'{f} must be a registered fact not already known to the audience')
            release[f]=k
        for end in b.get('closes',[]):
            ask=end['question']
            if ask not in opened or ask in closed or opened[ask]==k:
                fail('PAYOFF_ORDER',k,f'{ask}: an ending must follow an opened thread, exactly once')
            if not linked(k,opened[ask],beats):
                fail('UNLINKED_PAYOFF',k,f'{ask}: connect this answer, transformation or ambiguity to the original opening through real causes')
            clues=planted.get(ask,[])
            if (clues or qs[ask]['ending']=='transform' or
                (qs[ask]['kind']=='central' and src['brief']['ending'] in ('twist','ambiguous','open'))):
                if not any(q!=k and (linked(k,q,beats) or linked(opened[ask],q,beats)) for q in clues):
                    fail('UNPLANTED_PAYOFF',k,f'{ask}: earlier connected clues are required for this outcome')
            closed[ask]=dict(beat=k,outcome=end['outcome'],setups=clues)
    incomplete=set(qs)-closed.keys()
    if incomplete:fail('DANGLING_PROMISE','questions','open and resolve, transform or explicitly bound: '+', '.join(sorted(incomplete)))
    order={k:i for i,k in enumerate(cut_seq)}
    for x in cues.values():
        ident=x['id']; k=x['beat']; who=x['speaker']
        if k not in beats:fail('CUE_BEAT',ident,'line must belong to an authored beat')
        if x['channel']=='narration':
            if not vocal or who!=narr['voice']:
                fail('NARRATOR',ident,'voice does not match the written narration contract')
        elif who not in where[k]['cast']:
            fail('CUE_SPEAKER',ident,'dialogue speaker must be a participant in this scene (on- or offscreen)')
        if x.get('listener') and (x['listener'] not in where[k]['cast'] or x['listener']==who):
            fail('CUE_LISTENER',ident,'listener must be another participant of the scene')
        txt=x['text']; clean=txt.strip()
        if not WORD.search(clean) or any(y in txt for y in '[]<>\n'):
            fail('TEXT_NOT_CLEAN',ident,'write only the words heard; keep bracket directions, markup and breath in delivery metadata')
        if any(not re.search(r'\b'+re.escape(y.casefold())+r'\b',clean.casefold()) for y in x['delivery'].get('emphasis',[])):
            fail('EMPHASIS_TEXT',ident,'emphasis should point to actual words in the clean line')
        certainty=set(x.get('asserts',[]));guess=set(x.get('speculates',[]))
        if not (certainty|guess)<=facts.keys() or (certainty&guess):
            fail('FACT_REFERENCE',ident,'refer only to registered facts; certainty and guesses must not overlap')
        who_knows=snapshots.get(k,{}).get(who,set())
        if x['channel']=='narration' and who in people and 'clock' in narr:
            if narr['clock']<time[k]:fail('NARRATOR_CLOCK',ident,'recounting voice is earlier than the event being narrated')
            known={f for f,v in facts.items() if who in v['known_to']}
            for old in timeline:
                if time[old]<=narr['clock']:known.update(snapshots[old][who])
            who_knows=known
        if who in people and certainty-who_knows:
            fail('SPEAKER_NOT_INFORMED',ident,f'{who} cannot assert {", ".join(sorted(certainty-who_knows))}; disclose how they know or mark as speculation')
        if x['display']!='written_only':
            leaks=[f for f in certainty if f not in release or release[f] is not None and order[release[f]]>order[k]]
            if leaks:fail('EARLY_REVEAL',ident,'spoken or captioned line discloses facts not yet scheduled: '+', '.join(sorted(leaks)))
        if x['delivery'].get('interrupts')==ident or x['delivery'].get('interrupts') and x['delivery']['interrupts'] not in cues:
            fail('INTERRUPTION',ident,'interrupts must refer to a different authored line')
        pair=x.get('explicit_crosstalk')
        if pair and (pair==ident or pair not in cues or cues[pair].get('explicit_crosstalk')!=ident):
            fail('CROSSTALK',ident,'mutually name a different line to intentionally overlap it')
    return dict(people=people,beats=beats,where=where,scenes=scenes,cues=cues,facts=facts,release=release,
                order=cut_seq,clock=time,knowledge=snapshots,history=history,
                end_knowledge={k:sorted(v) for k,v in knowledge.items()},
                final_states=conditions,questions={k:dict(value=v,opened=opened[k],**closed[k]) for k,v in qs.items()})


def frame_at(t,fps):
    return math.ceil(t*fps-1.e-7)


def _line_range(x):
    q=x['timing']
    return q['start'],q['end']


def _same_words(x,y):
    return ' '.join(x.split())==' '.join(y.split())


def bind(src,project,cast,worlds,treat,dialogue):
    """Compile real frame bindings and check declared exposure against playback."""
    from . import speech
    st=inspect_story(src)
    fps=project['fps']
    shots={s['id']:s for s in treat['shots']}
    clips=treat.get('audio',[])
    start,duration=speech.offsets(treat,fps)
    ns={k:round(s['duration']*fps) for k,s in shots.items()}
    dialogue={x['id']:x for x in (dialogue or {}).get('lines',[])}
    expected=list(shots)
    mapping={}
    sequence=[]
    for s in st['scenes'].values():
        w=s['world']
        if w not in worlds:fail('SCENE_WORLD',s['id'],f'rendered world {w} is not defined')
        if not set(s['cast'])<=cast.keys():
            fail('SCENE_CAST',s['id'],'scene participants must be in the episode cast (even offscreen characters)')
        if not s.get('shots'):fail('SHOT_BINDING',s['id'],'assign shot IDs after drafting')
        for i,k in enumerate(s['shots']):
            if k not in shots or k in mapping:fail('SHOT_BINDING',s['id'],f'{k} must bind exactly once to an existing shot')
            shot=shots[k]
            if shot['world']!=w:
                fail('SHOT_WORLD',k,f'authored world {w} differs from actual {shot["world"]}')
            if not {a['id'] for a in shot['actors']}<=set(s['cast']):
                fail('SHOT_CAST',k,'on-screen actors must exist in this scene cast')
            if i==0 and s.get('entry_cut') and s['entry_cut']!=shot.get('cut','hard'):
                fail('SHOT_TRANSITION',k,'declared entry cut does not match the treatment')
            mapping[k]=s['id'];sequence.append(k)
    if sequence!=expected:
        fail('EDIT_ORDER','scenes','scene shot bindings must cover the actual edit exactly once and in order')
    bframes={}; evidence=[]; warnings=[]
    previous=-1; q_shots=set()
    for k in st['order']:
        b=st['beats'][k]; e=b.get('evidence')
        if not e:fail('EVIDENCE_REQUIRED',k,'bind this beat to a visible proof frame in its scene')
        sk=e['shot']; s=shots.get(sk)
        if not s or mapping.get(sk)!=st['where'][k]['id'] or s['type']=='black':
            fail('EVIDENCE_SHOT',k,'beat proof must bind a visible shot in its actual scene')
        idx=round(e['time']*fps)
        hold=e.get('hold',0.)
        if idx<0 or idx>=ns[sk] or idx/fps+hold>=ns[sk]/fps+1.e-7:
            fail('EVIDENCE_TIME',k,'sample and hold must fit the exported frame interval')
        absolute=round(start[sk]*fps)+idx
        if absolute<previous:fail('EVIDENCE_ORDER',k,'proof frames must follow the actual edit, independently of story time')
        previous=absolute
        target=e['target']
        props={o['id']:o for o in worlds[s['world']].get('objects',[])}
        ids={p['id'] for p in s['actors']}
        if (target['kind']=='actor' and (target['id'] not in ids or s.get('pov',{}).get('observer')==target['id'])
            or target['kind']=='prop' and target['id'] not in props
            or target['kind']=='world' and target['id']!=s['world']):
            fail('EVIDENCE_TARGET',k,'target must be present in the rendered shot, not the hidden POV observer')
        if 'part' in target and (target['kind']!='prop' or props[target['id']]['kind']!='authored' or
            target['part'] not in {p['id'] for p in props[target['id']]['parts']}):
            fail('EVIDENCE_TARGET',k,'part must reference rendered geometry on an authored prop')
        if 'activity' in target and target['kind']!='actor':
            fail('EVIDENCE_TARGET',k,'only actor evidence can require an active pose')
        audio=b.get('sound_binding')
        if b['channel']=='sound' and not audio:
            fail('SOUND_BINDING',k,'a sound-led reveal needs a linked local audio cue (or set a visible/silent rehearsal channel)')
        if audio:
            i=audio['cue']
            if i>=len(clips) or clips[i]['role']!=audio['role']:
                fail('SOUND_BINDING',k,'sound must link to the specified non-voice row in treatment audio')
            clip=clips[i]
            q=absolute/fps
            if not clip['start']<=q<clip['start']+clip.get('duration',duration-clip['start'])-1.e-7:
                fail('SOUND_TIMING',k,'visual evidence must coincide with the scheduled imported sound')
        e=dict(e,time=idx/fps)
        stage='hook' if b.get('opens') else 'payoff' if b.get('closes') else 'change'
        mode=next((x['channel'] for x in st['cues'].values() if x['beat']==k),'silent')
        camera=s.get('direction',{}); subject=camera.get('target')
        bframes[k]=dict(shot=sk,frame=absolute,sample=idx/fps,scene=mapping[sk],
                        story_seconds=st['clock'][k],sound_binding=audio,camera=dict(engine='direction' if camera else 'pov' if 'pov' in s
                          else 'optical_zoom' if 'zoom' in s else 'camera_keys',
                          target=subject or s.get('zoom',{}).get('target'),movement=camera.get('movement'),
                          angle=camera.get('angle'),emotional_context=st['where'][k]['emotion']))
        if b.get('director_note') and subject and target['kind']!='world' and subject['id']!=target['id']:
            warnings.append(warn('CAMERA_OTHER_TARGET',sk,k,'The visible clue and camera target differ; check whether the reaction intentionally takes priority.'))
        if b.get('opens'):q_shots.add(sk)
        evidence.append(dict(id=k,stage=stage,intent=b['action'],change=b['change'],because=b['because'],
                             line=dict(mode=mode),evidence=e))

    schedules=[]; used={}; by_id={}
    for x in st['cues'].values():
        ident=x['id'];where=st['where'][x['beat']];q=x.get('timing')
        play=x.get('playback')
        if x['display']=='written_only':
            if q or play:fail('WRITTEN_ONLY',ident,'non-performed script lines cannot claim an on-screen cue or audio binding')
            continue
        if not q or not play:
            fail('CUE_BINDING',ident,'give performed/captioned lines a shot time and explicit timing_only or external_vo playback')
        sk=q['shot']; end_shot=q.get('end_shot',sk); end_clip=shots.get(end_shot)
        if mapping.get(sk)!=where['id'] or shots[sk]['type']=='black':
            fail('CUE_SCENE',ident,'start the line in a visible shot in its own scene')
        if not end_clip or expected.index(end_shot)<expected.index(sk) or ('end_shot' in q and end_shot==sk):
            fail('CUE_END_SHOT',ident,'end_shot must be a specific later shot, or omit it for ordinary single-shot timing')
        a,b=_line_range(x)
        aidx,bidx=frame_at(a,fps),frame_at(b,fps)
        aabs,babs=round(start[sk]*fps)+aidx,round(start[end_shot]*fps)+bidx
        if not (0<=a<ns[sk]/fps-1.e-7 and 0<b<=ns[end_shot]/fps+1.e-7 and
                aidx<ns[sk] and babs-aabs>=3 and (end_shot==sk or bidx>0)):
            fail('CUE_TIME',ident,'line needs at least three frames in its actual edit interval; start and end are local to their shots')
        slices=[]
        for visited in expected[expected.index(sk):expected.index(end_shot)+1]:
            base=round(start[visited]*fps)
            lo,hi=max(aabs,base),min(babs,base+ns[visited])
            if lo<hi:slices.append((visited,lo-base,hi-base,lo,hi))
        if end_shot!=sk and play['kind']!='external_vo':
            fail('CUE_CROSSCUT_RECORDING',ident,'a performed line spanning cuts needs one real external recording row')
        # When a line carries a new fact, never show or speak that fact before the
        # declared evidence cut. Authors can schedule proof at the start of a line.
        for f in x.get('asserts',[]):
            r=st['release'][f]
            if r and bframes[r]['frame']>aabs:
                fail('REVEAL_BEFORE_IMAGE',ident,f'{f} leaks before its declared frame at {bframes[r]["frame"]/fps:.2f} s')
        proof=bframes[x['beat']]['frame']
        if st['beats'][x['beat']]['channel']==x['channel'] and (aabs>proof+max(1,round(.7*fps)) or babs<proof-max(1,round(.7*fps))):
            warnings.append(warn('LINE_EVIDENCE_GAP',sk,ident,'Line and intended visual proof are separated; inspect whether that delay is motivated.'))
        cindex=None; caption_spans=[]
        if x['display']=='caption':
            for visited,lo,hi,absolute_a,absolute_b in slices:
                match=[i for i,c in enumerate(shots[visited].get('captions',[])) if _same_words(c['text'],x['text'])
                       and (frame_at(c['start'],fps),frame_at(c['end'],fps))==(lo,hi)]
                if len(match)!=1 or (visited,match[0]) in used:
                    fail('CAPTION_CONFLICT',ident,f'write one exact matching caption slice in {visited}, covering only that shot’s share of this cue')
                j=match[0]
                if end_shot!=sk and shots[visited]['captions'][j].get('words'):
                    fail('CAPTION_CROSSCUT_WORDS',ident,'use plain held text for this cross-cut line; word highlighting cannot restart at each cut')
                used[(visited,j)]=ident
                caption_spans.append(dict(shot=visited,index=j,first_frame=absolute_a,end_frame_exclusive=absolute_b))
                if cindex is None:cindex=j
        audio=play.get('audio_cue'); manual=play.get('viseme_line')
        outside=play['kind']=='external_vo'
        if outside:
            if audio is None or audio>=len(clips) or clips[audio]['role']!='vo':
                fail('VO_BINDING',ident,'reference a real local audio row with role vo')
            clip=clips[audio]; earliest=clip['start']; latest=earliest+clip.get('duration',duration-earliest)
            if start[sk]+a<earliest-1.e-7 or start[end_shot]+b>latest+1.e-7:
                fail('VO_TIMING',ident,'line must sit inside the imported VO clip after trims and episode placement')
        elif audio is not None:
            fail('VO_BINDING',ident,'timing_only never takes an audio file')
        if manual:
            if end_shot!=sk:
                fail('VISEME_CROSSCUT',ident,'a bridge cue cannot reuse one shot-local viseme row; use an offscreen/narrator bridge or split spoken performance as needed')
            row=dialogue.get(manual)
            if not row or x['channel']!='dialogue' or row['speaker']!=x['speaker'] or row['shot']!=sk or not _same_words(row['text'],x['text']) or (
                frame_at(row['start'],fps),frame_at(row['end'],fps))!=(aidx,bidx):
                fail('VISEME_CONFLICT',ident,'supply an exact matching spoken line in dialogue.json for the same actor and frames')
            if row['source']!=play['kind'] or outside and row.get('audio_cue')!=audio:
                fail('VISEME_CONFLICT',ident,'mouth and screenplay must reference the same external take or silent timing mode')
        d=x['delivery']; words=len(WORD.findall(x['text']))
        rate=words/((babs-aabs)/fps); lo,hi=PACE[d['pace']]
        if rate>hi+.3 and words>=4:
            warnings.append(warn('READ_ALOUD_PACE',sk,ident,f'About {rate:.1f} words/s under this duration. Read aloud or retime; this is only a speech estimate.'))
        if not outside and x['display']=='audio_only':
            warnings.append(warn('NO_AUDIO_PLANNED',sk,ident,'This rehearsal is silent at this line; do not rely on it for the finished story.'))
        row=dict(id=ident,scene=where['id'],shot=sk,channel=x['channel'],speaker=x['speaker'],beat=x['beat'],
                 text=x['text'],first_frame=aabs,end_frame_exclusive=babs,display=x['display'],
                 seconds=[round(aabs/fps,4),round(babs/fps,4)],playback=play['kind'],
                 caption_index=cindex,audio_cue=audio,viseme_line=manual)
        row['shot_spans']=[dict(shot=sk,first_frame=lo,end_frame_exclusive=hi) for sk,_,_,lo,hi in slices]
        row['caption_spans']=caption_spans
        if end_shot!=sk:row['end_shot']=end_shot
        schedules.append(row);by_id[ident]=row
    for i,(key,sk) in enumerate(enumerate(expected)):
        s=shots[sk]
        for j,caption in enumerate(s.get('captions',[])):
            if (sk,j) in used:continue
            same=[x['id'] for x in st['cues'].values() if not x['display']=='written_only' and _same_words(x['text'],caption['text'])]
            if same:
                fail('DUPLICATED_CAPTION',sk,'this caption repeats scheduled spoken text outside its checked cue: '+', '.join(same))
    schedules.sort(key=lambda row:(row['first_frame'],row['id']))
    active=[]
    for x in schedules:
        a,b=x['first_frame'],x['end_frame_exclusive']; ident=x['id']; orig=st['cues'][ident]
        active=[y for y in active if y['end_frame_exclusive']>a]
        for other in active:
            if orig.get('explicit_crosstalk')!=other['id'] or orig['speaker']==other['speaker']:
                fail('CUE_OVERLAP',ident,f'{other["id"]} and {ident}: overlap needs two speakers explicitly agreeing in the script')
            if x['display']==other['display']=='caption':
                fail('CUE_OVERLAP',ident,'only one displayed caption cue can own a frame; author a deliberate caption plan')
            if x['playback']==other['playback']=='external_vo' and x['audio_cue']==other['audio_cue']:
                fail('CUE_OVERLAP',ident,'record and place intentionally overlapping lines as separate VO clips')
        pair=orig.get('explicit_crosstalk')
        if pair and (pair not in by_id or not overlaps(x,by_id[pair])):
            fail('CUE_OVERLAP',ident,'explicit overlap must match the actual edited overlap')
        interrupted=orig['delivery'].get('interrupts')
        if interrupted and (interrupted not in by_id or by_id[interrupted]['speaker']==x['speaker'] or
             not by_id[interrupted]['first_frame']<a<=by_id[interrupted]['end_frame_exclusive']+round(.30*fps)):
            fail('INTERRUPTION_TIMING',ident,'interruption must start while the other speaker is talking or within .30 s')
        active.append(x)
        for dkey,offset in [('pause_before',-1),('pause_after',1)]:
            pause=orig['delivery'].get(dkey,0.)
            if not pause:continue
            point=a if offset<0 else b
            window=sorted([point,point+offset*round(pause*fps)])
            if any(y['speaker']==x['speaker'] and y['id']!=ident and y['first_frame']<window[1]
                   and y['end_frame_exclusive']>window[0] for y in schedules):
                warnings.append(warn('BREATHING_ROOM',x['shot'],ident,'Planned pause overlaps this same speaker’s other line; retime or intentionally revise the note.'))
    for k,b in st['beats'].items():
        if b['channel'] in ('dialogue','narration') and not any(c['channel']==b['channel'] and c['beat']==k for c in schedules):
            fail('MISSING_CHANNEL',k,'this beat depends on a voice; add a real timed line or choose a visible/silent channel')
    target=src['brief']['duration_s']
    if abs(target-duration)>max(2.,target*.14):
        warnings.append(warn('TARGET_DURATION',expected[-1],'brief',f'Assembled edit is {duration:.1f} s against {target:.1f} s; cut a repetition, restore a needed reaction, or update the brief.'))
    if q_shots and min(bframes[k]['frame'] for k,b in st['beats'].items() if b.get('opens'))>3*fps and src['brief']['hook'] not in ('foreshadow','emotion'):
        warnings.append(warn('OPENING_PATIENCE',expected[0],'brief','The question opens after 3 s; confirm the opening image/sound still earns attention. Not a fixed cut rule.'))
    if treat.get('continuity',{}).get('sounds'):
        from .cut_sound import audit
        st['cut_sound']=audit(treat,fps,worlds,cast,st,bframes,schedules)
    return st,dict(beats=evidence,tags=src['brief']['tags']),bframes,schedules,warnings,duration


def warn(code,shot,ident,text):
    return dict(code=code,shot=shot,message=f'{ident}: {text}')


def overlaps(a,b):
    return max(a['first_frame'],b['first_frame'])<min(a['end_frame_exclusive'],b['end_frame_exclusive'])


def union_seconds(schedule,fps):
    cover=0; end=0
    for s in schedule:
        a,b=s['first_frame'],s['end_frame_exclusive']
        cover+=max(0,b-max(a,end));end=max(end,b)
    return round(cover/fps,4)


def report(src, st, clock=None, schedule=None, warns=None, seconds=None, fps=None):
    answer={
        'scope':'Deterministic authored-data/shot checks only; creative quality, original voices and semantics need human review.',
        'status':'picture_bound' if clock is not None else 'draft_only',
        'brief':src['brief'],'creative_options':advise(src['brief'],seconds),'questions':st['questions'],
        'scenes':[dict(id=s['id'],world=s['world'],objective=s['objective'],screen_shots=s.get('shots',[]),
                       opening_story_seconds=s['clock'],emotion=s['emotion']) for s in src['scenes']],
        'story_time':[dict(beat=k,seconds=t,scene=st['where'][k]['id'],caused_by=st['beats'][k]['because'])
                      for k,t in sorted(st['clock'].items(),key=lambda item:item[1])],
        'screen_order':st['order'],'discoveries':st['release'],'continuity_changes':st['history'],
        'end_states':st['final_states'],'end_character_knowledge':st['end_knowledge'],
        'knowledge_events':[dict(beat=k,story_seconds=t,**e) for k,t in sorted(st['clock'].items(),key=lambda row:row[1])
                            for e in st['beats'][k].get('learn',[])],
        'manual_review':list(QUALITATIVE),
    }
    if clock is not None:
        spoken=union_seconds(schedule,fps)
        answer.update(beat_bindings=clock,line_schedule=schedule,
            runtime=dict(seconds=seconds,planned_line_seconds=spoken,external_vo_seconds=union_seconds(
                [x for x in schedule if x['playback']=='external_vo'],fps),
                remaining_picture_seconds=round(seconds-spoken,4),fps=fps,
                note='Counts cue coverage of the edit, not speech detection. Other time includes visual action, holds, SFX and silence.'),
            warnings=warns)
        if st.get('cut_sound'):answer['cut_sound']=st['cut_sound']
    return answer


def save(ep,src,receipt):
    from .model import write
    write(ep/PREVIEW,receipt)
    folder=ep/'build'
    schedule={x['id']:x for x in receipt.get('line_schedule',[])}
    cues=src['cues']
    ordered=sorted(cues,key=lambda x:(schedule.get(x['id'],{}).get('first_frame',math.inf),
                    receipt['screen_order'].index(x['beat'])))
    for channel in ('narration','dialogue'):
        lines=[x['text'].strip() for x in ordered if x['channel']==channel and x['display']!='written_only']
        filenames=('narration-clean.txt','narasi-bersih.txt') if channel=='narration' else ('dialogue-clean.txt','dialog-bersih.txt')
        for filename in filenames:
            (folder/filename).write_text('\n\n'.join(lines)+('\n' if lines else ''),encoding='utf-8')
    content=['# Performance notes','These are direction notes; do not read them as dialogue.', '']
    for x in ordered:
        s=schedule.get(x['id'],{})
        readable=' (script only)' if not s else f" · {s['seconds'][0]:.2f}–{s['seconds'][1]:.2f} s · {s['shot']} / {s['playback']}"
        content+=[f"## {x['id']} · {x['speaker']} · {x['channel']}{readable}",
                  f"Text: {x['text']}",'']
        for k,v in x['delivery'].items():content.append(f"- {k}: {v}")
        content.append('')
    (folder/'performance.md').write_text('\n'.join(content)+'\n',encoding='utf-8')
    cast_folder=folder/'dialogue-by-speaker';cast_folder.mkdir(exist_ok=True)
    current={}
    for x in ordered:
        if x['channel']=='dialogue' and x['display']!='written_only':
            current.setdefault(x['speaker'],[]).append(x['text'].strip())
    index={}
    for who,lines in current.items():
        path=cast_folder/(who+'.txt')
        path.write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
        index[who]=str(path.relative_to(ep))
    write(folder/'speaker-export.json',dict(source_hash=receipt.get('source_hash'),
          script_sha256=receipt.get('script_sha256'),current=index,
          note='Only current paths are listed; these files contain clean text, not generated audio.'))
