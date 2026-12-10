"""Audit forward ellipses against the actual cut, without retiming the film."""
from math import dist, isclose
from .motion import sample
from .style import palette


def _descends(st, child, ancestor):
    pending = list(st['beats'][child]['because'])
    seen = set()
    while pending:
        k = pending.pop()
        if k == ancestor:
            return True
        if k not in seen:
            seen.add(k)
            pending.extend(st['beats'][k]['because'])
    return False


def audit(st, data, bound, problem):
    scenes = list(st['scenes'].values())
    # Boundaries are adjacent in edited order, not chronological scene order.
    pairs = {(old['beats'][-1]['id'], new['beats'][0]['id']): (old, new)
             for old, new in zip(scenes, scenes[1:])}
    directions = {r['id']:r for r in data['scenes']}
    previous_scene = {s['id']:p for p,s in zip(scenes,scenes[1:])}
    definitions = {}
    for row in data.get('ellipses', ()):
        pair = row['from'], row['to']
        if pair not in pairs or pair in definitions:
            problem('ELLIPSIS_BOUNDARY', row['to'], 'Use the last beat and first beat of two adjacent edited scenes, once.',
                    'Bind the real scene cut. Do not put a time skip between normal coverage angles.')
            continue
        definitions[pair] = row
    shots = {}
    starts = {}
    schedule = {}
    if bound:
        project, cast, worlds, treat, frames, plan = bound
        fps = project['fps']
        cursor = 0
        for s in treat['shots']:
            starts[s['id']] = cursor
            shots[s['id']] = s
            cursor += round(s['duration'] * fps)
        schedule = {r['id']: r for r in plan}
    roles = {line['id']: line['purpose'] for line in data['lines']}
    result = []
    for pair, (old, new) in pairs.items():
        start, end = pair
        elapsed = st['clock'][end] - st['clock'][start]
        edited = (frames[end]['frame'] - frames[start]['frame']) / fps if bound else None
        row = definitions.get(pair)
        if not row:
            prior = previous_scene.get(old['id'])
            left_at = st['clock'][prior['beats'][-1]['id']] if prior else None
            # Returning from a declared flashback to a nearby point on the
            # earlier main timeline is not a new forward time omission.
            returned = (left_at is not None and directions.get(old['id'],{}).get('timeline_bridge')
                        and st['clock'][old['beats'][0]['id']] < left_at
                        and 0 <= st['clock'][end]-left_at < 60)
            if not returned and elapsed >= 60 and (not bound or elapsed - edited >= 60):
                problem('UNMARKED_STORY_GAP', end,
                        f'{elapsed:g}s of forward story time between these scene beats; verify the audience can reorient.',
                        'If this is an intended forward ellipse, declare its cue and what carries across. For continuous time, correct the story clock.',
                        'review')
            continue
        cut = new['shots'][0] if bound else None
        proof = dict(row, from_scene=old['id'], to_scene=new['id'],
                     from_story_seconds=st['clock'][start], to_story_seconds=st['clock'][end],
                     edit_span_seconds=round(edited, 4) if bound else None,
                     skipped_seconds=round(elapsed-edited, 4) if bound else None,
                     cut_frame=starts[cut] if bound else None,
                     edit_cut_seconds=round(starts[cut]/fps, 4) if bound else None)
        result.append(proof)
        def fail(code, why, repair):
            problem('ELLIPSIS_' + code, end, why, repair)

        if not isclose(elapsed, row['elapsed_seconds'], rel_tol=0, abs_tol=.001):
            fail('CLOCK', f'The declared forward interval is {row["elapsed_seconds"]:g}s; the two story beats are {elapsed:g}s apart.',
                 'Check the scene clocks and both beat offsets. The elapsed value is independent of clip duration.')
        if elapsed <= 0 or bound and elapsed - edited < 1/fps - 1e-7:
            fail('NO_SKIP', 'The story interval does not exceed the time the audience watches.',
                 'Leave true real-time coverage unmarked; use a nonlinear orientation for flashbacks.')
        carry = row['carry']
        if carry not in {b['id'] for b in new['beats']} or not _descends(st, carry, start):
            fail('CAUSE', 'The named consequence is not causally linked back to the outgoing beat.',
                 'Connect the incoming consequence through screenplay because IDs, not a narrator recap.')
        vc = row.get('voice_cue')
        cue = st['cues'].get(vc, {})
        cue_scene = st['where'].get(cue.get('beat'),{}).get('id')
        if vc and (cue.get('channel') != 'narration' or cue.get('display') == 'written_only'
                   or cue_scene not in {old['id'],new['id']}
                   or roles.get(vc) not in {'transition','interiority','context','memory','reflection','experience','unseen_information'}):
            fail('VOICE_SOURCE', 'The optional bridge cue must be a performed narrator line on the adjacent outgoing or incoming scene.',
                 'Use genuine new context or perspective, or let the picture and local sound bridge instead.')
        if not bound:
            continue
        a, b = shots[old['shots'][-1]], shots[cut]
        valid_picture = frames[end]['shot'] == cut and b['type'] != 'black' and a['type'] != 'black'
        if not valid_picture:
            fail('PICTURE_ANCHOR', 'The receiving first beat must point to the actual opening image at this cut.',
                 'Give the first visible picture a bound evidence frame; a blank card is not evidence of elapsed time.')
        pa, pb = [s.get('palette',project['palette']) for s in (a,b)]
        proof['palettes'] = [pa, pb]
        proof['worlds'] = [a['world'], b['world']]
        if row['signal'] == 'lighting':
            p, q = palette(pa), palette(pb)
            fields = ('sky_top','sky_mid','sky_horizon','wall','soil')
            change = max(abs(x-y) for field in fields for x,y in zip(p[field],q[field]))
            proof['palette_max_rgb_change'] = change
            valid_signal = change >= 20 or p.get('night',False) != q.get('night',False)
            if not valid_signal:
                fail('UNCHANGED_LOOK', 'There is no substantive authored lighting or palette difference on the adjoining shots.',
                     'Stage the change in light on the cut itself and frame enough environment to show it.')
        else:
            def geometry(s):
                return {k:v for k,v in worlds[s['world']].items()
                        if k not in {'id','atmosphere','weather','setting','label','name'}}
            valid_signal = a['world'] != b['world'] and geometry(a) != geometry(b)
            if not valid_signal:
                fail('UNCHANGED_PLACE', 'The shots do not use two materially distinct authored places.',
                     'Bind different settings with physical differences, not a duplicate world ID or a prose name.')
        previous = {x['id']:x for x in a['actors']}
        shifts = {}
        for x in b['actors']:
            k = x['id']
            if k in previous and a['world'] == b['world']:
                tail = (round(a['duration']*fps)-1)/fps
                v = dist(sample(previous[k]['path'],tail,'at'),sample(x['path'],0.,'at'))
                if v > .85:
                    shifts[k] = round(v, 3)
        proof['actor_moves_over_point85m'] = shifts
        if shifts and not b.get('continuity_reason','').strip():
            fail('ACTOR_SHIFT', 'A returning actor changes ground position materially on the jump; elapsed time alone is not blocking.',
                 'Keep the same mark or explain the new physical position in this shot’s continuity_reason. Verify doors and possessions across the gap.')
        if vc and vc in schedule and cue.get('channel') == 'narration':
            v = schedule[vc]
            at = starts[cut]
            x,y = v['first_frame'], v['end_frame_exclusive']
            landing = frames[end]['frame']
            # A J-cut must really cross the picture boundary. A line which starts
            # well into the new scene is legitimate, just not this boundary cue.
            across = cue_scene == old['id'] and x < at < y
            incoming = cue_scene == new['id'] and at <= x <= min(at+round(2*fps),landing+round(fps))
            if not (across or incoming):
                fail('VOICE_TIMING', 'The declared bridge neither spans the cut nor starts near the landing image.',
                     'Bind one cue across the cut or bring it in near the receiving picture; later reflection is not a bridge.')
            proof['voice'] = dict(cue=vc,first_frame=x,end_frame_exclusive=y,
                                  kind='across_cut' if across else 'incoming' if incoming else 'misbound',
                                  playback=v['playback'])
            proof['empty_landing_voice'] = bool(valid_picture and valid_signal and incoming and not b['actors']
                              and b['type'] in ('establish','wide')
                              and y<=at+round(b['duration']*fps))
    return result


