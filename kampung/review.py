"""Checks structural continuity, composition and text without rating artistic taste."""
import math
from .zoom import view as shot_view,audit as audit_zoom
from .motion import sample
from .world import World
from .captions import measure_lines
from .caption_karaoke import STYLE as KARAOKE
from .model import write
from .pose_checks import boundary_pose
from .poses import active,MOTIONS,pose
from .composition import anchor
from .terrain_motion import entries_through_walls
from .facing import wrap
from .dressing import concern as dressing_concern
from . import ghost, place

def issues(project,cast,worlds,treat,schedule=None):
    warns=[]; locations={k:World(v) for k,v in worlds.items()}
    shots=treat['shots']
    karaoke=project.get('caption_style')==KARAOKE
    from .hand_continuity import Track
    track=Track(treat,project['fps'],worlds,cast) if treat.get('continuity',{}).get('props') else None
    caption_bridge={}
    for row in schedule or ():
        plan=row.get('caption_spans',[])
        if len(plan)<2:continue
        window=(row['end_frame_exclusive']-row['first_frame'])/project['fps']
        for j,span in enumerate(plan):
            caption_bridge[(span['shot'],span['index'])]=(window,j==0)
    def add(s,code,msg):warns.append(dict(shot=s['id'],code=code,message=msg))
    if shots[0]['type'] not in ('establish','wide'):
        add(shots[0],'OPEN_WITH_PLACE','Confirm first shot establishes the place before any close-up.')
    previous=None; on=0.
    for s in shots:
        dur=s['duration']; world=locations[s['world']]
        for code,msg in place.concerns(world,s,cast,on):add(s,code,msg)
        if world.dressing:
            for code,msg in dressing_concern(world,s,cast,on):add(s,code,msg)
        # Advisory only: if a builder opted into vegetation on a managed
        # exterior, do not mistake far-away planted coordinates for a useful
        # foreground reference. Unplanted or intentionally swept sites stay valid.
        setting=world.data.get('setting',{})
        if (project.get('renderer')=='threejs' and project.get('settlement_gate') and
                world.cover and world.cover.grass is not None and world.cover.patches and
                setting.get('context') in ('village','home','forest','mountain') and
                (s['type']=='establish' or s.get('coverage',{}).get('purpose')=='place')):
            from .ground_cover import near_cover_in_frame
            if not any(near_cover_in_frame(world.cover,shot_view(342,608,s,t,world,cast,on+t))
                       for t in (dur*.24,dur*.50,dur*.76)):
                add(s,'GROUND_COVER_DISTANT','Authored short grass may read as bare at phone size: no sizeable near blade projects in the lower frame. Check the actual proof still and reverse; move a measured clump beside the entrance or trail if growth belongs there. A bare foreground can be intentional.')
        cues=s.get('captions',[])
        for i,cap in enumerate(cues):
            duration,first=caption_bridge.get((s['id'],i),(cap['end']-cap['start'],True))
            if not first:continue
            crowded=not karaoke and len(measure_lines(cap['text'],1080))>2
            if crowded or len(cap['text'])/duration>project['caption_limit_cps']:
                add(s,'CAPTION_LOAD','Caption is a fast or long read; cut text or hold it longer.')
        actors={a['id']:a for a in s['actors']}
        for hc in (o for o in world.objects.values() if o['kind']=='house'):
            x,z=hc['at']; wd,dep,h=hc.get('dimensions',[3.5,2.6,2.45])
            for j in range(12):
                cx,cy,cz=shot_view(1080,1920,s,dur*j/11,world,cast,on+dur*j/11).eye
                if abs(cx-x)<wd*.5+.32 and abs(cz-z)<dep*.5+.32 and cy<hc.get('rise',.15)+h+wd*.27:
                    add(s,'CAMERA_INSIDE_HOUSE',f"Camera enters {hc['id']}; edit the keyframes or place the building away from camera.")
                    break
        if previous and previous['world']==s['world'] and not s.get('continuity_reason'):
            for a in previous['actors']:
                if a['id'] in actors:
                    p,q=a['path'][-1]['at'],actors[a['id']]['path'][0]['at']
                    if math.dist(p,q)>.85:add(s,'ACTOR_JUMP',f"{a['id']} shifts {math.dist(p,q):.2f} m off-cut without a reason.")
                    ba,bb=boundary_pose(a,True),boundary_pose(actors[a['id']])
                    if ba!=bb:add(s,'POSE_JUMP',f"{a['id']} changes rest/support across the cut ({ba[0]} → {bb[0]}). Show the transition or document the ellipsis.")
                    if cast[a['id']].get('rig')=='illustrated' and math.dist(p,q)<=.85:
                        from .character_art import joints
                        h=previous['duration']; prev_on=on-round(h*project['fps'])/project['fps']
                        to=shot_view(1080,1920,previous,h,world,cast,prev_on+h)
                        after=shot_view(1080,1920,s,0.,world,cast,on)
                        before_j,_,_=joints(world,cast[a['id']],a,h,to)
                        after_j,_,_=joints(world,cast[a['id']],actors[a['id']],0.,after)
                        change=abs(wrap(after_j['body_yaw']-before_j['body_yaw']))
                        if change>81.:
                            add(s,'BODY_HEADING_ACROSS_CUT',f"{a['id']} changes world heading {change:.0f}° across the cut. Keep the same heading for a reverse, show a turn, or write a time-ellipse reason.")
        for person in actors.values():
            for building in entries_through_walls(world,person,dur):
                add(s,'STILT_WALL_CROSSING',f"{person['id']} crosses {building} outside its doorway.")
            for a,b in zip(person['path'],person['path'][1:]):
                dt=b['t']-a['t']; speed=math.dist(a['at'],b['at'])/dt
                if speed>3.0:add(s,'FAST_GROUND_TRAVEL',f"{person['id']} moves {speed:.1f} m/s; confirm intention and contact.")
            for k in person['acting']:
                if k['act'] in ('point','call') and not k.get('target'):
                    add(s,'ACTING_TARGET',f"{person['id']} {k['act']}: specify who/what receives the gesture.")
        if s.get('focus'):
            visible=0; clipped=0
            for u in (.10,.33,.57,.83):
                t=dur*u;c=shot_view(1080,1920,s,t,world,cast,on+t)
                if s['focus'] in actors:
                    x,z=sample(actors[s['focus']]['path'],t,'at')
                    y=world.path_support((x,z))
                    tall=cast[s['focus']]['height']
                    person=actors[s['focus']]
                    if ghost.is_ghost(cast[s['focus']]):
                        aa=ghost.anchors(world,cast[s['focus']],person,t,on+t)
                        lo=c.point(aa['base']);hi=c.point(aa['crown'])
                    elif active(person,t)[0] in MOTIONS:
                        joints=pose(world,cast[s['focus']],person,t,c)
                        lo=c.point(joints['hip']);hi=c.point(joints['head'])
                    else:
                        lo=c.point((x,y,z));hi=c.point((x,y+tall,z))
                    if lo and hi and (.04*1080<hi[0]<.96*1080) and (hi[1]>=0 and lo[1]<=1920):
                        visible+=1
                    elif hi and 0<hi[0]<1080 and 0<hi[1]<1920 and s['type'] in ('medium','ots','reverse','insert','reveal'):
                        # A deliberate close shot may crop feet, not the head.
                        visible+=1;clipped+=1
                else:
                    moved=track.sample(world,s,on+t)[0] if track else {}
                    o=moved.get(s['focus'],world.objects[s['focus']])
                    x,z=o['at']; y=o.get('height',1.)
                    if o['kind']=='authored':
                        p=c.point(anchor(world,o,s.get('focus_part'),on+t))
                    else:
                        p=c.point(world.bell_tip(o,t) if o['kind']=='bell' else (x,y*.64,z))
                    if p and .04*1080<p[0]<.96*1080 and .035*1920<p[1]<.94*1920:visible+=1
            if visible<3:add(s,'FOCUS_NOT_FRAMED',f"Focus {s['focus']} is obscured by crop or outside the sampled projection; inspect decoded frame.")
        previous=s;on+=round(s['duration']*project['fps'])/project['fps']
    return warns

