"""Cinematic script review, backed by authored information and real edit bindings."""
from collections import Counter, defaultdict
import hashlib
import json
import unicodedata
from . import screenplay, ghost_stage, first_experience, causality, living, opening, scene_start, temporal_edit

CONTROL = 'narrative.json'
REVIEW = 'script-review.json'
REPORT = 'build/narrative.json'
APPROVAL = 'build/script-approval.json'
RULES = {
    'hook': 'Check that the routine opening lets us experience the place before the introduction. If using a cold open or POV instead, name the reason and check the actual orienting image. Does the cut pay back its promises?',
    'coherence': 'Retell the chain of choices, costs and consequences without needing narration to fill a gap.',
    'dialogue': 'Read the clean lines aloud in order. Check distinct registers, hesitation, interruptions and subtext. Rewrite stilted lines.',
    'character': 'What does each character want in this moment? Would that particular person say or do this to this listener?',
    'vo': 'Read with picture and sound from the hook to the ending. If a companion voice was chosen, check what it contributes at an evolving choice, a turn, a handoff and the ending, and why it leaves and returns. Context, lived experience and connection are not filler. Dialogue or silence can lead as long as they need. Keep the first real cue and reaction clear; revise spoilers and recaps, not useful voice merely to reduce speaking time.',
    'emotion': 'Name the scene’s before and after. Leave room to see the person react, not only to hear new information.',
    'tension': 'Check uncertainty, conflict or the deliberate absence of suspense; no generic jumps or empty cliffhangers.',
    'reveal': 'Separate audience, POV and character knowledge. Justify early reveals, withheld facts, reverse cuts and flashback entrances.',
    'visual': 'For each scene name what is already happening in the first visible picture and what changes; verify action, reaction, setting or evidence. Remove generic B-roll.',
    'transitions': 'Describe why the scene hands off here; orient time and place, including deliberate nonlinear transitions. Check that substantial skipped time has a visible landing and carries a consequence.',
    'payoff': 'Point to an earlier clue or choice that earns the outcome. For ambiguity specify what is actually answered.',
    'ending': 'Identify a final observable consequence or image that changes the opening’s meaning.',
    'culture': 'A person familiar with the language/place checks conversational register, terms, behavior and context; mark uncertainty instead of inventing it.',
}
LEAD = dict(visual='image', environment='environment', action='body', reaction='body',
            dialogue='dialogue', offscreen_dialogue='dialogue', silence='silence', sound='sound', narration='narration')
VO = {'context','memory','experience','interiority','reflection','transition','unseen_information'}


def exists(ep, name):
    p=ep/name
    return p.exists() or p.is_symlink()


def enabled(ep, project):
    return project.get('script_gate')=='cinematic' or project.get('script_causality',False) or project.get('living_scene',False) or project.get('opening_gate',False) or project.get('scene_start_gate',False) or exists(ep,CONTROL) or exists(ep,REVIEW)


def read(ep, name, required=True):
    from .model import private_file,validate
    if not required and not exists(ep,name):
        return None
    src=private_file(ep,name)
    v=json.loads(src.read_text(encoding='utf-8'),
                 parse_constant=lambda k: (_ for _ in ()).throw(ValueError(f'{name}: disallow {k}')))
    validate(name.removesuffix('.json'),v)
    return v


def digest(ep, filenames):
    from .model import private_file
    h=hashlib.sha256()
    for name in filenames:
        h.update(name.encode()+b'\0'+private_file(ep,name).read_bytes()+b'\0')
    return h.hexdigest()


def norm(s):
    """Exact Unicode phrase comparison, not an inference of meaning or locale."""
    return ''.join(ch for ch in unicodedata.normalize('NFKC',s.casefold()) if ch.isalnum())


