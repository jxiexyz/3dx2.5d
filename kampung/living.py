"""Make the edit show character performance on the existing picture/sound clock."""
from collections import defaultdict
from functools import lru_cache
from math import dist, ceil
from . import character_art, cut_sound, door, facing, gesture, hand_continuity, motion, screenplay, zoom
from .world import World

ARM_ACTIONS = {'call','point','hold','reach_low','reach_hold','startle','sit_down','stand_up','get_up'}


def audit(st, data, bound, required, issue, *, empty_landing_vo=()):
    cfg = data.get('living')
    out = dict(active=required or cfg is not None, tracks=[], events=[], narration=[])
    if cfg is None:
        if required:
            issue('LIVING_REQUIRED','living','This project requires a living-scene plan.',
                  'Declare pivotal motion, timed story events and any deliberately still narration windows.')
        return out

    def flag(code, ident, message, repair):
        issue(code, ident, message, repair)

    if not cfg['tracks'] and not cfg.get('static_intent'):
        flag('LIVING_NO_PERFORMANCE','living','No pivotal performance or deliberate stillness is declared.',
             'Stage a visible action, or explain why staying still is the choice and review that intent.')
    known = set()
    for row in cfg['tracks']:
        ident = row['id']
        if ident in known or row['actor'] not in st['people']:
            flag('LIVING_TRACK_ID',ident,'A track needs a unique ID and real performer.',
                 'Use the performer ID in screenplay.characters.')
        known.add(ident)
    event_rows = {}
    for row in cfg['events']:
        ident = row['id']
        if ident in event_rows:
            flag('LIVING_EVENT_ID',ident,'An event needs a unique ID.','Give this clock event an unambiguous identity.')
        event_rows[ident] = row
    for row in cfg['events']:
        if 'sync' in row and (row['sync']['event'] not in event_rows or row['sync']['event']==row['id']):
            flag('LIVING_CAUSE_REF',row['id'],'A sync point needs a different declared event.',
                 'Use the real event ID for the contact or sound.')
    for row in (*cfg['tracks'], *cfg['events']):
        for q in row.get('after', ()):
            if q['event'] not in event_rows or q['event']==row['id']:
                flag('LIVING_CAUSE_REF',row['id'],'A dependency must refer to a different declared event.',
                     'Reference a real dramatic cue or remove the self-reference.')
    vox = {c['id'] for c in st['cues'].values() if c['channel']=='narration' and c['display']!='written_only'}
    holds = {}
    for row in cfg['holds']:
        cue=row['cue']
        if cue not in vox or cue in holds:
            flag('LIVING_HOLD_ID',cue,'A deliberate narration hold needs one real performed narrator cue.',
                 'Use the narrator cue ID exactly once.')
        holds[cue]=row
    opening=data.get('opening',{})
    place_vo=set(opening.get('place_vo',())) if opening.get('mode')=='place_first' else set()
    out['narration']=[dict(cue=k,hold=holds.get(k),stage='place' if k in place_vo else ('time_bridge' if k in empty_landing_vo else 'performance'))
                      for k in sorted(vox)]
    if not bound:
        return out

    project,cast,raw,treat,beat_frames,schedule=bound
    fps=project['fps']; index,total=cut_sound.clock(treat['shots'],fps)
    world={k:World(v) for k,v in raw.items()}
    scheduled={q['id']:q for q in schedule}
    shots=treat['shots']
    shot_scene={q:s['id'] for s in st['scenes'].values() for q in s.get('shots',())}
    props=hand_continuity.Track(treat,fps,raw,cast)
    doors=door.Track(treat,fps,world)
    present={s['id']:{a['id']:a for a in s['actors']} for s in shots}

    def locate(ref, ident, end=False):
        rec=index.get(ref['shot'])
        at=screenplay.frame_at(ref['t'],fps)
        if rec is None or not 0<=at<(rec[1]+int(end)):
            flag('LIVING_FRAME_REF',ident,'Point does not name a usable frame in a rendered shot.',
                 'Use a real shot and local seconds; only an exclusive interval end may use the exact shot endpoint.')
            return None
        return rec[0]+at

    @lru_cache(maxsize=4096)
    def rig(shot_id,who,frame):
        first,n,s=index[shot_id];a=present[shot_id].get(who)
        if (not a or s['type']=='black' or who==s.get('pov',{}).get('observer')
            or cast[who].get('rig')!='illustrated'):
            return None
        t=(frame-first)/fps;elapsed=frame/fps;w=world[s['world']]
        cam=zoom.view(450,800,s,t,w,cast,elapsed)
        joints,event,_=character_art.joints(w,cast[who],a,t,cam)
        moved,contacts=props.sample(w,s,elapsed)
        door.merge(contacts,doors.sample(w,s,elapsed)[1],s)
        gesture.merge(contacts,s,t,w,elapsed,moved)
        held=contacts.get(who,{})
        if held:hand_continuity.assign(joints,joints['height'],held)
        hip,head=cam.point(joints['hip']),cam.point(joints['head'])
        visible=all(q and -18<=q[0]<=468 and -18<=q[1]<=818 for q in (hip,head))
        return joints,visible,event['act'],held

    def in_shot(frame):
        return next((q for q,(a,n,_) in index.items() if a<=frame<a+n),None)

    def movement(actor,lane,a,b):
        stride=max(1,round(fps*.10))
        result=[]
        for shot_id,(first,n,_) in index.items():
            start=max(a,first);stop=min(b,first+n)
            if stop-start<2:continue
            marks=list(range(start,stop,stride))
            if marks[-1]!=stop-1:marks.append(stop-1)
            posed=[(i,rig(shot_id,actor,i)) for i in marks]
            active=0;actors_max=0.;ranges=[]
            for (i,v),(j,w) in zip(posed,posed[1:]):
                if not v or not w or not v[1] or not w[1]:continue
                p,q=v[0],w[0]
                if lane=='body':
                    value=dist(p['hip'],q['hip'])+.0028*abs(facing.wrap(q['body_yaw']-p['body_yaw']))
                    limit=.13
                elif lane=='head':
                    yaw=lambda x:facing.wrap(x['head_yaw']-x['body_yaw'])
                    value=abs(facing.wrap(yaw(q)-yaw(p)))
                    limit=16.
                else:
                    hand=0 if lane=='left_hand' else 1
                    if hand not in v[3] and hand not in w[3] and not ({v[2],w[2]} & ARM_ACTIONS):
                        continue  # gait arm swing is not a second dramatic gesture
                    local=lambda x:tuple(a-b for a,b in zip(x['hands'][hand],x['chest']))
                    value=dist(local(p),local(q))
                    limit=.12
                speed=value*fps/(j-i)
                if speed>=limit:
                    active+=j-i;actors_max=max(actors_max,speed)
                    if ranges and ranges[-1][1]==i:ranges[-1][1]=j
                    else:ranges.append([i,j])
            if active:result.append(dict(shot=shot_id,changed_frames=active,peak=round(actors_max,3),ranges=ranges))
        return result

    events={}
    for ident,row in event_rows.items():
        kind=row['kind'];a=b=None
        if kind=='cue':
            ref=scheduled.get(row.get('cue'))
            if ref:a,b=ref['first_frame'],ref['end_frame_exclusive']
        elif kind=='sound':
            i=row.get('audio')
            if i is not None and i<len(treat.get('audio',())):
                cue=treat['audio'][i]
                if cue['role']=='fx':
                    a=screenplay.frame_at(cue['start'],fps)
                    b=min(total,screenplay.frame_at(cue['start']+cue.get('duration',total/fps),fps))
        elif row.get('at'):
            a=locate(row['at'],ident)
            if a is None:continue
            sid=row['at']['shot'];w=world[index[sid][2]['world']]
            target=row.get('target');by=row.get('actor')
            if kind=='door':
                act=next((x for x in doors.keys.get((w.data['id'],target),())
                          if x[0]==a and x[4] and x[4]['actor']==by),None)
                if act:b=act[1]
            elif kind in ('pickup','release'):
                track=props.tracks.get((w.data['id'],target))
                key=next(((u,v) for u,v in zip(track['keys'],track['keys'][1:]) if v['frame']==a),None) if track else None
                if key:
                    prior,new=key
                    if ((kind=='pickup' and 'rest' in prior and new.get('holder',{}).get('actor')==by)
                        or (kind=='release' and 'rest' in new and prior.get('holder',{}).get('actor')==by)):
                        b=a
            elif kind=='touch':
                pose=rig(sid,by,a) if by else None
                actor=present[sid].get(by)
                hand=hand_continuity.SIDES.get(row.get('hand'))
                active=props.sample(w,index[sid][2],a/fps)[0] if actor else None
                picked=gesture.targets(actor,(a-index[sid][0])/fps,w,a/fps,active) if actor else {}
                item=picked.get(hand)
                if pose and pose[1] and item and item[1]>=.96 and dist(pose[0]['hands'][hand],item[0])<.019:
                    b=a
            elif kind=='mark':
                actor=present[sid].get(by)
                mark=row.get('mark')
                if actor and mark:
                    root=motion.sample(actor['path'],(a-index[sid][0])/fps,'at')
                    came=[]
                    for old in range(max(0,a-fps*3),a,max(1,fps//6)):
                        prior=in_shot(old)
                        p=present.get(prior,{}).get(by)
                        if p and index[prior][2]['world']==w.data['id']:
                            came.append(motion.sample(p['path'],(old-index[prior][0])/fps,'at'))
                    if dist(root,mark)<=row.get('radius',.17) and any(dist(x,mark)>.28 for x in came):
                        b=a
        if a is None or b is None:
            flag('LIVING_EVENT_UNBOUND',ident,f'The {kind} event has no matching action at that point in the actual edit.',
                 'Bind it to the real scheduled cue, prop change, operated door, or arrived performer.')
            continue
        events[ident]=(a,b)
        out['events'].append(dict(id=ident,kind=kind,first_frame=a,end_frame=b))

    def check_after(row,dependent):
        for dep in row.get('after',()):
            event=events.get(dep['event'])
            if event is None or event[dep.get('edge','start')=='end']>=dependent:
                flag('LIVING_BEFORE_TRIGGER',row['id'],f"Performance begins before or on its prerequisite {dep['event']}.",
                     'Move the response after the real picture, voice or sound that provokes it; use a distinct beat.')

    for row in cfg['events']:
        if row['id'] not in events:continue
        start=events[row['id']][0]
        check_after(row,start)
        if 'sync' in row:
            q=row['sync'];other=events.get(q['event'])
            if not other or abs(start-other[0])>round(q['seconds']*fps):
                flag('LIVING_SYNC',row['id'],'The associated actions do not happen together on the picture clock.',
                     'Precisely align the sound with contact, not an unrelated part of the cut.')

    tracks=[]
    for row in cfg['tracks']:
        k=row['id'];a=locate(row['from'],k);b=locate(row['to'],k,end=True)
        if a is None or b is None:continue
        if b<=a or not shot_scene.get(row['from']['shot']) or shot_scene.get(row['from']['shot'])!=shot_scene.get(row['to']['shot']):
            flag('LIVING_TRACK_TIME',k,'A performance track must advance within one authored scene.',
                 'Split action across actual changes of scene.')
            continue
        for u,v,p in tracks:
            if a<v and u<b and (row['actor'],row['lane'])==(p['actor'],p['lane']):
                flag('LIVING_LANE_CONFLICT',k,f"{p['id']} already owns this performer’s {row['lane']} during this interval.",
                     'Do not animate two intentions through the same limb/body lane; merge, shorten, or choose another lane.')
        tracks.append((a,b,row));check_after(row,a)
        actual=movement(row['actor'],row['lane'],a,b)
        if row['lane']=='body':
            who=row['actor'];stride=max(1,round(fps*.10));sliding=0
            for sid,(base,n,_) in index.items():
                actor=present[sid].get(who)
                if not actor:continue
                start=max(a,base);stop=min(b,base+n)
                for i in range(start,stop-stride,stride):
                    t=(i-base)/fps;u=(i+stride-base)/fps
                    speed=dist(motion.sample(actor['path'],t,'at'),motion.sample(actor['path'],u,'at'))*fps/stride
                    if speed>.22 and all(motion.action_at(actor,x)['act'] not in ('walk','run') for x in (t,u)):
                        sliding+=stride
                    else:sliding=0
                    if sliding>=ceil(.15*fps):break
                if sliding>=ceil(.15*fps):
                    flag('LIVING_IDLE_SLIDE',k,'The root translates under a stationary pose instead of taking steps.',
                         'Keep the body planted until the first step, then use the walk/terrain pose while it travels.')
                    break
                sliding=0
        if sum(q['changed_frames'] for q in actual)<min(ceil(.2*fps),max(2,(b-a)//3)):
            flag('LIVING_STATIC_ACTION',k,'The claimed performance has no sustained visible change in its own rig lane.',
                 'Animate the performer or stage deliberate stillness. Zoom, wind, cut changes and idle drift do not count.')
        out['tracks'].append(dict(id=k,actor=row['actor'],lane=row['lane'],role=row['role'],
                                  start=a,end=b,show=actual,intent=row['intent']))
    for a,b,row in tracks:
        if row['role']=='secondary' and not any(a<v and u<b and p['role']=='primary'
                    and shot_scene[p['from']['shot']]==shot_scene[row['from']['shot']] for u,v,p in tracks):
            flag('LIVING_SECONDARY_ORPHAN',row['id'],'The secondary reaction does not overlap a primary performance.',
                 'Schedule it alongside the main action or identify it as its own beat.')

    first_story={shot: scene for shot,scene in shot_scene.items()}
    for a,b in zip(shots,shots[1:]):
        if (a['world']!=b['world'] or first_story.get(a['id'])!=first_story.get(b['id'])
            or b.get('continuity_reason') or b.get('cut','hard') not in ('hard','match')
            or a['type']=='black' or b['type']=='black'):continue
        start,n,_=index[a['id']]
        actors=present[a['id']];next_actors=present[b['id']]
        for k in actors.keys() & next_actors.keys():
            if cast[k].get('rig')!='illustrated':continue
            x=motion.sample(actors[k]['path'],(n-1)/fps,'at')
            y=motion.sample(next_actors[k]['path'],0.,'at')
            if dist(x,y)>.32:
                flag('LIVING_CUT_JUMP',f"{b['id']}/{k}",f"The same performer jumps {dist(x,y):.2f} m across a continuity cut.",
                     'Match the last/first position. For real elapsed time or a jump cut, state the transition and orient viewers.')
        # A nearly identical setup cannot add a previously absent body in front of
        # the lens as a substitute for a staged entrance. Large angle changes may
        # reveal a person already off-camera; the test makes no occlusion claims.
        start_b=index[b['id']][0];w=world[b['world']]
        c0=zoom.view(450,800,a,(n-1)/fps,w,cast,(start+n-1)/fps)
        c1=zoom.view(450,800,b,0.,w,cast,start_b/fps)
        if dist(c0.eye,c1.eye)<.32 and dist(c0.basis[:2],c1.basis[:2])<.11:
            for k in next_actors.keys()-actors.keys():
                probe=rig(b['id'],k,start_b)
                if probe and probe[1]:
                    flag('LIVING_POP_IN',f"{b['id']}/{k}",'A new performer appears inside a practically unchanged frame.',
                         'Let them enter the frame, establish an offscreen source, use a real cut, or clearly signal elapsed time.')

    for row in out['narration']:
        k=row['cue'];q=scheduled.get(k)
        if not q:continue
        a,b=q['first_frame'],q['end_frame_exclusive']
        actual=set()
        for u,v,p in tracks:
            if p['role']!='primary' or min(v,b)-max(u,a)<2:continue
            for r in movement(p['actor'],p['lane'],max(a,u),min(b,v)):
                for i,j in r['ranges']:actual.update(range(i,j))
        row.update(start=a,end=b,overlap_frames=len(actual))
        if row['hold']:
            at=locate(row['hold']['at'],k)
            who=row['hold']['actor']
            posed=rig(row['hold']['at']['shot'],who,at) if at is not None else None
            if at is None or not a<=at<b or not posed or not posed[1]:
                flag('LIVING_HOLD_UNBOUND',k,'The deliberate hold does not show its performer during this narration.',
                     'Use a real composed frame at the intended reaction, not an empty hold.')
        elif row['stage'] not in ('place','time_bridge') and len(actual)<min(b-a-1,max(3,ceil((b-a)*.35))):
            flag('LIVING_STATIC_VO',k,'Little or no measured primary performance happens during this narration.',
                 'Keep a motivated action playing while VO contributes context, or declare and review a deliberate hold. Preserve protected first-experience cues.')
    return out


def review_rows(report):
    return dict(status='revise', movement='Name what performers actually do before, during and after the voice.',
                continuity='Review entrances/exits, prop and door continuity, and when responses start.',
                holds_checked=[r['cue'] for r in report['narration'] if r['hold']])


def assess(review, report, issue):
    if not report['active']:return
    row=review.get('living_readthrough')
    expected={r['cue'] for r in report['narration'] if r['hold']}
    if not row or set(row['holds_checked'])!=expected:
        issue('LIVING_READTHROUGH','living','No matching living-scene read-through and hold review.',
              'Use the review template; also watch the real preview for motion, motivation and continuity.')
    elif row['status']=='revise':
        issue('LIVING_REVIEW_REVISION','living','The living-scene reviewer flagged a revision.',
              'Revise the staging, timing or hold and review the resulting cut.')
