"""Command-line contract used by both human directors and agents."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from .model import episode,load,plan,compiled,write,private_file,source_hash
from .review import issues,write_report,zoom_audits
from .render import Renderer,render_video,binaries,run
from .style import ROOT,json_read
from . import editorial,feedback,speech,pov,director,screenplay,place,narrative
from .dressing import inventory

def init(ep,cinematic=False,*,causal=False,living=False):
    ep.mkdir(parents=True,exist_ok=False)
    for f in (ROOT/'templates'/'empty').iterdir():
        if f.is_file():shutil.copyfile(f,ep/f.name)
    (ep/'audio').mkdir()
    if cinematic or causal or living:
        path=ep/'project.json'
        write(path,{**json_read(path),'script_gate':'cinematic',
                    **({'script_causality':True} if causal or living else {}),
                    **({'living_scene':True,'opening_gate':True,'scene_start_gate':True} if living else {})})

def select_renderer(ep, renderer, *, settlement_gate=False):
    if renderer == 'threejs':
        path = ep / 'project.json'
        write(path, {**json_read(path), 'renderer': renderer,
                     **({'settlement_gate':True} if settlement_gate else {})})

def build_parser():
    p=argparse.ArgumentParser(description="Kampung Senja · local portrait animation")
    sp=p.add_subparsers(dest='command',required=True)
    for cmd in ('init','demo','motion-demo','plan','review','stills','contact-sheet','approve','render','validate','brief','storyboard','learn','design','npc','ghost','screenplay','narrative','components','story-plan','ghost-library','ghost-proof'):
        b=sp.add_parser(cmd);b.add_argument('--episode',required=cmd!='ghost-library')
        if cmd in ('init','demo'):
            b.add_argument('--renderer', choices=('legacy','threejs'), default='legacy')
        if cmd=='init':
            b.add_argument('--cinematic',action='store_true',help='Require the cinematic script gate for this production')
            b.add_argument('--causal',action='store_true',help='Also require grounded character motivation and dialogue bridges (implies --cinematic)')
            b.add_argument('--living',action='store_true',help='Require living performance, a composed opening, and a first-state plan (includes --causal); new Three.js films also check village-reveal proof.')
        if cmd=='story-plan':
            b.add_argument('--input',help='UTF-8 story file, or - for pasted stdin; default: episode story.md')
            b.add_argument('--notes',help='Optional source-linked direction notes JSON')
            b.add_argument('--format',choices=('json','markdown'),default='json')
            b.add_argument('--check-picture',action='store_true',help='Bind existing screenplay and treatment evidence; do not render or approve')
        if cmd in ('brief','screenplay'):
            b.add_argument('--draft',action='store_true',help='Review story structure before any shots are bound')
        if cmd=='narrative':
            b.add_argument('--action',choices=('check','approve','export','repair'),default='check')
            b.add_argument('--draft',action='store_true',help='Script-only review; no shots required')
            b.add_argument('--apply',action='store_true',help='Apply only the enumerated safe caption spacing repairs')
            b.add_argument('--by');b.add_argument('--note')
        if cmd=='render':b.add_argument('--proxy',action='store_true',help="Fast 450×800 review, never marketed as native master")
        if cmd in ('stills','storyboard'):b.add_argument('--native',action='store_true')
        if cmd=='contact-sheet':
            b.add_argument('--proof',action='store_true',help='Add authored storyboard, place-activity and set-direction proof marks')
            b.add_argument('--verify',action='store_true',help='Verify current source, plan, coverage and sheet file digests without rendering')
        if cmd in ('npc','ghost'):
            b.add_argument('--blueprint',default=cmd+'.json')
            b.add_argument('--palette')
            b.add_argument('--apply',action='store_true',help='Append new IDs to this episode cast, never replacing records')
        if cmd=='npc':b.add_argument('--modern',action='store_true',help='Use V3 vector art by default for new compatible human blueprints; explicit versions win')
        if cmd=='ghost-library':
            q=b.add_mutually_exclusive_group(required=True)
            q.add_argument('--request',help='Exact ghost name, alias or profile ID')
            q.add_argument('--list',action='store_true',help='Validate and list the available profiles')
            b.add_argument('--region',help='Explicit region tag; never guessed from another tradition')
            b.add_argument('--form',choices=('bound_shroud','loose_veil','detached_head'),
                           help='Explicit author-supplied shape hint for an unresolved request')
            b.add_argument('--state',choices=('hidden','faint','partial','soft','distant','full','close','threat','fade'))
            b.add_argument('--start',type=float,default=0.)
            b.add_argument('--end',type=float,default=1.)
        if cmd=='ghost-proof':
            b.add_argument('--character',required=True)
            b.add_argument('--palette')
        if cmd=='design':
            b.add_argument('--character',required=True)
            b.add_argument('--palette')
            b.add_argument('--compare',action='store_true',help='Include legacy human actor output on the same rehearsal stage')
        if cmd=='learn':
            for flag in ('beat','reviewer','category','problem','correction','issue','resolve','verification'):
                b.add_argument('--'+flag)
            b.add_argument('--reuse',action='store_true',help='Opt in to relevance matching for future local briefs after verification')
        if cmd=='validate':b.add_argument('--decode',action='store_true')
        if cmd=='approve':b.add_argument('--by',required=True);b.add_argument('--note',required=True)
    return p

def file_hash(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(262144),b''):h.update(chunk)
    return h.hexdigest()

def check_export(ep,compiled,project,decode,*,sound_plan=None):
    binaries('ffprobe','ffmpeg')
    target=private_file(ep,'final/episode.mp4')
    receipt=json_read(private_file(ep,'build/native-render.json'))
    if receipt['source_hash']!=compiled['source_hash'] or receipt['sha256']!=file_hash(target):
        raise ValueError("native output is stale or modified; re-render the reviewed plan")
    data=json.loads(run(['ffprobe','-v','error','-show_entries','stream=codec_type,codec_name,width,height,'
                          'pix_fmt,sample_aspect_ratio,display_aspect_ratio,avg_frame_rate,nb_frames,duration',
                          '-of','json',str(target)]).stdout)
    video=next(s for s in data['streams'] if s['codec_type']=='video')
    good=(video['width'],video['height'],video['sample_aspect_ratio'],video['display_aspect_ratio'],
          video['codec_name'],video['pix_fmt'],video['avg_frame_rate'],int(video['nb_frames']))
    expect=(1080,1920,'1:1','9:16','h264','yuv420p',f"{project['fps']}/1",compiled['frames'])
    if good!=expect:raise ValueError(f"export mismatch got {good}, expected {expect}")
    if decode:run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(target),'-f','null','-'])
    if sound_plan and decode and any(s['codec_type']=='audio' for s in data['streams']):
        from .sound_direction import export_peak
        data['sound_qc']=export_peak(target)
    data['passed']=True;data['decode_passed']=decode;data['source_hash']=compiled['source_hash']
    write(ep/'build'/'export_qc.json',data)
    return data


def continuity_summary(project,worlds,treat,bound):
    config=treat.get('continuity',{})
    if not config and not treat.get('rides'):return None
    from .hand_continuity import Track
    out=dict(props=Track(treat,project['fps'],worlds).report(),
             cut_sound=bound[0].get('cut_sound',[]) if bound else [])
    if treat.get('rides'):
        # The row is already validated by model.load; include data rather than
        # guessing whether the world went through an actual mounted move.
        out['rides']=[dict(world=q['world'],object=q['object'],actor=q['actor'],
                           board=q['board'],mounts=q['mounts']) for q in treat['rides']]
    return out

def main(argv=None):
    args=build_parser().parse_args(argv)
    try:
        ep=episode(args.episode) if args.episode else None
        if args.command=='ghost-library':
            from .ghost_registry import Registry,state_recipe
            if ep and not ep.is_dir():raise ValueError('ghost-library episode does not exist')
            r=Registry.load(ep)
            if args.list:
                if args.region or args.form or args.state:raise ValueError('use filters and named states with --request')
                out={'profiles':[dict(id=k,name=v['name'],region=v['region'],
                    status=v['status'],kind=v['kind'],form=r.art[k]['ghost']['form'])
                    for k,v in r.rows.items()]}
            else:
                out=r.lookup(args.request,args.region,args.form)
                if args.state:
                    if 'profile' not in out:raise ValueError('resolve and research a profile before designing its named states')
                    out['state_recipe']=state_recipe(out['profile'],args.state,args.start,args.end)
            print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False));return 0
        if args.command=='ghost-proof':
            from .ghost_proofs import run as proof
            print(proof(ep,args.character,args.palette));return 0
        if args.command=='init':
            init(ep,args.cinematic,causal=args.causal,living=args.living)
            select_renderer(ep,args.renderer,settlement_gate=args.living)
            print(ep);return 0
        if args.command in ('demo','motion-demo'):
            if args.command=='motion-demo':
                from examples.movement import demo
            else:
                from examples.demo import demo
            demo(ep)
            if args.command=='demo':select_renderer(ep,args.renderer)
            print(ep);return 0
        if args.command in ('npc','ghost'):
            from . import npc,ghost
            create = ghost.create if args.command=='ghost' else npc.create
            extra={'modern':args.modern} if args.command=='npc' else {}
            print(create(ep,args.blueprint,args.palette,apply=args.apply,**extra))
            return 0
        if args.command=='components':
            from .components import inventory as component_inventory
            print(json.dumps(component_inventory(ep),ensure_ascii=False,indent=2))
            return 0
        if args.command=='design':
            from .model import validate,ids
            from .composition import check_overlays
            from .design_review import build
            cast=json_read(private_file(ep,'cast.json'))
            validate('cast',cast)
            check_overlays(cast)
            cast=ids(cast,'cast')
            if args.character not in cast:raise ValueError('character ID not found in cast.json')
            project=json_read(private_file(ep,'project.json'))
            validate('project',project)
            pal=args.palette or project['palette']
            if pal not in json_read(ROOT/'configs'/'palettes.json'):raise ValueError(f'unknown palette: {pal}')
            actor=cast[args.character]
            if actor.get('rig')=='apparition':
                if args.compare:raise ValueError('for ghosts use the regular design sheet; --compare is legacy human only')
                from .ghost_sheet import build_sheet
                print(build_sheet(ep,actor,pal))
            else:print(build(ep,actor,pal,args.compare))
            return 0
        if args.command=='story-plan':
            from . import story_plan
            result=story_plan.run(ep,args.input,args.notes,args.check_picture)
            print(story_plan.markdown(result) if args.format=='markdown' else
                  json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
            return 0
        if args.command=='narrative':
            src=screenplay.optional(ep)
            if args.action=='repair':
                out=narrative.repairs(ep,args.apply)
            else:
                out=narrative.report_for(ep,None if args.draft else load(ep),src)
                if args.action=='approve':
                    out=narrative.sign(ep,out,args.by,args.note)
                if args.action=='export':
                    blocked=[r for r in out['issues'] if r['severity']=='blocker']
                    if blocked:raise ValueError('script gate blocked: '+narrative.first_error(blocked))
                    out=narrative.export(ep,out)
            print(json.dumps(out,ensure_ascii=False,indent=2))
            return 2 if args.action=='check' and out.get('status')=='blocked' else 0
        if args.command=='screenplay' or (args.command=='brief' and args.draft):
            src=screenplay.optional(ep)
            if not src:raise ValueError('write screenplay.json first; see docs/storytelling-workbench.md')
            if args.draft:
                editable=screenplay.inspect_story(src)
                result=screenplay.report(src,editable)
                result['script_sha256']=file_hash(private_file(ep,screenplay.SOURCE))
            else:
                vals=load(ep)
                editable,_,frames,timed,warnings,seconds=screenplay.bind(src,*vals,speech.optional(ep))
                result=screenplay.report(src,editable,frames,timed,warnings,seconds,vals[0]['fps'])
                result['source_hash']=source_hash(ep)
            screenplay.save(ep,src,result)
            print(json.dumps(result,ensure_ascii=False,indent=2));return 0
        if args.command=='plan':
            p=plan(ep);print(f"{len(p['timeline'])} shots, {p['frames']} frames. Source fingerprint {p['source_hash'][:12]}")
            return 0
        if args.command=='brief':
            vals=load(ep)
            src=screenplay.optional(ep)
            ed=editorial.optional(ep)
            if src:
                h=plan(ep)
                editable,adapter,frames,timed,warnings,seconds=screenplay.bind(src,*vals,speech.optional(ep))
                result=screenplay.report(src,editable,frames,timed,warnings,seconds,vals[0]['fps'])
                result.update(source_hash=h['source_hash'],beat_evidence=editorial.evaluate(adapter,*vals,h),
                              reusable_lessons=feedback.relevant(ep,adapter['tags'],{b['evidence']['target']['kind'] for b in adapter['beats']}))
                screenplay.save(ep,src,result)
            elif ed:
                h=plan(ep)
                match=feedback.relevant(ep,ed['tags'],{b['evidence']['target']['kind'] for b in ed['beats']})
                result={k:ed[k] for k in ('title','goal','stakes','question','ending_image','tags')}
                result.update(source_hash=h['source_hash'],beat_evidence=editorial.evaluate(ed,*vals,h),
                              reusable_lessons=match,review_scope='Authored intent and geometric checks, not a story quality verdict.')
            else:
                result=dict(source_hash=source_hash(ep),reusable_lessons=[],status='outline_only',
                    author_next='Write editorial.json: story goal/stakes/question, causal beats, payoff, and visible evidence. See docs/editorial-workbench.md.')
            write(ep/'build'/'brief.json',result)
            print(json.dumps(result,ensure_ascii=False,indent=2));return 0
        p=compiled(ep);vals=load(ep); project,cast,worlds,treatment=vals
        ed=editorial.optional(ep)
        script=screenplay.optional(ep)
        evidence_report=None
        script_binding=None
        script_mode=narrative.enabled(ep,project)
        if script:
            script_binding=screenplay.bind(script,*vals,speech.optional(ep))
            document,ed,frames,timed,warnings,seconds=script_binding
            evidence_report=screenplay.report(script,document,frames,timed,warnings,seconds,project['fps'])
            evidence_report['source_hash']=p['source_hash']
        caption_schedule=script_binding[3] if script_binding else ()
        sound_plan=None
        if treatment.get('sound_direction') and args.command in ('review','render','validate'):
            from .sound_direction import compile as bind_sound
            sound_plan=bind_sound(ep,project,treatment,script_binding)
        if script_mode and args.command in ('stills','storyboard','contact-sheet','approve','render','validate'):
            narrative.verify(ep,vals,script,script_binding)
        if args.command=='storyboard':
            if not ed:raise ValueError('storyboard needs editorial.json or screenplay.json; use stills for unplanned episodes')
            doc=editorial.storyboard(ep,ed,*vals,p,native=args.native,speech_track=speech.prepare(ep,*vals),caption_schedule=caption_schedule)
            print(f"Storyboard: {len(doc['evidence'])} checked evidence frames in build/storyboard.")
        elif args.command=='contact-sheet':
            from . import contact_sheet
            track=None if args.verify else speech.prepare(ep,*vals)
            result=contact_sheet.run(ep,*vals,p,ed=ed,speech_track=track,
                  caption_schedule=caption_schedule,proof=args.proof,verify_only=args.verify)
            print(json.dumps(result,ensure_ascii=False,indent=2))
        elif args.command=='learn':
            if args.resolve:
                note=feedback.resolve(ep,p,args.resolve,args.reviewer,args.verification)
            else:
                note=feedback.learn(ep,p,args.beat,args.reviewer,args.category,args.problem,args.correction,args.reuse,args.issue)
            print(json.dumps(note,ensure_ascii=False,indent=2))
        elif args.command=='review':
            w=issues(*vals,schedule=script_binding[3] if script_binding else None)
            track=speech.prepare(ep,*vals)
            sw,sr=track.checks(*vals)
            zw,zr=zoom_audits(*vals)
            pw,pr=pov.audit(*vals)
            dw,dr=director.audit(*vals)
            from . import coverage,set_direction,three_settlement,route_continuity,set_activity
            sets,set_report=set_direction.audit(*vals)
            lived,activity_report=set_activity.audit(*vals)
            hamlet,settlement_report=three_settlement.audit(*vals)
            ends,route_report=route_continuity.audit(*vals)
            cw,cr=coverage.audit(*vals,schedule=script_binding[3] if script_binding else (),
                              beats=[b for scene in script.get('scenes',[]) for b in scene['beats']] if script else ())
            from . import take
            tw,tr=take.audit(*vals,take.cues(*vals,speech.optional(ep),script_binding[3] if script_binding else ()))
            from . import crowd
            ew,er=crowd.audit(*vals)
            fr=[]
            for binder in getattr(treatment,'focus_plan',{}).values():
                fw, detail=binder.review()
                w.extend(fw);fr.append(detail)
            w+=sw+zw+pw+dw+cw+sets+lived+hamlet+ends+tw+ew
            if evidence_report:w+=evidence_report['warnings']
            nr=None
            if script_mode:
                nr=narrative.report_for(ep,vals,script,script_binding)
                w.extend(dict(shot='script',code=q['code'],message=q['id']+': '+q['reason'])
                         for q in nr['issues']+nr['review_issues'])
            if ed:
                for e in editorial.evaluate(ed,*vals,p):
                    w += [dict(shot=e['shot'],code=q,message=f"{e['beat']}: {e['must_read']}") for q in e['issues']]
            from .caption_karaoke import timing_report
            a=ep/'build'/'approval.json'
            report=write_report(ep,p,w,a.is_file() and json_read(a).get('source_hash')==p['source_hash'],
                                inventory(worlds),sr,zr,pr,dr,evidence_report,place.inventory(worlds),
                                continuity=continuity_summary(project,worlds,treatment,script_binding),coverage=cr,
                                sound_direction=sound_plan,set_activity=activity_report or None,set_direction=set_report or None,settlement=settlement_report or None,routes=route_report or None,takes=tr or None,crowds=er or None,caption_timing=timing_report(project,treatment,caption_schedule),
                                narrative_edit={k:nr[k] for k in ('temporal_ellipses','narration_edit')} if nr else None,depth_focus=fr)
            print(json.dumps(report,ensure_ascii=False,indent=2))
        elif args.command=='stills':
            folder=ep/'build'/'stills';folder.mkdir(exist_ok=True,parents=True)
            with Renderer(project,cast,worlds,speech.prepare(ep,*vals),treatment=treatment,caption_schedule=caption_schedule) as r:
                for info,s in zip(p['timeline'],treatment['shots']):
                    for i,u in enumerate((.18,.55,.82)):
                        t=s['duration']*u
                        r.frame(s,t,info['start']+t,None if args.native else (450,800)).save(folder/f"{s['id']}-{i+1}.png")
            print(folder)
        elif args.command=='approve':
            r=json_read(private_file(ep,'build/review.json'))
            if r['source_hash']!=p['source_hash']:raise ValueError("review is stale")
            blockers=[w for w in r.get('warnings',[]) if w.get('severity')=='blocker' and w['code'].startswith('COVERAGE_')]
            if blockers:
                raise ValueError(f"correct authored coverage before approval: {blockers[0]['shot']} · {blockers[0]['code']}")
            if ed:
                evidence=editorial.fresh_storyboard(ep,p)
                proxy=json_read(private_file(ep,'build/proxy-render.json'))
                d=private_file(ep,'final/preview.mp4')
                if proxy['source_hash']!=p['source_hash'] or proxy['sha256']!=file_hash(d):
                    raise ValueError("proxy is stale or modified; review a new proxy")
                blockers={'EVIDENCE_OUTSIDE_SAFE_FRAME','EVIDENCE_TOO_SMALL','ACTION_NOT_ACTIVE'}
                invalid=[e['beat'] for e in evidence['evidence'] if blockers.intersection(e['issues'])]
                if invalid:raise ValueError("reframe or retime required evidence before approval: "+', '.join(invalid))
            from . import habitation
            settlement_proof=habitation.approval_proof(ep,*vals,p,ed)
            if not args.by.strip() or not args.note.strip():raise ValueError("explicit reviewer name and note required")
            write(ep/'build'/'approval.json',dict(source_hash=p['source_hash'],by=args.by,note=args.note,
                **({'settlement_proof':settlement_proof} if settlement_proof else {})))
            print(f"Approved exact plan {p['source_hash'][:12]} as {args.by}.")
        elif args.command=='render':
            if not args.proxy:
                a=json_read(private_file(ep,'build/approval.json'))
                if a['source_hash']!=p['source_hash']:raise ValueError("approval is stale; review and approve revised sources")
                from . import habitation
                if habitation.enforced(project):
                    proof=habitation.approval_proof(ep,*vals,p,ed)
                    if proof and a.get('settlement_proof')!=proof:
                        raise ValueError('village reveal proof approval is missing or stale; review the current contact sheet and approve')
                if ed:editorial.fresh_storyboard(ep,p)
                for cue in treatment.get('audio',[]):
                    if not (ep/cue['file']).is_file():raise ValueError(f"missing audio: {cue['file']}")
            output=render_video(ep,p,*vals,proxy=args.proxy,caption_schedule=caption_schedule,sound_plan=sound_plan)
            if source_hash(ep)!=p['source_hash']:
                raise ValueError('sources changed during render; rebuild the plan and review before using this file')
            name='proxy-render.json' if args.proxy else 'native-render.json'
            write(ep/'build'/name,dict(source_hash=p['source_hash'],sha256=file_hash(output),renderer=project.get('renderer','legacy')))
            print(output)
        elif args.command=='validate':
            print(json.dumps(check_export(ep,p,project,args.decode,sound_plan=sound_plan),indent=2))
        return 0
    except (ValueError,RuntimeError,KeyError,FileNotFoundError,FileExistsError,subprocess.CalledProcessError) as e:
        print(f"Kampung Senja: {e}",file=sys.stderr)
        if isinstance(e,subprocess.CalledProcessError) and e.stderr:print(e.stderr[-1800:],file=sys.stderr)
        return 2