def analyze(ep, src, editorial, data, bound=None, *, causal_required=False, living_required=False, opening_required=False, scene_start_required=False):
    st=editorial
    issues=[]
    def problem(code, who, why, repair, severity='blocker'):
        issues.append(dict(code=code,id=who,reason=why,revision=repair,severity=severity))
    performed={k:x for k,x in st['cues'].items() if x['display']!='written_only'}
    performed_by_beat=defaultdict(list)
    for x in performed.values():performed_by_beat[x['beat']].append(x)
    def table(rows, name, expected, key='id'):
        out={}
        for row in rows:
            r=row[key]
            if r in out:
                problem('DUPLICATE_DECLARATION',r,f'Duplicate {name} declaration.','Merge this row; keep one authored source of truth.')
            out[r]=row
        missing=set(expected)-out.keys(); extra=out.keys()-set(expected)
        for k in sorted(missing):problem('MISSING_DECLARATION',k,f'Missing {name} declaration.','Author the missing row; do not infer it from a shot label.')
        for k in sorted(extra):problem('UNKNOWN_DECLARATION',k,f'Not present in the {name} source.', 'Fix the reference or delete the orphan declaration.')
        return {k:v for k,v in out.items() if k in expected}
    scenes=table(data['scenes'],'scene',st['scenes'])
    beats=table(data['beats'],'beat',st['beats'])
    lines=table(data['lines'],'performed cue',performed)
    voices=table(data['voices'],'performing speaker',{x['speaker'] for x in performed.values()},'speaker')
    guards={}
    for g in data.get('guards',()):
        key=g['fact']
        if key in guards:
            problem('DUPLICATE_EMBARGO',key,'Fact has more than one exposure rule.','Write one deliberate exposure rule for this fact.')
        guards[key]=g
    order={k:i for i,k in enumerate(st['order'])}
    releases=st['release']
    def when(f):
        v=releases.get(f)
        return -1 if f in releases and v is None else order.get(v,float('inf'))
    previous=None
    for k,s in scenes.items():
        orig=st['scenes'][k]
        goals=[v['actor'] for v in s['wants']]
        if len(goals)!=len(set(goals)) or set(goals)!=set(orig['cast']):
            problem('SCENE_WANTS',k,'Every cast participant needs exactly one scene want.','Write an active want for each participant (even a refusal or deliberate absence of agency) or fix the cast.')
        per=s['perspective']
        if (per['mode'] in ('limited','subjective') and per.get('actor') not in orig['cast']
            or per['mode'] not in ('limited','subjective') and 'actor' in per):
            problem('POV_OWNER',k,'Limited/subjective point of view needs one registered scene participant; other modes should not claim one viewpoint actor.','Pick the scene perspective, then name that actor or remove the actor field.')
        if norm(s['turn']['after'])==norm(s['turn']['before']):
            problem('NO_SCENE_CHANGE',k,'Before and after are identical in this scene.','Combine scenes or specify a real change in information, relationship, stakes, or feeling.')
        for f in s.get('withholds',()):
            if f not in st['facts'] or when(f)<=order[orig['beats'][-1]['id']]:
                problem('WITHHOLD_CONFLICT',k,f'Fact {f} is unknown or already released by the end of the scene.','Choose a registered unreleased fact, or show this as an intentional reveal in the ledger.')
    for k in st['order']:
        row=beats.get(k); raw=st['beats'][k]; curr=st['clock'][k]
        scene=st['where'][k]['id']
        if previous and curr<previous[1] and not scenes.get(scene,{}).get('timeline_bridge'):
            problem('NONLINEAR_ORIENTATION',k,'Screen order moves back in story time without an authored orientation.','Describe the image, transition, or cue that tells viewers why and when the flashback or cold-open return happens.')
        previous=k,curr
        if row is None:continue
        if raw['channel']!=LEAD[row['lead']]:
            problem('CHANNEL_MISMATCH',k,f"Screenplay uses {raw['channel']} but direction uses {row['lead']}.",'Choose the channel actually carrying the beat, and align both records.')
        said=performed_by_beat[k]
        picture=set(row.get('picture_facts',()))
        sound=set(row.get('sound_facts',()))
        if sound and (row['lead']!='sound' or raw.get('sound_binding',{}).get('role')!='fx'):
            problem('SOUND_FACT_SOURCE',k,'A heard fact needs a dedicated sound-led FX cue.',
                    'Bind the actual sound; record only what it makes certain, not who you guess made it.')
            sound.clear()
        for f in sorted(picture|sound|set(row.get('hints',()))):
            if f not in st['facts']:
                problem('UNKNOWN_EXPOSURE',k,f'Unregistered fact {f}.','Use the fact registry before authoring what can be seen or inferred.')
        for f in sorted(picture):
            if f in st['facts'] and when(f)>order[k]:
                problem('PICTURE_REVEALS_EARLY',k,f'The picture discloses {f} before the planned reveal.', 'Keep only a suggestive clue, move the reveal with a reason, or change the shot.')
        for f in sorted((picture|sound)&set(row.get('hints',()))):
            problem('HINT_IS_REVEAL',k,f'{f} is marked as both certain and only hinted.','Separate what is shown or heard from what the audience may infer.')
        for f in sorted(sound):
            if f in st['facts'] and when(f)>order[k]:
                problem('SOUND_REVEALS_EARLY',k,f'The sound discloses {f} before the planned reveal.',
                        'Move the fact and its source together or keep the sound ambiguous.')
        conveyed=picture|sound|{f for c in said for f in c.get('asserts',())}
        for f in sorted(set(raw.get('reveal',()))-conveyed):
            problem('REVEAL_HAS_NO_CHANNEL',k,f'{f} has no declared picture or performed line conveying it.','Name what this picture, dedicated FX, or character line actually conveys, or postpone disclosure.')
        if row['lead'] in ('dialogue','offscreen_dialogue','narration'):
            target={'dialogue':'onscreen','offscreen_dialogue':'offscreen','narration':'narrator'}[row['lead']]
            if not any((lines.get(x['id'],{}).get('placement')==target or
                    target=='offscreen' and lines.get(x['id'],{}).get('placement')=='bridged' or
                    target in ('onscreen','offscreen') and lines.get(x['id'],{}).get('placement')=='over_cut') for x in said):
                problem('VOICE_LEAD_MISSING',k,f'{row["lead"]} leads without a performed {target} cue.','Write and time a cue with the right placement, or give the moment to the visual/sound.')
        if row['lead']=='silence' and any(said):
            problem('SILENCE_HAS_DIALOGUE',k,'This supposedly silent beat has a performed line assigned.','Move the line to the previous/next beat; preserve the reaction.')
    neighbors={k:st['order'][max(0,i-1):i+2] for k,i in order.items()}
    details=[]
    for k,row in lines.items():
        x=performed[k]; b=x['beat']; channel=x['channel']; c=row['placement']
        narrator=channel=='narration'
        if narrator!=(c=='narrator') or narrator!=(row['purpose'] in VO):
            problem('VOICE_FUNCTION',k,'Narrator status, placement and intended contribution disagree.','Give narrator only context/memory/experience/interiority/reflection/transition/unseen information; use a character function for other spoken cues.')
        for p in row.get('pronunciation',[]):
            if norm(p['word']) not in norm(x['text']):
                problem('PRONUNCIATION_NOT_IN_LINE',k,f"{p['word']} is not in spoken words.", 'Refer to an actual term in this line; keep the guide outside the text.')
        if c=='offscreen' and x.get('playback',{}).get('viseme_line'):
            problem('OFFSCREEN_MOUTH',k,'The same cue animates an offscreen mouth.','Remove that viseme binding or change placement to onscreen in the correct shot.')
        if narrator:
            phrases=[(z,norm(s)) for z in neighbors[b] for s in (
                st['beats'][z]['action'],st['beats'][z].get('evidence',{}).get('must_read',''))]
            exact=sorted({z for z,p in phrases if len(p)>=16 and p==norm(x['text'])})
            shown=sorted(set(x.get('asserts',())) & {
                f for z in neighbors[b] for f in beats.get(z,{}).get('picture_facts',())})
            details.append(dict(cue=k,scene=st['where'][b]['id'],purpose=row['purpose'],adds=row['adds'],
                                duplicate_visible_action=exact,same_picture_facts=shown,explicit_exception=row.get('repeat_reason')))
            if exact:
                problem('VO_RESTATES_PICTURE',k,'Exact wording repeats authored visual evidence at '+', '.join(exact)+'.','Remove the VO, or rewrite it to add a different memory, feeling, time relation or information the shot cannot supply.')
            elif shown and not row.get('repeat_reason'):
                problem('VO_OVERLAPS_PICTURE_FACT',k,'Narration and neighboring picture tell the same registered fact: '+', '.join(shown)+'.','Remove the overlap, or explain the different inference/perspective the line actually brings.')

    guard_hints={}
    for f,g in guards.items():
        gwhen=when(f)
        if f not in st['facts'] or gwhen==float('inf') and g['when']=='early':
            problem('GUARD_FACT',f,'Early exposure must refer to a fact intentionally released in the screenplay.','Register the fact and reveal, or choose hold_to_reveal.')
            continue
        if g['when']=='hold_to_reveal' and gwhen<0:
            problem('PREKNOWN_EMBARGO',f,'The fact is already known to the audience at the start.','Change the initial audience setting or author an early-reveal reason.')
        hints={}
        for hint in g.get('hints',[]):
            k=hint['beat']
            if k not in beats or f not in beats[k].get('hints',()) or when(f)<=order[k] or k in hints:
                problem('ILLEGAL_HINT',k,f'An early glimpse of {f} needs a unique, earlier beat with a declared ambiguous clue.','Name the hint, retain what is unknown, and supply an explicit reason.')
            else:
                hints[k]=hint['reason']
        guard_hints[f]=hints

    pacing=None
    if bound:
        project,cast,worlds,treat,bframes,schedule=bound
        fps=project['fps']; shots={s['id']:s for s in treat['shots']}
        starts={s['id']:n for s,n in _shot_clock(treat,fps)}
        from .coverage import speaker_face
        from .world import World
        voice_worlds={}
        for s in schedule:
            k=s['id'];decl=lines.get(k,{})
            appearance=[]
            for span in s.get('shot_spans',[s]):
                shot=shots[span['shot']]
                onscreen=visible_actor(shot,s['speaker'])
                actor_stage=next((a.get('apparition') for a in shot['actors'] if a['id']==s['speaker']),None)
                if onscreen and actor_stage:
                    at=starts[shot['id']]
                    onscreen=(span['end_frame_exclusive']>at+ghost_stage.frame(actor_stage['start'],fps)
                              and span['first_frame']<at+ghost_stage.frame(actor_stage['end'],fps))
                if onscreen and not actor_stage and ('coverage' in shot or decl.get('placement')=='over_cut'):
                    wid=shot['world']
                    if wid not in voice_worlds:voice_worlds[wid]=World(worlds[wid])
                    onscreen=speaker_face(voice_worlds[wid],shot,cast,s['speaker'],
                                         span['first_frame'],span['end_frame_exclusive'],starts[shot['id']],fps)
                appearance.append(onscreen)
            if decl.get('placement')=='over_cut' and (
                    s['channel']!='dialogue' or s['playback']!='external_vo' or len(appearance)<2 or not any(appearance) or all(appearance)):
                problem('OVER_CUT_SPEAKER_STAGING',k,'This line needs one external take spanning a visible speaking face and at least one listener/insert view.',
                        'Use timing.end_shot on the same actual cue and keep the subject separate from its speaker; if the source is never seen, use offscreen.')
            if decl.get('placement')=='bridged' and (
                    len(appearance)<2 or appearance[0] or not any(appearance[1:]) or s['channel']!='dialogue'):
                problem('BRIDGED_SPEAKER_STAGING',k,'This bridged voice does not go from an unseen speaker to a later staged source.',
                        'Use a genuine shot-spanning external cue; begin on the listener, then stage the actual speaker in a later picture.')
            if s['playback']=='timing_only' and s['display']=='audio_only':
                problem('VOICE_NOT_PRESENT',k,'An audio-only line has no external recording in the real schedule.',
                        'In a visible caption rehearsal use caption mode; for the spoken cut import and bind the actual recording.')
            if decl.get('placement')=='offscreen' and any(appearance):
                problem('OFFSCREEN_SPEAKER_VISIBLE',k,'The speaker is staged visibly in this shot, not offscreen.','Keep the listening face; remove the speaker from the visible cast or declare the existing presence.')
            if decl.get('placement')=='onscreen' and not all(appearance):
                problem('ONSCREEN_SPEAKER_ABSENT',k,'Declared onscreen speaker is not present in the visible cast.','Stage the speaker or declare intentional offscreen speech.')
        for k,row in beats.items():
            if row['lead']!='silence':continue
            a=bframes[k]['frame']
            hold=st['beats'][k]['evidence'].get('hold',0)
            if round(hold*fps)<3:
                problem('SILENCE_NO_HOLD',k,'A planned quiet beat has no readable authored hold.','Give the image a deliberate time without the next line; a cutaway is not a pause.')
            b=a+max(1,round(hold*fps))
            if any(s['first_frame']<b and s['end_frame_exclusive']>a for s in schedule):
                problem('SILENCE_OVERLAP',k,'Another performed line fills the held silence.','Move the cue or revise the staging; no new pause duration is invented.')
        for f,g in guards.items():
            if g['when']!='hold_to_reveal' or f not in st['facts'] or f not in guard_hints:continue
            t=g['target']; release=releases.get(f)
            first=bframes[release]['frame'] if release else float('inf')
            allowed={bframes[k]['shot'] for k in guard_hints[f]}
            if t['kind']=='actor' and t['id'] not in cast or t['kind']=='prop' and not any(
                    t['id']==o['id'] for w in worlds.values() for o in w.get('objects',())):
                problem('EMBARGO_TARGET',f,f"{t['id']} is not an authored target.",'Reference a valid participant or prop that can be checked in the actual treatment.')
            for shot in shots.values():
                a=starts[shot['id']]
                if a>=first or shot['id'] in allowed:continue
                if t['kind']=='actor':
                    seen=visible_actor(shot,t['id'])
                    actor_stage=next((v.get('apparition') for v in shot['actors'] if v['id']==t['id']),None)
                    if seen and actor_stage:
                        seen=a+ghost_stage.disclosure_frame(actor_stage,fps)<first
                else:
                    seen=shot.get('focus')==t['id'] or any(
                        raw['evidence']['shot']==shot['id'] and raw['evidence']['target']['kind']=='prop'
                        and raw['evidence']['target']['id']==t['id'] for raw in st['beats'].values())
                if seen:
                    problem('GUARDED_TARGET_STAGED_EARLY',shot['id'],f"{t['id']} is staged before the reveal frame for {f}.",
                            'Hide from the staging, move the evidence to first exposure, or explicitly author the glimpse as an ambiguous hint.')
        total=sum(round(s['duration']*fps) for s in shots.values())/fps
        vox=[s for s in schedule if s['channel']=='narration']
        dialog=[s for s in schedule if s['channel']=='dialogue']
        pacing=dict(seconds=round(total,4),planned_narration_seconds=screenplay.union_seconds(vox,fps),
                    planned_dialogue_seconds=screenplay.union_seconds(dialog,fps),
                    no_narrator_scenes=[k for k in st['scenes'] if not any(r['scene']==k for r in vox)],
                    longest_unspoken_seconds=max_voice_gap(schedule,round(total*fps))/fps,
                    note='Authored intervals, not measured speech or a pacing score. Silence means no scheduled voice, not no ambient sound.')
    else:
        # Counts are descriptive: no forced percentage of VO/wide/silence.
        pacing=None
    knowledge=[]; audience=set()
    for f in st['facts']:
        if when(f)<0:audience.add(f)
    for k in st['order']:
        raw=st['beats'][k]; rr=beats.get(k,{})
        prior=set(audience)
        audience.update(raw.get('reveal',()))
        knowledge.append(dict(beat=k,scene=st['where'][k]['id'],picture=rr.get('picture_facts',[]),sound=rr.get('sound_facts',[]),
              hints=rr.get('hints',[]),released=sorted(audience-prior),audience_after=sorted(audience),
              known={a:sorted(st['knowledge'][k][a]) for a in st['where'][k]['cast']}))
    experience=first_experience.audit(st,beats,lines,data,bound,problem)
    ellipses=temporal_edit.audit(st,data,bound,problem)
    narration_edit=temporal_edit.narration_plan(st,src['narration'],data,details,ellipses,experience,bound)
    causal_proof=causality.audit(st,data,beats,scenes,bound,causal_required,problem)
    performance=living.audit(st,data,bound,living_required,problem,
                             empty_landing_vo={row['voice_cue'] for row in ellipses if row.get('empty_landing_voice')})
    opening_proof=opening.audit(st,data,bound,opening_required,performance,problem)
    start_proof=scene_start.audit(st,data,bound,performance,problem,required=scene_start_required)
    ghost_issues,ghost_proof=ghost_stage.audit(st,data,bound)
    issues.extend(ghost_issues)
    return dict(cut_sound=st.get('cut_sound',[]),apparition_staging=ghost_proof,status='blocked' if any(x['severity']=='blocker' for x in issues) else 'requires_editor_review',
                basis=digest(ep,(screenplay.SOURCE,CONTROL)),language=data['language'],issues=issues,
                scene_contract=data['scenes'],beats=data['beats'],knowledge=knowledge,
                exposure_guards=data.get('guards',[]),narration_audit=details,first_experiences=experience,causality=causal_proof,living=performance,opening=opening_proof,scene_starts=start_proof,pacing=pacing,
                temporal_ellipses=ellipses,narration_edit=narration_edit,
                lead_counts=dict(Counter(x['lead'] for x in beats.values())),
                readthrough=readthrough(st,performed,lines,voices),
                criteria=RULES, scope='Authored declarations and geometric/timing checks. No automated aesthetic, performance, culture, or language verdict.')


