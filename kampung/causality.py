"""Audit authored dramatic reasons and conversational hand-offs, not prose quality."""
from collections import defaultdict
from itertools import groupby

PICTURE_LEADS = {'visual', 'environment', 'action', 'reaction'}


def audit(st, data, beats, scenes, bound, required, issue):
    spec = data.get('causality')
    out = dict(active=required or spec is not None, drivers=[], topic_transitions=[])
    if spec is None:
        if required:
            issue('CAUSALITY_REQUIRED', 'causality', 'This project requires a dramatic causality review.',
                  'Write narrative.causality with pivotal actions and any dialogue topics; do not invent a driver for every shot.')
        return out

    order = {k: i for i, k in enumerate(st['order'])}
    frames = bound[4] if bound else {}
    scheduled = {c['id']: c for c in bound[5]} if bound else {}
    dialogue = {k: c for k, c in st['cues'].items()
                if c['channel'] == 'dialogue' and c['display'] != 'written_only'}
    shots = {shot: i for i, shot in enumerate(k for row in st['scenes'].values() for k in row.get('shots', ()))}

    def source(row, owner):
        """Resolve the authentic presentation point, not what a narrator says happened."""
        k, channel = row['beat'], row['channel']
        lead = beats.get(k, {}).get('lead')
        raw = st['beats'].get(k, {})
        cue_id = row.get('cue')
        if channel == 'dialogue':
            valid = (cue_id in dialogue and dialogue[cue_id]['beat'] == k)
        elif channel == 'picture':
            valid = lead in PICTURE_LEADS and cue_id is None
        elif channel == 'sound':
            valid = lead == 'sound' and raw.get('sound_binding', {}).get('role') == 'fx' and cue_id is None
        else:
            valid = lead == 'silence' and cue_id is None
        if k not in order or not valid or ('interrupt' in row and channel != 'dialogue'):
            issue('CAUSAL_SOURCE', owner,
                  f'{k} does not provide the claimed authentic {channel} trigger.',
                  'Point to the real visible action, dedicated effect, genuine pause, or performed character cue, not narrator explanation.')
            return None
        proof = dict(beat=k, channel=channel, scene=st['where'][k]['id'],
                     story_seconds=st['clock'][k])
        if cue_id:
            proof['cue'] = cue_id
        if bound:
            if channel == 'dialogue':
                q = scheduled.get(cue_id)
                if q is None:
                    issue('CAUSAL_SOURCE', owner, f'Dialogue cue {cue_id} has no timed performance window.',
                          'Bind it to the actual recording or caption rehearsal, not written-only dialogue.')
                    return None
                proof.update(frame=q['first_frame'],
                             ready_frame=q['first_frame'] + 1 if 'interrupt' in row else q['end_frame_exclusive'])
            else:
                frame = frames[k]['frame']
                ready = frame
                if channel == 'silence':
                    fps = bound[0]['fps']
                    ready += max(1, round(raw.get('evidence', {}).get('hold', 0) * fps))
                    if any(line['first_frame'] < ready and line['end_frame_exclusive'] > frame
                           for line in scheduled.values()):
                        issue('CAUSAL_SILENCE_COVERED', owner, f'Timed speech covers the intended silence at {k}.',
                              'Reserve a real gap in performed speech for the absence or reaction to register.')
                proof.update(frame=frame, ready_frame=ready)
        return proof

    drivers = set()
    for row in spec['drivers']:
        k = row['beat']
        if k in drivers or k not in order:
            issue('CAUSAL_DRIVER_ID', k, 'A driver must refer once to an existing screenplay beat.',
                  'Keep one pivotal action or discovery review per actual beat.')
            continue
        drivers.add(k)
        raw = st['beats'][k]
        scene = st['where'][k]['id']
        want = {w['actor']: w['goal'] for w in scenes.get(scene, {}).get('wants', ())}
        actor, timing_cue = row.get('actor'), row.get('at_cue')
        if beats.get(k, {}).get('lead') == 'narration':
            issue('CAUSAL_NARRATOR_PATCH', k, 'A narrator-led beat cannot stand in for the pivotal action or reaction.',
                  'Stage the moment as an authentic choice, discovery, exchange, sound or silence; keep additive VO elsewhere.')
        if ((actor is not None and actor not in st['where'][k]['cast'])
                or ('choice' in raw and actor is None)):
            issue('CAUSAL_ACTOR', k, 'A declared choice needs a decision-maker from this scene’s cast.',
                  'Connect the action to the person making it, not an offstage explanation.')
        if timing_cue and (timing_cue not in dialogue or dialogue[timing_cue]['beat'] != k
                           or (actor and dialogue[timing_cue]['speaker'] != actor)):
            issue('CAUSAL_ACTION_CUE', k, 'The action cue must be performed dialogue in this beat by the relevant actor.',
                  'Correct the cue or omit it to use the beat’s actual evidence frame.')
            timing_cue = None
        action_frame = (scheduled.get(timing_cue, {}).get('first_frame') if timing_cue
                        else frames.get(k, {}).get('frame'))
        mode, trigger = row['presentation'], row.get('trigger')
        proof = None
        if mode == 'established':
            if trigger or raw['because']:
                issue('CAUSAL_UNEXPLAINED_DRIVER', k, 'An established action cannot stand in for a declared prior cause.',
                      'Link a real prior cause or use established only for a genuine opening routine or independent action.')
        elif not trigger:
            issue('CAUSAL_UNEXPLAINED_DRIVER', k, 'This consequential moment has no declared trigger.',
                  'Name the earlier beat that provokes the action and link it in screenplay.because.')
        else:
            proof = source(trigger, k)
            if trigger['beat'] not in raw['because']:
                issue('CAUSAL_DRIVER_LINK', k, f"{trigger['beat']} is not a direct screenplay cause of this beat.",
                      'Make the existing because graph describe the direct cause; a nearby shot is not a reason by itself.')
            if proof:
                earlier = order[proof['beat']] < order[k]
                if mode == 'withheld':
                    if (earlier or not row.get('orientation')
                        or (bound and action_frame is not None and proof['frame'] <= action_frame)):
                        issue('CAUSAL_WITHHELD', k, 'A withheld cause must be shown later and have an explicit way to orient the viewer.',
                              'Describe what the first image deliberately withholds and how the later reveal makes the action readable.')
                elif not earlier or (bound and action_frame is not None and proof['ready_frame'] > action_frame):
                    issue('CAUSAL_TRIGGER_TOO_LATE', k, f"The audience encounters {proof['beat']} after the action needs it.",
                          'Show/hear the source earlier; if the edit deliberately withholds it, document a nonlinear orientation.')
        follow = row.get('consequences_in', ())
        for later in follow:
            if later not in order or k not in st['beats'][later]['because']:
                issue('CAUSAL_CONSEQUENCE_LINK', k, f'{later} does not directly follow from this action in the screenplay.',
                      'A downstream beat must actually depend on this choice or discovery; use the same-beat change for an immediate payoff.')
        out['drivers'].append(dict(beat=k, scene=scene, actor=actor, scene_want=want.get(actor),
                                   routine=row['routine'], why_now=row['why_now'], result_kind=row['result'],
                                   trigger=proof, presentation=mode, orientation=row.get('orientation'),
                                   consequences_in=list(follow), action_frame=action_frame,
                                   screenplay_change=raw['change']))

    for k in st['order']:
        if 'choice' in st['beats'][k] and k not in drivers:
            issue('CAUSAL_CHOICE_UNREVIEWED', k, 'A declared screenplay choice has no dramatic reason in causality.',
                  'Review this genuine decision, or remove the choice label if it is only an ordinary connective action.')

    # Only check what was explicitly registered as a fact and already known
    # before this beat. A shared fact can still have a dramatic function.
    by_beat = defaultdict(list)
    for c in dialogue.values():
        if c.get('asserts') and c.get('listener'):
            by_beat[c['beat']].append(c)
    known = {a: {k for k, fact in st['facts'].items() if a in fact['known_to']} for a in st['people']}
    timeline = sorted(st['order'], key=st['clock'].__getitem__)
    for _, tick in groupby(timeline, key=st['clock'].__getitem__):
        simultaneous = list(tick)
        for beat in simultaneous:
            for c in by_beat[beat]:
                shared = sorted(set(c['asserts']) & known[c['listener']] & known[c['speaker']])
                if shared:
                    issue('CAUSAL_SHARED_EXPOSITION', c['id'], 'Both characters already know: '+', '.join(shared)+'.',
                          'Cut learned-fact exposition unless this repetition has a live purpose (e.g. pressure or disagreement); record that in the existing line read-through.',
                          'review')
        for beat in simultaneous:
            for learn in st['beats'][beat].get('learn', ()):
                if learn['via'] != 'infer':
                    known[learn['actor']].add(learn['fact'])

    topics = {}
    for row in spec['topics']:
        cue = row['cue']
        if cue not in dialogue or cue in topics:
            issue('CAUSAL_TOPIC_CUE', cue, 'Assign topics once and only to performed character dialogue.',
                  'Do not assign a subject to narration, physical acting, or written-only prompts.')
            continue
        topics[cue] = row['thread']
    for cue in sorted(dialogue.keys() - topics.keys()):
        issue('CAUSAL_TOPIC_UNTAGGED', cue, 'This performed dialogue has no identified conversation thread.',
              'Use the real conversational subject, retaining the same ID for replies that belong to it.')

    def cue_order(c):
        q = c.get('timing', {})
        cut = shots.get(q.get('shot'), len(shots))
        planned = (order[c['beat']], cut, q.get('start', 0))
        actual = scheduled.get(c['id'], {}).get('first_frame')
        return ((actual,) + planned) if actual is not None else planned

    changes = {}
    grouped = defaultdict(list)
    for c in sorted(dialogue.values(), key=cue_order):
        grouped[st['where'][c['beat']]['id']].append(c)
    for local in grouped.values():
        for before, after in zip(local, local[1:]):
            a, b = before['id'], after['id']
            if a in topics and b in topics and topics[a] != topics[b]:
                changes[(a, b)] = (before, after)

    bridges = {}
    for row in spec['topic_bridges']:
        pair = (row['from'], row['to'])
        if pair in bridges or pair not in changes:
            issue('CAUSAL_TOPIC_BRIDGE_ORPHAN', pair[1], 'A bridge must refer to an actual adjacent subject switch in the same scene.',
                  'Connect the correct adjacent performed cues, or merge subjects that are not really changing.')
            continue
        bridges[pair] = row

    for (a, b), (before, after) in changes.items():
        bridge = bridges.get((a, b))
        proof = None
        if not bridge:
            issue('CAUSAL_TOPIC_JUMP', b, f'Dialogue jumps from {topics[a]} to {topics[b]} with no bridge after {a}.',
                  'Give the turn a preceding action, line, environment cue, or meaningful silence that makes this subject arise now.')
        else:
            proof = source(bridge['source'], b)
            if proof:
                q = order[proof['beat']]
                from_frame = scheduled.get(a, {}).get('first_frame')
                to_frame = scheduled.get(b, {}).get('first_frame')
                if (proof['scene'] != st['where'][after['beat']]['id']
                    or not order[before['beat']] <= q <= order[after['beat']]
                    or proof.get('cue') == b
                    or (bound and from_frame is not None and to_frame is not None
                        and (proof['frame'] < from_frame or proof['ready_frame'] > to_frame))):
                    issue('CAUSAL_TOPIC_BRIDGE_TIMING', b, f"The bridge {proof['beat']} is not experienced between these two topics.",
                          'Show the prompt before the new line, or stage an interruption after the preceding source has actually begun.')
        out['topic_transitions'].append(dict(previous=a, cue=b, from_thread=topics[a], to_thread=topics[b],
                                             source=proof, reason=bridge['reason'] if bridge else None))
    return out


