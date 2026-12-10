"""Routine location-first openings, on the same clock as living performance."""
from math import dist
from . import cut_sound, motion, screenplay, zoom
from .world import World

# Limits discriminate a view of the place from a token wide-shot label.
MIN_PLACE_SECONDS = .76
MAX_FOREGROUND_HEIGHT = .29
MAX_INTRO_LEAD_SECONDS = .65


def audit(st, data, bound, required, performance, issue):
    cfg = data.get('opening')
    report = dict(active=required or cfg is not None, policy='place_first')
    if cfg is None:
        if required:
            issue('OPENING_REQUIRED', 'opening', 'New living productions need a composed opening.',
                  'Use narrative.opening: place_first by default; a deliberate cold open or first-person POV needs a reason and evidence.')
        return report
    mode = cfg['mode']
    report.update(policy=mode, reason=cfg['reason'])
    entry = cfg.get('entry')
    place_vo=set(cfg.get('place_vo',()))
    cues = {k:c for k,c in st['cues'].items() if c['display']!='written_only'}
    narr = {k:c for k,c in cues.items() if c['channel']=='narration'}
    if mode!='place_first' and cfg['evidence'] not in st['beats']:
        issue('OPENING_EXCEPTION_EVIDENCE', 'opening', 'An opening exception must point to a real screenplay beat.',
              'Show where the intended cold open or POV puts the audience and orient them in that beat.')
    for k in sorted(place_vo):
        if k not in narr or (entry and k==entry.get('cue')):
            issue('OPENING_PLACE_VO',k,'Place narration must be a distinct performed narrator cue.',
                  'Separate the cue introducing the setting from the cue introducing the people.')
    if entry:
        if any(k not in st['people'] for k in entry['actors']):
            issue('OPENING_ENTRY_ACTOR', 'opening', 'The entry lists a person who is not in the screenplay.',
                  'Name real cast members, not narration labels or placeholders.')
        if entry.get('cue') and entry['cue'] not in narr:
            issue('OPENING_INTRO_CUE', 'opening', 'The declared introduction cue is not performed narrator context.',
                  'Use the actual narrated cue ID, or leave the entry visual-only.')
    if not bound:
        return report

    project, cast, raw, treatment, beat_frames, schedule = bound
    fps = project['fps']
    shots=treatment['shots']
    index,_=cut_sound.clock(shots,fps)
    first=shots[0]
    report.update(first_shot=first['id'], first_frames=index[first['id']][1])
    rendered_vo=[q for q in schedule if q['channel']=='narration']
    rendered_vo.sort(key=lambda q:q['first_frame'])
    if mode!='place_first':
        visible=next((s for s in shots if s['type']!='black'),None)
        evidence=beat_frames.get(cfg['evidence'])
        if not visible or not evidence or evidence['shot']!=visible['id']:
            issue('OPENING_EXCEPTION_EVIDENCE', first['id'], 'The evidence for this exception is not in the first visible picture.',
                  'Bind the real first action or subjective observation there, not an unrelated later beat.')
        if mode=='motivated_pov' and (not visible or not visible.get('pov')):
            issue('OPENING_EXCEPTION_POV',first['id'],'The declared subjective opening has no first-person camera in the first visible shot.',
                  'Use a true native POV shot or describe this as a different motivated opening.')
        return report
    start,end,_=index[first['id']]
    if cfg['shot']!=first['id'] or first['type'] not in ('establish','wide') or end/fps<MIN_PLACE_SECONDS:
        issue('OPENING_PLACE_FRAME', first['id'], 'The named first picture is not a held wide environment view.',
              'Open on the actual wide/establishing shot for long enough to read the place. Do not just relabel a face shot.')
    report['title_over_place']=bool(first.get('title_overlay'))
    report['place_vo']=[]
    vo_index={q['id']:q for q in rendered_vo}
    for k in sorted(place_vo):
        q=vo_index.get(k)
        if q is None or q['first_frame']<start or q['end_frame_exclusive']>end:
            issue('OPENING_PLACE_VO',k,'The place-intro cue must actually fit inside the establishing picture.',
                  'Keep this local narration and any title over the place; introduce people on a separate cue after the handoff.')
        else:
            report['place_vo'].append(dict(cue=k,first_frame=q['first_frame'],end_frame=q['end_frame_exclusive']))
    world=World(raw[first['world']])
    actor_ids={a['id'] for a in first['actors']}
    hero_targets=[first.get('focus'), *[first.get(k,{}).get('target',{}).get('id') for k in ('zoom','direction')]]
    hero_targets += [m.get('target',{}).get('id') for m in first.get('take',{}).get('stages',())
                     if m['purpose'] in ('detail','reveal')]
    if actor_ids.intersection(hero_targets):
        issue('OPENING_HERO_FOCUS',first['id'],'The opening camera targets a character instead of the place.',
              'Keep the house, path, setting or ambience as the subject. Distant figures may remain if not the focus.')
    # Use the real view and projection, not a shot title; partial people in the
    # viewport also count. Visibility behind scenic geometry is editorial.
    offenders=set()
    for i in sorted({0,end//4,end//2,(3*end)//4,max(0,end-1)}):
        c=zoom.view(450,800,first,i/fps,world,cast,i/fps)
        for a in first['actors']:
            if a.get('apparition',{}).get('stage')=='hidden':
                continue
            x,z=motion.sample(a['path'],i/fps,'at')
            y=world.path_support((x,z),continuous=True)
            h=cast[a['id']]['height']
            top=c.point((x,y+h,z));foot=c.point((x,y,z))
            if top and foot:
                projected=abs(top[1]-foot[1]);pad=projected*.25
                if (-pad<top[0]<450+pad and min(top[1],foot[1])<800 and max(top[1],foot[1])>0
                    and projected/800>MAX_FOREGROUND_HEIGHT):
                    offenders.add(a['id'])
    for who in sorted(offenders):
        issue('OPENING_FOREGROUND_PERSON',who,'A person dominates the projector even though the shot is labelled place-first.',
              'Widen/reframe or keep the cast off view until the introduction cut. A large opening figure needs a motivated exception.')
    report['foreground_people']=sorted(offenders)
    report['ambient_during_place']=any(c['role']=='ambience' and c['start']<end/fps
                                        and c['start']+c.get('duration',end/fps)>0 for c in treatment.get('audio',()))
    if not entry:
        return report
    next_shot=next((s for s in shots[1:] if s['id']==entry['shot']),None)
    if not next_shot or next_shot['type']=='black':
        issue('OPENING_ENTRY_CUT',entry['shot'],'The character introduction needs a distinct later picture after the place.',
              'Cut to the already-moving people instead of starting the intro on the place or on black.')
        return report
    entry_start,entry_len,_=index[next_shot['id']]
    cue_id=entry.get('cue')
    intro=vo_index.get(cue_id)
    if cue_id:
        if intro is not None and intro['first_frame']<entry_start:
            issue('OPENING_INTRO_VO_TOO_EARLY',cue_id,'The character introduction starts before the cut to the people.',
                 'Keep place narration separate, and start this character line on the new picture.')
        elif not intro or not entry_start<=intro['first_frame']<entry_start+entry_len or intro['first_frame']>entry_start+round(MAX_INTRO_LEAD_SECONDS*fps):
            issue('OPENING_INTRO_CUT_SYNC',cue_id,'The declared character introduction VO does not arrive with its picture.',
                 'Bind this actual character-introduction cue near the cut to people already in motion; place VO may remain earlier.')
    first_vo=intro
    # Check at the actual first frame and a short forward interval, to reject
    # starting the paths at the end of the line under a camera-only truck.
    report['entry']=dict(shot=next_shot['id'], first_frame=entry_start,
                         first_vo_frame=first_vo['first_frame'] if first_vo else None,
                         actors=[],activity=entry['activity'])
    earth=World(raw[next_shot['world']])
    staged={a['id']:a for a in next_shot['actors'] if a['id']!=next_shot.get('pov',{}).get('observer')}
    for k in entry['actors']:
        if k not in staged:
            issue('OPENING_ENTRY_ACTOR',k,'Introduced performer is not staged in the entry picture.',
                  'Stage them in the second shot, not just in a caption or hidden POV position.')
            continue
        a=staged[k]
        until=min(.30,(entry_len-1)/fps)
        p,q=[motion.sample(a['path'],t,'at') for t in (0.,until)]
        advanced=dist(p,q)
        c=zoom.view(450,800,next_shot,0.,earth,cast,entry_start/fps)
        h=cast[k]['height']
        pt=c.point((p[0],earth.path_support(p,continuous=True)+h*.62,p[1]))
        seen=pt is not None and -.08*450<pt[0]<1.08*450 and 0<pt[1]<800
        if entry['activity']=='walking':
            nominal=motion.action_at(a,0.)['act']=='walk'
            near_intro=(min(entry_len-2,max(0,first_vo['first_frame']-entry_start))/fps
                        if first_vo and first_vo['id']==cue_id else 0.)
            last_possible=(entry_len-1)/fps
            move_at_line=dist(motion.sample(a['path'],near_intro,'at'),
                              motion.sample(a['path'],min(last_possible,near_intro+.25),'at'))
            active=(nominal and advanced>=.064 and move_at_line>=.047
                    and motion.action_at(a,near_intro)['act']=='walk')
        else:
            # Non-walking introductions use the actual living rig measurements,
            # not a special-case invented 'motion' label or camera movement.
            target=first_vo['first_frame'] if first_vo and first_vo['id']==cue_id else entry_start
            active=any(first<=target+1 and last>target and first<=entry_start+round(.13*fps)
                       for tr in performance.get('tracks',()) if tr['actor']==k
                       for measure in tr['show'] if measure['shot']==next_shot['id']
                       for first,last in measure['ranges'])
        if not active or not seen:
            issue('OPENING_ENTRY_NOT_ONGOING',k,'An introduced character is not visibly doing the declared activity when the cut/VO arrives.',
                  'Start measured action before the narrator says who arrived. Camera motion and an idle pose cannot substitute.')
        report['entry']['actors'].append(dict(id=k,early_path_m=round(advanced,3),visible_projection=seen,ongoing=active))
    return report