def visible_actor(shot,actor):
    return actor!=shot.get('pov',{}).get('observer') and any(a['id']==actor and a.get('apparition',{}).get('stage')!='hidden' for a in shot['actors'])


def _shot_clock(treat,fps):
    begin=0
    for s in treat['shots']:
        yield s,begin
        begin+=round(s['duration']*fps)


def max_voice_gap(schedules, frames):
    edge=0; big=0
    for s in schedules:
        big=max(big,s['first_frame']-edge)
        edge=max(edge,s['end_frame_exclusive'])
    return max(big,frames-edge)


def readthrough(st,performed,lines,voices):
    """Clean line order, and a separate per-actor performance/placement ledger."""
    shot_order={k:i for i,k in enumerate(k for s in st['scenes'].values() for k in s.get('shots',()))}
    screen={k:i for i,k in enumerate(st['order'])}
    ordered=sorted(performed.values(),key=lambda x:(
        shot_order.get(x.get('timing',{}).get('shot'),len(shot_order)),
        x.get('timing',{}).get('start',0) if x.get('timing',{}).get('shot') in shot_order else screen[x['beat']]))
    out=[]
    for x in ordered:
        n=lines.get(x['id'],{});voice=voices.get(x['speaker'],{})
        out.append(dict(cue=x['id'],scene=st['where'][x['beat']]['id'],speaker=x['speaker'],
             listener=x.get('listener'),placement=n.get('placement'),text=x['text'],
             sample_slot=x.get('timing'),performance={'actor_identity':voice.get('identity'),
                  'register':voice.get('register'),'social_context':voice.get('context')},
             delivery=x['delivery'], pronunciation=n.get('pronunciation',[])))
    return out


