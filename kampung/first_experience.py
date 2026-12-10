"""Sourced first experiences and narrator exclusion on the authored edit clock."""
from collections import defaultdict
import re
import unicodedata

from .screenplay import frame_at

def words(s):
    return re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',s).casefold())

def phrase_in(phrase,line):
    # Only a literal, author-supplied phrase, never fuzzy Indonesian NLP.
    n=len(phrase)
    return n>=2 and any(phrase==line[j:j+n] for j in range(len(line)-n+1))

def audit(st,beats,lines,data,bound,problem):
    cues={i:x for i,x in st['cues'].items() if x['display']!='written_only'}
    bybeat=defaultdict(list)
    for cue in cues.values():bybeat[cue['beat']].append(cue)
    order={b:i for i,b in enumerate(st['order'])}
    protected={}
    def add(beat,source,cue=None,*,facts=(),window=True,explicit=False,**extra):
        protected[(beat,source,cue)]=dict(beat=beat,source=source,cue=cue,
                  facts=sorted(set(facts)),protect_time=window,explicit=explicit,**extra)
    for beat in st['order']:
        b=st['beats'][beat];direction=beats.get(beat,{})
        first=set(b.get('reveal',()))
        picture=first & set(direction.get('picture_facts',()))
        if picture:
            # Picture facts have content priority. Protecting time as well is
            # explicit; authored interiority may accompany a non-key picture.
            add(beat,'picture',facts=picture,window=False)
        if b.get('sound_binding',{}).get('role')=='fx' and direction.get('lead')=='sound':
            add(beat,'sound',facts=first & set(direction.get('sound_facts',())))
        for cue in bybeat[beat]:
            k=cue['id']
            if cue['channel']!='dialogue':continue
            disclosed=first & set(cue.get('asserts',()))
            if disclosed or (direction.get('lead')=='offscreen_dialogue' and
                             lines.get(k,{}).get('placement') in ('offscreen','bridged')):
                add(beat,'dialogue',k,facts=disclosed)
    seen=set()
    for row in data.get('first_experiences',()):
        beat=row['beat'];source=row['source'];cue=row.get('cue'); ident=(beat,source,cue)
        if ident in seen:
            problem('DUPLICATE_FIRST_EXPERIENCE',beat,'The same first-experience source is declared twice.',
                    'Keep one window for this picture, sound effect or line.')
            continue
        seen.add(ident)
        if beat not in order:
            problem('FIRST_EXPERIENCE_BEAT',beat,'First experience does not name an authored beat.',
                    'Use the beat in which viewers first see or hear the event.')
            continue
        b=st['beats'][beat];direction=beats.get(beat,{})
        x=cues.get(cue,{})
        if (source=='dialogue' and (x.get('beat'),x.get('channel'))!=(beat,'dialogue')
            or source!='dialogue' and cue is not None
            or source=='sound' and b.get('sound_binding',{}).get('role')!='fx'
            or source=='picture' and b['channel'] not in ('image','body','environment','silence')):
            problem('FIRST_EXPERIENCE_SOURCE',beat,'First experience must point to evidence, one real FX binding, or the character cue in this beat.',
                    'Use the original action/sound/dialogue source; narration is never that source.')
            continue
        declared=set(row.get('facts',()))
        if any(st['release'].get(f)!=beat for f in declared):
            problem('FIRST_EXPERIENCE_FACT',beat,'A protected fact is unknown, pre-known, or released at a different beat.',
                    'Tie it to its first actual exposure, not a later recap.')
        valid={f for f in declared if st['release'].get(f)==beat}
        if source=='picture':covered=set(direction.get('picture_facts',()))
        elif source=='dialogue':covered=set(x.get('asserts',()))
        else:covered=set(direction.get('sound_facts',()))
        if valid-covered:
            problem('FIRST_EXPERIENCE_FACT',beat,'The selected picture/line does not disclose its declared protected fact.',
                    'Register the fact on this actual picture/line, or select its real first source.')
        defaults=protected.get(ident,{}).get('facts',())
        add(beat,source,cue,facts=(*defaults,*(valid&covered)),explicit=True,
            quiet_before=row.get('quiet_before',.12),hold_after=row.get('hold_after',.24),
            literal=row.get('literal',[]))
    rows=list(protected.values())
    narrators=[x for x in cues.values() if x['channel']=='narration']
    timetable={}
    if bound:
        project,_,_,treat,bframes,schedule=bound;fps=project['fps']
        timetable={x['id']:x for x in schedule}
        total=sum(round(s['duration']*fps) for s in treat['shots'])
        for row in rows:
            b=st['beats'][row['beat']];source=row['source']
            if source=='dialogue':
                speech=timetable[row['cue']]
                a,stop=speech['first_frame'],speech['end_frame_exclusive']
                row['source_playback']=speech['playback']
            elif source=='sound':
                clip=treat['audio'][b['sound_binding']['cue']]
                a=max(0,frame_at(clip['start'],fps))
                stop=min(total,frame_at(clip['start']+clip.get('duration',total/fps-clip['start']),fps))
                row['audio_cue']=b['sound_binding']['cue']
            else:
                a=bframes[row['beat']]['frame']
                stop=min(total,a+max(1,round(b['evidence'].get('hold',0.)*fps)))
            row['source_frames']=[a,stop]
            if row['protect_time']:
                row['quiet_frames']=[max(0,a-round(row.get('quiet_before',.12)*fps)),
                                     min(total,stop+round(row.get('hold_after',.24)*fps))]
    for x in narrators:
        token=words(x['text'])
        refs=set(x.get('asserts',()))|set(x.get('speculates',()))
        s=timetable.get(x['id'])
        for row in rows:
            on=row['beat']
            span=row.get('source_frames')
            name=row['cue'] or on
            hit=refs & set(row['facts'])
            # Literal cues are opt-in exact sequences. Check nearby only, so
            # an unrelated line in a later story setting is not a word ban.
            literal=(abs(order[x['beat']]-order[on])<=1 and
                        any(phrase_in(words(p),token) for p in row.get('literal',())))
            early=(s['first_frame']<span[0] if (s and span) else order[x['beat']]<order[on])
            if hit or literal:
                tag='VO_PREEMPTS_FIRST_EXPERIENCE' if early else 'VO_RETELLS_FIRST_EXPERIENCE'
                evidence=', '.join(sorted(hit)) if hit else 'the authored literal event phrase'
                if early:
                    message=f'Narrator says or hints at {evidence} before the real {row["source"]} ({name}).'
                else:
                    message=f'Narrator talks through or recaps {evidence}, already carried by {row["source"]} ({name}).'
                problem(tag,x['id'],message,
                        'Remove the cue, not just move it later. If voice is needed, give it genuinely new context or inner experience.')
            if s and 'quiet_frames' in row and row['source_frames'][0]<row['source_frames'][1]:
                a,z=row['quiet_frames']
                if s['first_frame']<z and a<s['end_frame_exclusive']:
                    problem('VO_COVERS_FIRST_EXPERIENCE',x['id'],
                            f'Narrator overlaps the protected {row["source"]} / reaction window for {name} ({a/fps:.2f}–{z/fps:.2f}s).',
                            'Give the actual sound/action/line clear timing and room to register. Move only useful non-duplicating narration elsewhere.')
    return rows