def review_rows(report):
    return dict(
        drivers=[dict(beat=x['beat'], status='revise',
                      routine='Name what would still happen without the plot.',
                      first='Identify the actual cue the viewer experiences, including what stays hidden.',
                      why_now='Explain why this character acts now rather than later.',
                      consequence='Say what changes and which later action it causes, if any.')
                 for x in report['drivers']],
        topic_bridges=[dict(cue=x['cue'], status='revise',
                            notes='Read adjacent lines and their staged bridge; remove exposition that both characters know.')
                       for x in report['topic_transitions']])


def assess(review, report, issue):
    if not report['active']:
        return
    got = review.get('causal_readthrough', {})
    if 'causal_readthrough' not in review:
        issue('CAUSAL_READTHROUGH_REQUIRED', 'causality', 'No structured causality read-through is recorded.',
              'Review routine, authentic trigger, why now, and consequence; read each conversation switch in context.')
        return
    for key, proof, ident in (('drivers', 'drivers', 'beat'), ('topic_bridges', 'topic_transitions', 'cue')):
        authored = {x[ident] for x in report[proof]}
        checked = [x[ident] for x in got[key]]
        if set(checked) != authored or len(checked) != len(set(checked)):
            issue('CAUSAL_REVIEW_COVERAGE', key, 'Each pivotal action and actual topic switch needs exactly one review.',
                  'Use the generated review packet; do not sign for unrelated beats or missing transitions.')
        for row in got[key]:
            if row['status'] == 'revise':
                issue('CAUSAL_REVIEW_REVISION', row[ident], 'The editorial read-through identified a motivation or topic problem.',
                      'Revise the script/staging and review the actual cause-and-effect again.')