def assess(review, report, st):
    warnings=[]
    def issue(code,who,why,fix):
        warnings.append(dict(code=code,id=who,reason=why,revision=fix,severity='blocker'))
    if review is None:
        issue('REVIEW_REQUIRED','script-review','No named script review exists.','Read the complete script, write evidence for each criterion and each performed cue, then approve.')
        return warnings
    if review['basis']!=report['basis']:
        issue('SCRIPT_REVIEW_STALE','script-review','The reviewed script/direction fingerprint differs from the current draft.','Read and review all new changes; record the new fingerprint.')
    refs=set().union(*(st[k].keys() for k in ('scenes','beats','cues','facts','questions','people')))
    spoken=report['readthrough']
    performed=set(r['cue'] for r in spoken)
    channels=Counter(st['cues'][x]['channel'] for x in performed)
    for k,d in review['criteria'].items():
        state=d['status']
        if state=='not_applicable':
            if not ((k=='vo' and not channels['narration']) or (k=='dialogue' and not channels['dialogue'])):
                issue('INVALID_REVIEW_WAIVER',k,'Only VO/dialogue may be not applicable, when that channel is absent.','Review this criterion even if the story makes an unusual choice.')
            continue
        if not d['basis'] or not set(d['basis'])<=refs:
            issue('REVIEW_EVIDENCE',k,'Review criterion needs one or more real scene/beat/cue/fact/character IDs.','Record the checked proof, not a generic pass.')
        if state=='revise':
            issue('EDITOR_REVISION',k,d['notes'],'Revise the written source and run the script gate on the new fingerprint.')
    counts=Counter(x['cue'] for x in review['readthrough'])
    if set(counts)!=performed or any(n!=1 for n in counts.values()):
        issue('READTHROUGH_COVERAGE','script-review','Every performed line needs one review and no orphan line may be included.','Read the current dialog and narrator lines aloud and review only those cue IDs.')
    protected={r['beat'] for r in report['first_experiences'] if r['explicit']}
    for x in review['readthrough']:
        if protected and x['cue'] in performed and st['cues'][x['cue']]['channel']=='narration':
            voiced=x.get('narrator_priority')
            if not voiced or not set(voiced.get('beats_checked',()))<=protected:
                issue('VO_FIRST_READTHROUGH',x['cue'],'Narrator review has no valid read-through against the protected events.',
                      'Record the checked source beats, what the viewer encounters first, and what new information survives in this line.')
        if x['status']=='revise':
            issue('READTHROUGH_REVISION',x['cue'],x['notes'],'Rewrite or redirect this line and do another read-through.')
    causality.assess(review,report['causality'],issue)
    living.assess(review,report['living'],issue)
    return warnings


