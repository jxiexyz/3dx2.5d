"""Editorially staged apparition exposure. Visibility is real, timed, and rig-neutral."""
from math import ceil, floor
from . import ghost

# Count the content scheduled to appear, even if staging/occlusion later hides it.
GLIMPSE_MAX = 1.25
TOTAL_GLIMPSE = 2.75
GLIMPSE_GAP = .45

def frame(t,fps):
    return ceil(t*fps-1e-7)


def check(shot, actor, design, fps):
    spec=actor.get('apparition')
    if spec is None:return
    name=f"{shot['id']}/{actor['id']}"
    if not ghost.is_ghost(design):
        raise ValueError(f'{name}: apparition staging requires rig: apparition')
    mode=spec['stage']
    required={'hidden':{'stage'},'glimpse':{'stage','start','end','fragment'},
              'reveal':{'stage','start','end','entry'}}[mode]
    extra={'hidden':set(),'glimpse':{'soft_glimpse'},'reveal':{'fade_out'}}[mode]
    if not required<=spec.keys()<=required|extra:
        raise ValueError(f"{name}: {mode} requires {', '.join(sorted(required))}; only {', '.join(sorted(extra)) or 'no additional keys'} optional")
    if mode=='hidden':return
    start,end=spec['start'],spec['end']
    if not 0<=start<end<=round(shot['duration']*fps)/fps+1.e-7:
        raise ValueError(f'{name}: visibility window must fit the actual edit and have positive length')
    frames=frame(end,fps)-frame(start,fps)
    if mode=='glimpse' and (frames<ceil(.24*fps) or frames>floor(GLIMPSE_MAX*fps+1e-7)):
        raise ValueError(f'{name}: each glimpse must last .24–{GLIMPSE_MAX} s, including fade edges')
    if mode=='reveal':
        fade=spec.get('fade_out',0.)
        rise=.18 if fade and spec.get('entry')=='emerge' else 0.
        if frames<ceil((.42+fade+rise)*fps-1.e-7):
            raise ValueError(f'{name}: hold a deliberate reveal at least .42 s before any fade')
        if spec['entry']=='cut' and start!=0:
            raise ValueError(f'{name}: a cut reveal starts at the cut; use emerge for a deliberately authored mid-shot reveal')


def presentation(actor,t,strict):
    """Return (draw, fragment, alpha); legacy actors retain the old rendering."""
    spec=actor.get('apparition')
    if spec is None:return not strict,None,1.
    mode=spec['stage']
    if mode=='hidden' or not spec.get('start',float('inf'))<=t<spec.get('end',float('-inf')):
        return False,None,0.
    age=t-spec['start']
    if mode=='glimpse':
        ramp=min(.11,(spec['end']-spec['start'])*.28)
        gain=min(1.,age/ramp,(spec['end']-t)/ramp)
        return gain>0,spec['fragment'],.52*gain
    # Clear staging is independent from ghost rig motion; emerge is a brief local fade only.
    gain=min(1.,age/.18) if spec.get('entry')=='emerge' else 1.
    fade=spec.get('fade_out',0.)
    if fade:gain=min(gain,(spec['end']-t)/fade)
    return gain>0,None,gain


def disclosure_frame(spec,fps):
    """Editorial point of a completely formed reveal (not visual recognition)."""
    if spec['stage']=='hidden':return None
    offset=.18 if spec.get('entry')=='emerge' else 0.
    return frame(spec['start']+offset,fps)


def merge(windows):
    out=[]
    for a,b in sorted(windows):
        if out and a<=out[-1][1]:
            out[-1]=(out[-1][0],max(b,out[-1][1]))
        else:out.append((a,b))
    return out