def zoom_audits(project,cast,worlds,treat):
    warns=[]; data=[]; locations={}; clock=0.; fps=project['fps']
    for s in treat['shots']:
        if 'zoom' in s:
            key=s['world']
            if key not in locations:locations[key]=World(worlds[key])
            left,report=audit_zoom(s,locations[key],cast,project,clock)
            warns.extend(dict(shot=s['id'],code=code,message=msg) for code,msg in left)
            data.append(report)
        clock+=round(s['duration']*fps)/fps
    return warns,data

def write_report(ep,plan,warnings,reviewed=False,dressing=None,dialogue=None,zooms=None,povs=None,directions=None,screenplay=None,settings=None,continuity=None,coverage=None,caption_timing=None,narrative_edit=None,sound_direction=None,set_direction=None,settlement=None,routes=None,takes=None,crowds=None,set_activity=None,depth_focus=None):
    report=dict(schema_version=1,source_hash=plan['source_hash'],frames=plan['frames'],
          warnings=warnings,manual_approval=reviewed,limitations="Samples check coordinates/continuity, not semantics, occlusion, lip sync or visual taste.")
    if settings:report['settings']=settings
    if continuity:report['continuity']=continuity
    if dressing:report['dressing']=dressing
    if zooms:report['zooms']=zooms
    if povs:report['pov']=povs
    if directions:report['direction']=directions
    if coverage:report['coverage']=coverage
    if caption_timing:report['caption_timing']=caption_timing
    if screenplay:report['screenplay']=screenplay
    if narrative_edit:report['narrative_edit']=narrative_edit
    if set_direction: report["set_direction"]=set_direction
    if set_activity: report["set_activity"]=set_activity
    if settlement:report["settlement"]=settlement
    if routes:report["route_continuity"]=routes
    if takes:report['takes']=takes
    if crowds:report['crowds']=crowds
    if sound_direction:report['sound_direction']=sound_direction
    if depth_focus:report['depth_focus']=depth_focus
    if dialogue:
        report['dialogue']=dialogue
        report['limitations']+=' Dialogue checks do not infer phonemes or certify synchronization.'
    write(ep/'build'/'review.json',report)
    out=["# Kampung Senja review notes","",
         "Checks cover opening geography, focus and framing, visible contacts, routes, cut continuity, and caption pacing.",
         "Watch the decoded export. Check eyelines, pointing, named props, spatial shape, foot placement, portrait edges and imported sound.",
         "Automated review cannot determine who or what a viewer recognizes.",""]
    out.extend(f"- {w['shot']} · {w['code']}: {w['message']}" for w in warnings)
    if depth_focus:
        out.extend(['','## Lens focus (not camera motion)'])
        for row in depth_focus:
            out.append(f"- {row['shot']}: {row['profile']}; {row['auto'] or 'manual'}; inspect foreground edge and held subject at phone size.")
            for cue in row['racks']:
                out.append(f"  - {cue['at']:.2f}s → {cue['target'].get('id',cue['target']['kind'])} ({cue['reason']}).")
    if sound_direction:
        out.extend(['','## Sound direction',sound_direction['intent']])
        out.extend(f"- {r['id']} · {r['function']}: {r['intent']}" for r in sound_direction['cues'])
        out.extend(f"- {r['id']} · {r['kind']} at frames {r['first_frame']}–{r['end_frame_exclusive']}: {r['intent']}"
                   for r in sound_direction['windows'])
        if sound_direction['repeated_stinger_assets']:
            out.append('Review reuse of the same stinger asset; repeating the signal can teach the timing. A recurring motif can still be intentional.')
    if settings:
        out.extend(['','## Geography and landmarks'])
        for key,entry in settings.items():
            cues=', '.join(entry['cues']) or 'not set'
            route=', '.join(entry['route']) or 'not set'
            out.append(f"- {key}: {entry['landmark']} ({entry['context']}); cues: {cues}; route: {route}.")
    if settlement:
        out.extend(['','## Inhabited place proof',
                    'Check actual visibility in the contact sheet; roof and wall projection does not rate art.'])
        for row in settlement:
            homes=', '.join(q['id'] for q in row['candidates']) or 'no qualifying building'
            out.append(f"- {row['shot']} · frame {row['episode_frame']}: {homes}.")
    if set_activity:
        out.extend(['','## Lived-in place and circulation',
                    'This is projected prop evidence, not a guarantee of picture legibility or occupancy. Check the stills.'])
        for row in set_activity['views']:
            out.append(f"- {row['shot']} at {row['t']:.2f}s: {row['why']}")
            if life:=row.get('life'):
                out.append(f"  - {life['condition']}: {life['why']}")
            for mark in row.get('moments',()):
                candidates=', '.join(f"{a['id']} ({a['act']})" for a in mark['residents']
                                      if a['projected_candidate']) or 'no projected resident'
                out.append(f"  - Episode {mark['episode_t']:.3f}s: {mark['why']} ({candidates})")
            for group in row['groups']:
                evidence=', '.join(e['evidence'] for e in group['evidence'] if e['candidate']) or 'none in framing'
                out.append(f"  - {group['id']}: {group['function']} ({evidence})")
    if dressing:
        out.extend(['','## Contextual set dressing'])
        for world,entries in dressing.items():
            out.append(f"- {world}: "+', '.join(e['item'] for e in entries))
    if dialogue:
        out.extend(['','## Local dialogue and visemes'])
        out.extend(f"- {q['shot']} · {q['speaker']} · {q['mode']}" for q in dialogue)
    if zooms:
        out.extend(['','## Locked optical zoom'])
        out.extend(f"- {q['shot']} · {q['target']['id']} · {q['ratio']:.2f}×" for q in zooms)
    if takes:
        out.extend(['','## Unbroken camera takes'])
        for q in takes:
            out.append(f"- {q['shot']}: "+' → '.join(f"{m['purpose']} at {m['t']:.2f}s" for m in q['stages']))
    if crowds:
        out.extend(['','## Background extras'])
        for q in crowds:
            out.append(f"- {q['shot']}: "+', '.join(f"{g['id']} ({g['count']})" for g in q['groups']))
    if povs or directions:
        out.extend(['','## POV and camera direction'])
        out.extend(f"- {q['shot']}: {q['intent']}" for q in [*(povs or []),*(directions or [])])
    if coverage:
        out.extend(['','## Picture coverage and listener timing'])
        for q in coverage:
            subject=q['watch']['id'] if q['watch'] else 'not designated'
            speakers=', '.join(d['speaker'] for d in q['dialogue']) or 'none'
            out.append(f"- {q['shot']}: watch {subject}; dialogue: {speakers}. "+(q['rehearsal_option'] or 'Review picture intent.'))
    if caption_timing:
        out.extend(['','## Three-word caption timing',caption_timing['notes']])
        out.extend(f"- {q['shot']}: {q['authored_groups']} authored, {q['estimated_groups']} estimated groups." for q in caption_timing['shots'])
    if not warnings:out.append("- No warnings from automated checks.")
    (ep/'build'/'review.md').write_text('\n'.join(out)+'\n',encoding='utf-8')
    return report