def report_for(ep, vals=None, script=None, compiled=None):
    from .model import write
    data=read(ep,CONTROL)
    project=vals[0] if vals else (read(ep,'project.json',False) or {})
    opening_required=project.get('opening_gate',False)
    scene_start_required=project.get('scene_start_gate',False)
    living_required=project.get('living_scene',False) or opening_required or scene_start_required
    causal_required=project.get('script_causality',False) or living_required
    src=script if script is not None else screenplay.optional(ep)
    if src is None:
        raise ValueError('cinematic script gate requires screenplay.json')
    if vals:
        project,cast,worlds,treat=vals
        if compiled is None:
            from . import speech
            compiled=screenplay.bind(src,*vals,speech.optional(ep))
        st,_,frames,schedule,bind_warnings,_=compiled
        out=analyze(ep,src,st,data,(project,cast,worlds,treat,frames,schedule),causal_required=causal_required,living_required=living_required,opening_required=opening_required,scene_start_required=scene_start_required)
        out['picture_warnings']=bind_warnings
        out['phase']='picture_bound'
    else:
        st=screenplay.inspect_story(src)
        out=analyze(ep,src,st,data,causal_required=causal_required,living_required=living_required,opening_required=opening_required,scene_start_required=scene_start_required)
        out['phase']='script_draft'
    reviewed=read(ep,REVIEW,False)
    out['review_issues']=assess(reviewed,out,st)
    if not blockers(out):
        out['status']='ready_for_script_approval'
    elif reviewed:
        out['status']='blocked'
    write(ep/REPORT,out)
    if vals is None:
        # A fillable review packet, never a fabricated review in the source folder.
        write(ep/'build/script-review-template.json',
              dict(schema_version=1,reviewer='',basis=out['basis'],
                   criteria={k:dict(status='revise',basis=[],notes=v) for k,v in RULES.items()},
                   readthrough=[dict(cue=q['cue'],status='revise',notes='Replace this with read-through notes for the actual words.',
                       **({'narrator_priority':dict(beats_checked=sorted({r['beat'] for r in out['first_experiences'] if r['explicit']}),
                            first='Write what audiences see/hear first and inspect the cue window.',
                            adds='Write the unique new information. Do not just replace a spoiler with a recap.')}
                          if st['cues'][q['cue']]['channel']=='narration' and any(r['explicit'] for r in out['first_experiences']) else {}))
                                for q in out['readthrough']],
                   **({'causal_readthrough':causality.review_rows(out['causality'])}
                      if out['causality']['active'] else {}),
                   **({'living_readthrough':living.review_rows(out['living'])}
                      if out['living']['active'] else {})))
    return out


