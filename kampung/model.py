"""Versioned, human-readable episode files and an explicit reviewed timeline."""
from pathlib import Path
import hashlib
import json
import math
import re
from jsonschema import Draft202012Validator
from .style import ROOT,json_read
from .camera import Camera
from .motion import sample
from .pose_checks import furniture,actor_checks
from .composition import check_objects,check_overlays
from .stilt_stage import checks as check_stilt
from .facing import check_actor as check_facing
from .world import World
from .dressing import check_shot as check_dressing
from .bilik import check_shot as check_bilik
from . import timber
from . import ghost, place, ghost_stage

FILES=("project.json","cast.json","worlds.json","treatment.json","story.md")


class FocusTreatment(dict):
    """Authored mapping plus load-time, non-serialized focus binding."""

def write(path, value):
    path=Path(path); path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding='utf-8')

def untouched_story(ep):
    """Do not overwrite authored work; recognize the previous blank starter as well."""
    try:
        draft=(ep/'story.md').read_text(encoding='utf-8')
    except FileNotFoundError:
        return False
    legacy='# Ganti dengan cerita asli\n\nTulis dulu tempat, tujuan tokoh, perubahan dan petunjuk visual.\n'
    return draft in (legacy,(ROOT/'templates/empty/story.md').read_text(encoding='utf-8'))

def episode(id, root=ROOT):
    if not re.fullmatch(r"[a-z][a-z0-9_-]{0,48}",id):raise ValueError("invalid episode ID")
    parent=Path(root)/"episodes"; path=parent/id
    if path.resolve()!=path.absolute() or parent.is_symlink():
        raise ValueError("episode path must be local and must not be symlinked")
    return path

def private_file(ep,p):
    p=Path(p)
    child=ep/p
    if p.is_absolute() or child.resolve()!=child.absolute() or not child.is_file():
        raise ValueError(f"missing file or symlink not allowed: {p}")
    return child

def validate(schema,value):
    sc=Draft202012Validator(json_read(ROOT/"schemas"/(schema+'.schema.json')))
    for e in sc.iter_errors(value):
        loc=".".join(str(k) for k in e.absolute_path) or "root"
        raise ValueError(f"{schema}.{loc}: {e.message}")

def source_hash(ep):
    h=hashlib.sha256()
    for f in FILES:
        h.update(f.encode()+b"\0"+private_file(ep,f).read_bytes()+b"\0")
    for name in ('editorial.json','dialogue.json','screenplay.json','narrative.json','script-review.json','components.json','ghost-species.json'):
        opt=ep/name
        if opt.exists() or opt.is_symlink():
            h.update(name.encode()+b"\0"+private_file(ep,name).read_bytes()+b"\0")
    from .environment_materials import contact_digest
    raw_worlds=json_read(ep/'worlds.json')
    h.update(contact_digest(raw_worlds))
    from .object_materials import contact_digest as native_material_digest
    local_components=ep/'components.json'
    h.update(native_material_digest(raw_worlds,json_read(local_components) if local_components.is_file() else {}))
    cast=json_read(ep/'cast.json')
    if any(a.get('illustration',{}).get('version')=='organic_v2' for a in cast):
        h.update(b"kitkampung:organic-illustration-2\0")
    if any(a.get('illustration',{}).get('version')=='manhwa_v3' for a in cast):
        h.update(b"kitkampung:manhwa-vector-art-3.2\0")
    if any(a.get('illustration',{}).get('version')=='manhwa_v3_source' for a in cast):
        h.update(b"kitkampung:manhwa-source-bound-fullbody-1\0")
    if any(a.get('illustration',{}).get('version')=='manhwa_v8' for a in cast):
        h.update(b"kitkampung:manhwa-v8-source-vector-1\0")
    if any(a.get('illustration',{}).get('version')=='kampung_riso' for a in cast):
        from .kampung_riso_vectors import SOURCE
        h.update(b"kitkampung:riso-source-vector-1\0"+hashlib.sha256(SOURCE.read_bytes()).digest())
    if json_read(ep/"project.json").get("renderer")=="threejs":
        # Reopens old prototype approvals without falsely treating its 3-D
        # human bodies as the reviewed hybrid picture. Legacy hashes stay put.
        h.update(b"kitkampung:threejs/hybrid-picture-1\0")
    treatment=json_read(ep/'treatment.json')
    if any('focus_depth' in s for s in treatment['shots']):
        h.update(b'kitkampung:depth-of-field-1\0')
    for cue in treatment.get('audio',[]):
        p=private_file(ep,cue["file"])
        h.update(cue['file'].encode()+b"\0")
        with p.open('rb') as fd:
            for block in iter(lambda:fd.read(65536),b""):h.update(block)
    return h.hexdigest()