def narration_plan(st, narration, data, details, ellipses, experiences, bound):
    """Show where narration returns. Silence and no-VO projects remain valid."""
    scene_order = list(st['scenes'])
    opening = data.get('opening',{})
    intro = set(opening.get('place_vo',()))
    intro.add(opening.get('entry',{}).get('cue'))
    schedule = {p['id']:p for p in bound[-1]} if bound else {}
    fps = bound[0]['fps'] if bound else None
    first_scene = st['scenes'][scene_order[0]]
    early_shot = (bound[3]['shots'][0]['id'] if bound else next(iter(first_scene.get('shots',())),None))
    opening_shot = opening.get('shot',early_shot)
    directions={p['id']:p for p in data['beats']}
    transitions={e['to'] for e in ellipses}
    endings={'resolution','aftermath'}
    def phase(beat):
        return ('resolution' if directions.get(beat,{}).get('rhythm') in endings
                else 'development')
    rows = []
    for item in details:
        k = item['cue']
        info = schedule.get(k)
        shot = info['shot'] if info else st['cues'][k].get('timing',{}).get('shot')
        at_opening = (shot == opening_shot if shot and opening_shot else
                      not any(intro) and item['scene']==scene_order[0])
        lane = 'opening' if k in intro or at_opening else 'after_opening'
        beat=st['cues'][k]['beat']
        rows.append(dict(cue=k,scene=item['scene'],beat=beat,placement=lane,
                         narrative_stage='opening' if lane=='opening' else phase(beat),
                         time_handoff=beat in transitions,purpose=item['purpose'],adds=item['adds'],
                         edit_seconds=[round(info['first_frame']/fps,4),round(info['end_frame_exclusive']/fps,4)] if info else None,
                         playback=info['playback'] if info else None))
    order = {k:i for i,k in enumerate(st['order'])}
    rows.sort(key=lambda p: p['edit_seconds'][0] if p['edit_seconds'] else order[st['cues'][p['cue']]['beat']])
    approach='none' if narration['mode']=='none' else narration.get('approach','unspecified')
    prompts=[]
    if approach=='companion':
        occupied={p['narrative_stage'] for p in rows}
        protected={e['beat'] for e in experiences if e.get('protect_time') or e.get('facts')}
        quiet_frames=[e['quiet_frames'] for e in experiences if 'quiet_frames' in e]
        active=[(r['first_frame'],r['end_frame_exclusive']) for r in schedule.values()]
        # Only structural turns are proposed. Phrase suggestions and prose
        # quality require a read-through. Protected, dialogue-led and quiet
        # beats do not become "missing narration" just because they are quiet.
        ranks={'escalation':0,'uncertainty':1,'discovery':2,'relief':3,'reaction':4,
               'aftermath':0,'resolution':1}
        for part in ('development','resolution'):
            if part in occupied:
                continue
            candidates=[]
            for k in st['order']:
                lead=directions.get(k,{}).get('lead')
                rhythm=directions.get(k,{}).get('rhythm')
                if phase(k)!=part or (rhythm not in ranks and k not in transitions):
                    continue
                if k in protected or lead not in ('visual','environment','action','reaction'):
                    continue
                f=bound[4][k]['frame'] if bound else None
                if f is not None and any(a<=f<b for a,b in (*active,*quiet_frames)):
                    continue
                candidates.append((ranks.get(rhythm,1),order[k],k,f))
            if not candidates:
                continue
            _,_,k,f=min(candidates)
            prompts.append(dict(stage=part,beat=k,scene=st['where'][k]['id'],
                evidence_seconds=round(f/fps,4) if f is not None else None,
                named_change=st['beats'][k]['change'],
                prompt=('Would a fresh motive, relationship detail, memory, or connective context help us follow this turn? '
                        if part=='development'
                        else 'Would a brief personal reflection change what the ending means rather than explain the final image? ') +
                       'Keep the original experience and any deliberate silence. If it would add nothing, leave it unspoken.',
                note='Editorial prompt, not a required VO slot. Confirm actual timing and meaning in the cut.'))
    return dict(approach=approach,cues=rows,
                after_opening=[p['cue'] for p in rows if p['placement']=='after_opening'],
                transition_cues=[p['voice_cue'] for p in ellipses if p.get('voice_cue')],
                companion_prompts=prompts,
                note='Choose what the voice contributes across the story, not the amount of speech. Dialogue-led and silent passages are valid. Scheduled cues are not proof of audible recorded speech.')