def blockers(out):
    return [row for row in out['issues']+out['review_issues'] if row['severity']=='blocker']


def first_error(rows):
    return '; '.join(f"{r['code']} [{r['id']}]: {r['reason']}" for r in rows[:4])


def sign(ep,out,by,note):
    from .model import write
    if blockers(out):
        raise ValueError('script gate blocked: '+first_error(blockers(out)))
    doc=read(ep,REVIEW)
    if not by or not note or by.strip()!=doc['reviewer'].strip() or not note.strip():
        raise ValueError('use --by matching the named script reviewer, and a real --note')
    stored=dict(basis=out['basis'],review_sha=digest(ep,(REVIEW,)),by=by.strip(),note=note.strip(),
                scope='pre-animation creative sign-off; not final owner approval')
    write(ep/APPROVAL, stored)
    return stored


def verify(ep, vals, src, compiled=None):
    from .model import private_file
    out=report_for(ep,vals,src,compiled)
    blocked=blockers(out)
    if blocked:
        raise ValueError('script gate blocked: '+first_error(blocked))
    if not exists(ep,APPROVAL):
        raise ValueError('script gate approval missing; use narrative --action approve after the read-through')
    approval=json.loads(private_file(ep,APPROVAL).read_text(encoding='utf-8'))
    if (approval.get('basis'),approval.get('review_sha'))!=(out['basis'],digest(ep,(REVIEW,))):
        raise ValueError('script gate approval stale; redo the review against this revision')
    return out