def keys(track, duration, label, zero=True):
    ts=[k['t'] for k in track]
    if (zero and ts[0]!=0) or any(b<=a for a,b in zip(ts,ts[1:])) or ts[-1]>duration+1e-8:
        raise ValueError(f"{label}: time keys must begin at zero, rise strictly, end within shot")

def ids(items,label):
    d={i["id"]:i for i in items}
    if len(d)!=len(items):raise ValueError(f"{label}: IDs must be unique")
    return d

def load(ep):
    for f in FILES: private_file(ep,f)
    vals=[]
    for f in FILES[:-1]:
        v=json.loads((ep/f).read_text(encoding='utf-8'),parse_constant=lambda p: (_ for _ in ()).throw(ValueError(f"{f}: disallowed {p}")))
        validate(f[:-5],v);vals.append(v)
    if not (ep/"story.md").read_text(encoding='utf-8').strip():
        raise ValueError("story.md is empty")
    project,cast,worlds,treat=vals
    from .components import resolve as resolve_components
    worlds=resolve_components(ep,worlds,treat,project['fps'])
    from . import object_materials
    for w in worlds:
        for o in w.get('objects',()):
            if o['kind']!='authored':continue
            for part in o['parts']:
                if 'finish' in part:
                    try:object_materials.material(part['finish'])
                    except ValueError as err:raise ValueError(f'{w["id"]}/{o["id"]}/{part["id"]}: {err}') from err
    project.pop('studio_gate',None)  # Deprecated project marker from older episodes; never rewrite their source.
    karaoke=project.get('caption_style')=='karaoke_3'
    if any('apparition' in a for s in treat['shots'] for a in s['actors']):
        from .narrative import enabled
        if not enabled(ep,project):
            raise ValueError('authored apparition staging requires the cinematic script gate')
    check_overlays(cast)
    cast=ids(cast,'cast'); worlds=ids(worlds,'worlds')
    if any(a.get('ghost',{}).get('species') for a in cast.values()) or (ep/'ghost-species.json').exists() or (ep/'ghost-species.json').is_symlink():
        from .ghost_registry import Registry
        Registry.load(ep).verify_cast(cast)
    from .performance import compile_links
    compile_links(treat,cast,project['fps'])
    facing_worlds={}
    bilik_worlds=set()
    three=project.get('renderer')=='threejs'
    if project.get('settlement_gate') and not three:
        raise ValueError('settlement_gate requires project.renderer: threejs')
    from . import set_direction,three_settlement,route_continuity,set_activity
    for w in worlds.values():
        set_activity.check(w)
        if w.get('signage') and not three:
            raise ValueError(f"{w['id']}: world signage requires project.renderer: threejs")
        native_ground=any('paving' in r or r.get('worn') or r.get('endings') for r in w.get('paths',())) or 'grass' in w.get('ground_cover',{})
        if native_ground and not three:
            raise ValueError(f"{w['id']}: native paths (paving/worn) and ground_cover.grass need project.renderer: threejs; omit those options for legacy")
        neighbors=any(o['kind']=='neighbor_house' for o in w.get('objects',()))
        if neighbors and not three:
            raise ValueError(f"{w['id']}: neighbor_house requires project.renderer: threejs")
        three_settlement.validate_setting(w)
        old_trees=any('old_growth' in o for o in w.get('objects',()))
        if old_trees and not three:
            raise ValueError(f"{w['id']}: tree.old_growth requires project.renderer: threejs")
        authored_layout=set_direction.uses_layout(w)
        if authored_layout and not three:
            raise ValueError(f"{w['id']}: room_anchor and window_lights require project.renderer: threejs")
        furniture(w)
        place.check(route_continuity.expand(w))
        if w.get('environment') and not three:
            raise ValueError(f"{w['id']}: the environment stage requires project.renderer: threejs")
        if w.get('landform') or w.get('environment'):
            stage=facing_worlds[w['id']]=World(w)
            if stage.landform:stage.landform.validate_world(stage.data,metric_earth=three)
        if w.get('weather',{}).get('debris') and not three:
            raise ValueError(f"{w['id']}: weather.debris requires project.renderer: threejs")
        if w.get('weather'):
            from .weather import validate as weather_validate
            weather_validate(w)
        check_objects(w.get('objects',[]))
        check_stilt(w.get('objects',[]))
        from .pov import portable
        portable(w)
        ids([i for group in ('fields','ground','paths','objects') for i in w.get(group,[])],w['id'])
        for f in w.get('fields',[]):
            (a,b),(c,d)=f['bounds'];sx,sz=f.get('spacing',[.42,.58])
            if (c<=a or d<=b or (c-a)*(d-b)/(sx*sz)>6500):
                raise ValueError(f"{w['id']}/{f['id']}: invalid field bounds or more than 6500 plants")
        if any(o['kind'] in timber.ENCLOSURES for o in w.get('objects',[])):bilik_worlds.add(w['id'])
        if w['id'] not in facing_worlds and (neighbors or old_trees or authored_layout or native_ground or w.get('ground_cover') or w.get('dressing') or w.get('yard') or w.get('signage')
                or w.get('weather',{}).get('debris') or any('mount' in o for o in w.get('objects',[])) or w['id'] in bilik_worlds):
            facing_worlds[w['id']]=World(w)
    ids(treat['shots'],'shots')
    from . import set_life
    set_life.check(project,cast,worlds,treat,facing_worlds)
    zoom_elapsed=0.
    for s in treat['shots']:
        d=s['duration']; w=s['world']
        if w not in worlds:raise ValueError(f"{s['id']}: missing world {w}")
        location=worlds[w]
        three_settlement.validate_view(s,location)
        set_activity.check_view(s,location,project['fps'])
        if w in facing_worlds and facing_worlds[w].environment:facing_worlds[w].environment.validate_shot(s)
        if w in facing_worlds and facing_worlds[w].neighbors:three_settlement.shell_checks(facing_worlds[w],s)
        objects=(facing_worlds[w].objects if set_direction.uses_layout(location)
                 else ids(location.get('objects',[]),'objects'))
        if 'set_view' in s:
            if w not in facing_worlds:facing_worlds[w]=World(location)
            set_direction.validate_view(s,facing_worlds[w])
        aitems=ids(s['actors'],s['id'])
        if 'coverage' in s:
            from .coverage import check as check_coverage
            check_coverage(s,objects)
        if s.get('focus') and s['focus'] not in {*aitems,*objects}:raise ValueError(f"{s['id']}: focus ID not visible in world/cast")
        if s.get('focus_part'):
            ob=objects.get(s.get('focus'),{})
            if ob.get('kind')!='authored' or s['focus_part'] not in {v['id'] for v in ob.get('parts',[])}:
                raise ValueError(f"{s['id']}: focus_part must reference a part of the authored focus object")
        keys(s['camera'],d,f"{s['id']}.camera")
        for j in range(13): Camera.at(1080,1920,s['camera'],d*j/12).basis
        for a in aitems.values():
            if a['id'] not in cast:raise ValueError(f"{s['id']}: missing actor {a['id']}")
            if 'step_m' in a and a.get('contact')!='terrain':
                raise ValueError(f"{s['id']}/{a['id']}: step_m needs contact: terrain")
            keys(a['path'],d,f"{s['id']}/{a['id']}.path")
            keys(a['acting'],d,f"{s['id']}/{a['id']}.acting")
            for b in a['acting']:
                if b.get('target') and (b['target'] not in {*aitems,*objects} or b['target']==a['id']):
                    raise ValueError(f"{s['id']}: invalid target {b['target']}")
            ghost_stage.check(s,a,cast[a['id']],project['fps'])
            if ghost.is_ghost(cast[a['id']]):
                if 'expression_keys' in a:
                    raise ValueError(f"{s['id']}/{a['id']}: human expression_keys are not for a ghost rig")
                if w not in facing_worlds:facing_worlds[w]=World(location)
                ghost.verify(s,a,cast[a['id']],facing_worlds[w],project['fps'])
                continue
            ghost.verify(s,a,cast[a['id']],None,project['fps'])
            actor_checks(s,a,cast[a['id']],location,objects)
            if cast[a['id']].get('rig')=='illustrated' or 'heading' in a or 'head_keys' in a or 'expression_keys' in a or any(
                i['act'] in ('turn','run') or {'glance','turn_to','turn_seconds','travel'}.intersection(i) for i in a['acting']):
                if w not in facing_worlds:facing_worlds[w]=World(location)
                check_facing(s,a,cast[a['id']],facing_worlds[w])
        if location.get('setting') or any(o['kind']=='outcrop' for o in objects.values()):
            if w not in facing_worlds:facing_worlds[w]=World(location)
            place.validate_shot(facing_worlds[w],s)
        if w in facing_worlds and facing_worlds[w].landform:facing_worlds[w].landform.validate_shot(s,cast)
        if location.get('dressing'):check_dressing(facing_worlds[w],s,cast)
        if w in bilik_worlds:
            check_bilik(facing_worlds[w],s,cast)
            timber.shot_checks(facing_worlds[w],s)
        if 'take' in s:
            from .take import verify as verify_take
            if w not in facing_worlds:facing_worlds[w]=World(location)
            verify_take(s,facing_worlds[w],cast,project['fps'],zoom_elapsed,treat.get('doors',()))
        if 'zoom' in s:
            from .zoom import verify
            if w not in facing_worlds:facing_worlds[w]=World(location)
            verify(s,facing_worlds[w],cast,project['fps'],zoom_elapsed)
        if 'pov' in s or 'direction' in s:
            from . import pov,director
            if w not in facing_worlds:facing_worlds[w]=World(location)
            pov.verify(s,facing_worlds[w],cast,project['fps'],zoom_elapsed)
            from . import pov_walk
            if pov_walk.enabled(s) and not three:
                raise ValueError(f"{s['id']}: walking flashlight POV requires project.renderer: threejs")
            pov_walk.verify(s,facing_worlds[w],cast,project['fps'])
            director.verify(s,facing_worlds[w],cast,project['fps'],zoom_elapsed)
        zoom_elapsed+=round(d*project['fps'])/project['fps']
        if s.get('title_overlay'):
            from .captions import title_lines,title_font,title_size,title_subtitle_lines,title_subtitle_font
            row=s['title_overlay'];style=row.get('style','plain');size=row.get('size','classic')
            if size=='large' and style!='horror':
                raise ValueError(f"{s['id']}: large title size is reserved for the horror layout")
            words=title_lines(row['text'],1080,style,size)
            face=title_font(title_size(1080,size),style)
            if (not 0<=row['start']<row['end']<=d+1e-8 or row['end']-row['start']<.58
                or len(words)>2 or not words or any(face.getlength(x)>1080*.78 for x in words)):
                raise ValueError(f"{s['id']}: choose a short, readable title overlay inside the visible shot time")
            if row.get('subtitle'):
                lines=title_subtitle_lines(row['subtitle'],1080)
                sub=title_subtitle_font(1080)
                if not 1<=len(lines)<=2 or any(sub.getlength(x)>.69*1080 for x in lines):
                    raise ValueError(f"{s['id']}: choose a short, readable title subtitle (one or two lines)")
            if s['type']=='black':raise ValueError(f"{s['id']}: title_overlay belongs over an actual picture")
        prev=0.
        for cap in s.get('captions',[]):
            start,end=cap['start'],cap['end']
            if not prev<=start<end<=d+1e-8:raise ValueError(f"{s['id']}: overlapping/reversed/out-of-shot captions")
            prev=end
            if 'words'in cap:
                ts=[b['t'] for b in cap['words']]
                if ts[0]<start or ts[-1]>=end or any(a>=b for a,b in zip(ts,ts[1:])):
                    raise ValueError(f"{s['id']}: word times must increase and sit inside cue")
                if " ".join(b['text'] for b in cap['words'])!=" ".join(cap['text'].split()):
                    raise ValueError(f"{s['id']}: timed words must reproduce exact clean caption text")
            if karaoke:
                from .caption_karaoke import validate as caption_validate
                try:caption_validate(cap)
                except ValueError as exc:raise ValueError(f"{s['id']}: {exc}") from exc

    timber.entrance_checks(treat,facing_worlds,cast,project['fps'])
    from .door import verify as verify_door
    verify_door(project,cast,treat,facing_worlds,worlds)
    seconds=sum(round(s['duration']*project['fps']) for s in treat['shots'])/project['fps']
    if any(w.get('weather') for w in worlds.values()):
        from .weather import check_timeline as weather_timeline
        weather_timeline(worlds,treat,project['fps'])
    for b in treat.get('audio',[]):
        private_file(ep,b['file'])
        if b['start']>=seconds or b['start']+b.get('duration',0)>seconds+.001:
            raise ValueError(f"audio timeline outside episode: {b['file']}")
        if b.get('duration') and b.get('fade_in',0)+b.get('fade_out',0)>b['duration']:
            raise ValueError("audio fades exceed cue length")
    from .editorial import optional,check
    ed=optional(ep)
    if ed:check(ep,ed,cast,worlds,treat)
    from .speech import optional as dialogue,verify
    words=dialogue(ep)
    verify(words,project,cast,treat)
    from . import screenplay
    script=screenplay.optional(ep)
    continuity=treat.get('continuity',{})
    if continuity.get('sounds') and script is None:
        raise ValueError('cut sound story events need screenplay.json for knowledge and reveal checks')
    if continuity.get('props'):
        from .hand_continuity import verify as verify_contacts
        verify_contacts(project,cast,worlds,treat)
    if treat.get('rides'):
        from .ride import verify as verify_rides
        verify_rides(project,cast,worlds,treat)
    from .gesture import verify as verify_gestures
    verify_gestures(project,cast,worlds,treat)
    compiled_story=None
    if script:
        if ed:raise ValueError("choose screenplay.json or legacy editorial.json as the sole editorial source")
        compiled_story=screenplay.bind(script,project,cast,worlds,treat,words)
        if continuity.get('sounds') or any(x.get('end_shot') for x in compiled_story[3]):
            from .cut_sound import verify_takes
            verify_takes(ep,treat,compiled_story[3])
    if any('take' in s for s in treat['shots']):
        from .take import cues as verify_camera_cues
        verify_camera_cues(project,cast,worlds,treat,words,compiled_story[3] if compiled_story else ())
    if treat.get('carry_items'):
        from .carry import verify as verify_carry
        verify_carry(project,cast,worlds,treat)
    if treat.get('crowds'):
        from .crowd import verify as verify_crowds
        verify_crowds(project,cast,worlds,treat,facing_worlds)
    if treat.get('sound_direction'):
        from .sound_direction import compile as bind_sound
        bind_sound(ep,project,treat,compiled_story)
    if any('focus_depth' in s for s in treat['shots']):
        from . import focus, narrative
        controls=narrative.read(ep,narrative.CONTROL,required=False) if compiled_story else None
        plans=focus.compile(project,cast,worlds,treat,words,compiled_story[3] if compiled_story else (),
                            controls,compiled_story)
        treat=FocusTreatment(treat)
        treat.focus_plan=plans
    return project,cast,worlds,treat

def plan(ep):
    project,cast,worlds,treat=load(ep)
    f=0;timeline=[]
    fps=project['fps']
    for i,s in enumerate(treat['shots']):
        n=round(s['duration']*fps)
        timeline.append(dict(id=s['id'],index=i,first_frame=f,frames=n,cut=s.get('cut','hard'),start=f/fps,end=(f+n)/fps))
        f+=n
    good=dict(schema_version=1,source_hash=source_hash(ep),fps=fps,frames=f,timeline=timeline)
    write(ep/'build'/'plan.json',good)
    return good

def compiled(ep):
    expected=json_read(private_file(ep,'build/plan.json'))
    if expected['source_hash']!=source_hash(ep):raise ValueError("stale plan; run plan and review again")
    return expected