def audit(st, data, bound=None):
    issues=[]
    def report(code,id,reason,revision):
        issues.append(dict(code=code,id=id,reason=reason,revision=revision,severity='blocker'))
    plans={}
    for row in data.get('apparitions',[]):
        who=row['actor']; beat=row.get('climax')
        if who in plans or who not in st['people']:
            report('GHOST_DIRECTION_REF',who,'Apparition direction needs one unique screenplay participant.',
                   'Add a registered apparition cast member or remove the duplicate/orphan direction.')
        plans[who]=row
        if beat and (beat not in st['beats'] or beat==st['order'][0] or who not in st['where'][beat]['cast']):
            report('GHOST_CLIMAX_BEAT',who,'Clear apparition requires a later authored climax beat with that cast member.',
                   'Build a preceding beat for the viewer, then name the actual peak.')
    if not bound:
        return issues,dict(status='draft',apparitions=list(plans.values()))
    project,cast,worlds,treat,bframes,_=bound
    from .world import World
    from .zoom import view
    fps=project['fps']; glimpses=[]; full={}; staged={}
    world_cache={}; starts={}; offset=0
    summary=[]
    for shot in treat['shots']:
        starts[shot['id']]=offset
        for actor in shot['actors']:
            who=actor['id']; art=cast[who]
            if not ghost.is_ghost(art):continue
            pair=f"{shot['id']}/{who}"
            staged[(shot['id'], who)]=actor
            prop=actor.get('apparition')
            if prop is None:
                report('GHOST_STAGE_REQUIRED',pair,'An apparition enters the cast of this shot without an exposure stage.',
                       'Use hidden if nothing should appear. Use a short silhouette glimpse or stage the clear climax explicitly.')
                continue
            check(shot,actor,art,fps)
            if prop['stage']=='hidden':
                summary.append(dict(shot=shot['id'],actor=who,stage='hidden'))
                continue
            start,end=[offset+frame(prop[k],fps) for k in ('start','end')]
            summary.append(dict(shot=shot['id'],actor=who,stage=prop['stage'],fragment=prop.get('fragment'),
                  scope_frames=[start,end],scope_seconds=[round(start/fps,3),round(end/fps,3)]))
            if who not in plans:
                report('GHOST_INTENT_REQUIRED',pair,'Visible apparition has no narrative intention.',
                       'Write one narrative.apparitions row per visible apparition; climax is optional if it never becomes clear.')
            if prop['stage']=='glimpse':
                glimpses.append((start,end,who,pair))
            else:
                full.setdefault(who,[]).append((start,end,shot,actor))
            if prop['stage']=='glimpse' and prop['fragment']!='distant':continue
            w=shot['world']
            if w not in world_cache:world_cache[w]=World(worlds[w])
            clock=offset/fps
            frame_ok=prop['stage']!='reveal'
            proof=bframes.get(plans.get(who,{}).get('climax'))
            probes=range(start,end) if frame_ok else (
                (proof['frame'],) if proof and start<=proof['frame']<end else ())
            probes=[(i-offset)/fps for i in probes]
            for t in probes:
                camera=view(1080,1920,shot,t,world_cache[w],cast,clock+t)
                anc=ghost.anchors(world_cache[w],art,actor,t,clock+t)
                base=camera.point(anc['base']);top=camera.point(anc['crown'])
                if base is None or top is None:continue
                h=abs(base[1]-top[1])/1920
                if prop['stage']=='glimpse' and h>.16+1e-6:
                    report('GHOST_DISTANT_TOO_LARGE',pair,'The distant silhouette exceeds 16% of frame height while scheduled.',
                           'Move it farther away or use a cropped sliver/hem instead of a full silhouette.')
                    break
                if prop['stage']=='reveal':
                    pad=max(.038*1080,.19*h*1920)
                    frame_ok=.14<=h<=.89 and pad<=base[0]<=1080-pad and .024*1920<=top[1]<base[1]<=.976*1920
            if not frame_ok:
                report('GHOST_CLIMAX_FRAMING',pair,'The full apparition is not adequately projected in the authored climax evidence frame.',
                       'Stage crown and feet/hem in the portrait frame at the climax. Inspect actual pixels for foreground occlusion.')
        offset+=round(shot['duration']*fps)
    for who, row in plans.items():
        if who not in cast or not ghost.is_ghost(cast[who]):
            report('GHOST_RIG_REQUIRED',who,'Narrative apparition direction does not name an apparition rig.',
                   'Use a real apparition cast entry; the same staging works for every kit ghost form.')
        beat=row.get('climax');proof=bframes.get(beat);events=full.get(who,[])
        if not beat and events:
            report('GHOST_CLEAR_WITHOUT_CLIMAX',who,'Clear appearance has no designated story climax.',
                   'Change to hidden/glimpse, or explicitly author a later climax welcome to full exposure.')
            continue
        if beat and len(events)!=1:
            report('GHOST_CLEAR_COUNT',who,'A designated climax needs exactly one continuous clear window.',
                   'Bind the full shape to one deliberate climax shot, then let the consequence carry the rest.')
            continue
        if not events or not proof:continue
        a,b,shot,actor=events[0]
        e=st['beats'][beat]['evidence']['target']
        entry=actor['apparition']['entry']
        first=proof['frame']
        end_clear=b-ceil(actor['apparition'].get('fade_out',0.)*fps-1.e-7)
        from .screenplay import linked
        prior=st['order'][:st['order'].index(beat)]
        if not any(bframes[k]['frame']<first and linked(beat,k,st['beats']) for k in prior):
            report('GHOST_NO_BUILDUP',who,'No earlier rendered proof is causally linked to this reveal.',
                   'Show a real setup, clue, reaction or choice before giving the apparition a clear climax.')
        if (proof['shot']!=shot['id'] or e['kind']!='actor' or e['id']!=who or
            entry=='cut' and first!=a or
            entry=='emerge' and first!=starts[shot['id']]+disclosure_frame(actor['apparition'],fps) or
            first+ceil(st['beats'][beat]['evidence'].get('hold',0)*fps)>=end_clear):
            report('GHOST_CLEAR_BEFORE_CLIMAX',who,'The clear window does not align with its actual climax proof and hold.',
                   'Start on the shot cut and prove it on its first frame, or use a short emerge whose finished shape is the proof.')
        for ga,gb,gid,pair in glimpses:
            if gid==who and gb>a:
                report('GHOST_GLIMPSE_AFTER_CLIMAX',pair,'An authored teaser must end before this apparition is clearly revealed.',
                       'Move the clue earlier; play the aftermath without repeating apparition coverage.')
    for beat,raw in st['beats'].items():
        ev=raw['evidence']; tr=ev['target']
        if tr['kind']!='actor':continue
        who=tr['id']; actor=staged.get((ev['shot'],who))
        if actor is None or who not in cast or not ghost.is_ghost(cast[who]):continue
        if not presentation(actor,ev['time'],True)[0]:
            report('GHOST_EVIDENCE_HIDDEN',beat,'Ghost evidence samples a deliberately invisible frame.',
                   'For sound or reaction, prove the listener/prop; for a glimpse or climax, sample inside the authored window.')
    # Measure the actual edit, not per-shot metadata. Alternating ghosts or back-to-back
    # cuts cannot provide overlong coverage. Simultaneous intervals form one visible run.
    merged=merge((a,b) for a,b,_,_ in glimpses)
    total=sum(b-a for a,b in merged)
    if total>floor(TOTAL_GLIMPSE*fps+1e-7):
        report('GHOST_GLIMPSE_BUDGET','edit','The accumulated teaser time exceeds the brief glimpse budget.',
               'Keep only the clues that change audience knowledge; use unseen sound, an empty space, or reaction for the others.')
    if any(b-a>floor(GLIMPSE_MAX*fps+1e-7) for a,b in merged) or any(
            a2-b1<ceil(GLIMPSE_GAP*fps) for (_,b1),(a2,_) in zip(merged,merged[1:])):
        report('GHOST_CONTINUOUS_GLIMPSE','edit','Adjacent cuts leave too little unseen time, or their merged apparition becomes a lingering view.',
               'Separate brief hints with at least .45 s of genuinely unseen apparition time.')
    return issues,dict(status='picture_bound',windows=summary,total_glimpse_seconds=round(total/fps,3),
         visible_runs=merged,fps=fps,note='Uses scheduled frames and projection, not image understanding or physical occlusion detection.')