def export(ep,out):
    """Don't put prompts, pronunciation notes or sound tags into the clean copy."""
    from .model import write
    folder=ep/'build'/'voice-external'
    if folder.resolve()!=folder.absolute():raise ValueError('voice export folder cannot be a symlink')
    folder.mkdir(parents=True,exist_ok=True)
    rows=out['readthrough']; people=defaultdict(list)
    notes=['# External voice performance only','Do not read this document as the script. No generation or upload was performed.','']
    for row in rows:
        actor=row['speaker']
        people[actor].append(row['text'].strip())
        notes.append(f"## {row['cue']} · {actor} · {row['placement']}")
        for k,v in (row['performance']|row['delivery']).items():
            if v:notes.append(f'- {k}: {v}')
        for p in row['pronunciation']:notes.append(f"- pronunciation: {p['word']} → {p['guide']}")
        if row['listener']:notes.append(f"- listener: {row['listener']}")
        if row['sample_slot']:notes.append(f"- edited window: {row['sample_slot']}")
        notes.append('')
    current={}
    for actor,lines in people.items():
        target=folder/(actor+'.txt')
        if target.is_symlink():raise ValueError('voice export path cannot be a symlink')
        target.write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
        current[actor]=str(target.relative_to(ep))
    target=folder/'performance-notes.md'
    if target.is_symlink():raise ValueError('voice export path cannot be a symlink')
    target.write_text('\n'.join(notes)+'\n',encoding='utf-8')
    out=dict(basis=out['basis'],current=current,notes=str(target.relative_to(ep)),
             scope='Clean authored words; notes separate. Follow the current manifest only, not older stale exports.')
    if (folder/'current.json').is_symlink():raise ValueError('voice export manifest cannot be a symlink')
    write(folder/'current.json',out)
    return out


def repairs(ep, apply=False):
    """Fix horizontal whitespace only on captions already bound by exact tokens/time."""
    from .model import private_file,validate,write
    p=private_file(ep,'treatment.json')
    treatment=json.loads(p.read_text(encoding='utf-8'))
    source=screenplay.optional(ep)
    if source is None:raise ValueError('repair needs a screenplay')
    validate('treatment',treatment)
    screenplay.inspect_story(source)
    shots={s['id']:s for s in treatment['shots']}
    changes=[]
    for c in source['cues']:
        q=c.get('timing')
        if not q or c['display']!='caption':continue
        list_=[d for d in shots.get(q['shot'],{}).get('captions',[]) if not d.get('words')
               and abs(d['start']-q['start'])<1e-9 and abs(d['end']-q['end'])<1e-9
               and d['text'].split()==c['text'].split() and d['text']!=c['text']]
        if len(list_)==1:
            v=list_[0]
            if any(x in (v['text']+c['text']) for x in ('\r','\n')):continue
            changes.append(dict(cue=c['id'],shot=q['shot'],before=v['text'],after=c['text']))
            v['text']=c['text']
    if changes and apply:
        validate('treatment',treatment)
        write(p,treatment)
    out=dict(applied=bool(changes and apply),changes=changes,
             scope='Align horizontally spaced caption to the already identical words and exact slot. Never rewrites spoken text, authored line breaks, timing or facts.')
    write(ep/'build/narrative-repair.json',out)
    return out
