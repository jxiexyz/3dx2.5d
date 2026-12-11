"""Native portrait frames, deterministic shot time, and separate FFmpeg delivery."""
import math
from pathlib import Path
import shutil
import subprocess
from PIL import Image,ImageDraw,ImageChops
from .actor import paint_actor,state
from .poses import active,SEAT,BED
from .zoom import view as shot_view
from .motion import clamp
from .style import grade,sky,palette,ROOT,json_read
from . import rimba_look, dressing, dressing_art, bilik, bilik_art, pov, pov_art, ghost, ghost_stage
from .world import World
from . import timber,timber_art,door,door_art,pov_walk,carry
from .captions import paint,paint_title,srt
from . import caption_karaoke as karaoke

class Renderer:
    def __init__(self,project,cast,worlds,speech_track=None,treatment=None,caption_schedule=()):
        self.three = None
        if project.get('renderer') == 'threejs':
            from .three_backend import ThreeFrames
            self.three = ThreeFrames()
        self.project=project;self.cast=cast;self.speech=speech_track
        self.karaoke=project.get('caption_style')==karaoke.STYLE
        self.caption_groups=karaoke.tracks(treatment['shots'],project['fps'],caption_schedule) if treatment and self.karaoke else None
        self.contact=None
        if treatment and treatment.get('continuity',{}).get('props'):
            from .hand_continuity import Track
            self.contact=Track(treatment,project['fps'],worlds,cast)
        self.worlds={k:World(w) for k,w in worlds.items()}
        self.focus=getattr(treatment,'focus_plan',None)
        if self.focus is None and any('focus_depth' in s for s in (treatment or {}).get('shots',())):
            from .focus import compile as compile_focus
            words={'lines':[cue.data for actors in (speech_track.shots if speech_track else {}).values()
                            for cues in actors.values() for cue in cues]}
            self.focus=compile_focus(project,cast,self.worlds,treatment,words,caption_schedule)
        self.doors=door.Track(treatment,project['fps'],self.worlds) if treatment and any(w.doors for w in self.worlds.values()) else None
        self.carry=carry.Registry.compile(treatment or {})
        self.rides=None
        if treatment and treatment.get('rides'):
            from .ride import Track as RideTrack
            self.rides=RideTrack(treatment,project['fps'],worlds,cast)
        if treatment and treatment.get('crowds'):
            from .crowd import LEGACY,group_table
            self.crowds=group_table(self.worlds,treatment,project.get('crowd_art',LEGACY))
        else:self.crowds={}
        names=set(json_read(ROOT/'configs'/'palettes.json'))
        self.palettes={name:palette(name) for name in names}
    def close(self):
        if self.three:
            self.three.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def frame(self,shot,t,elapsed, size=None, subtitles=True):
        w,h=size or (self.project['width'],self.project['height'])
        name=shot.get('palette',self.project['palette'])
        p=self.palettes[name]
        world=self.worlds[shot['world']]
        c=shot_view(w,h,shot,t,world,self.cast,elapsed)
        moved,contacts=self.contact.sample(world,shot,elapsed) if self.contact else ({},{})
        if self.rides:
            vehicles,shot,wrists=self.rides.sample(world,shot,t,elapsed)
            moved.update(vehicles)
            for who,lane in wrists.items():
                if contacts.get(who,{}).keys() & lane.keys():
                    raise ValueError(f'{shot["id"]}/{who}: wrist already owned while riding')
                contacts.setdefault(who,{}).update(lane)
        leaves,held=self.doors.sample(world,shot,elapsed) if self.doors else (
            {k:(q.initial,0.) for k,q in world.doors.items()}, {})
        if held:door.merge(contacts,held,shot)
        from . import gesture
        gesture.merge(contacts,shot,t,world,elapsed,moved)
        wind=shot.get('wind',world.data.get('wind',0.))
        observer=shot.get('pov',{}).get('observer')
        from .take import grip
        holds=pov.hands(shot,c,t,world,grip(shot,c,t,world,self.cast,elapsed))
        flash=pov.lights(holds,world,leaves) if holds else ()
        walk_light=pov_walk.light(shot,c,t,world,holds,leaves) if pov_walk.enabled(shot) else None
        if shot['type']=='black':
            img=Image.new('RGB',(w,h),'#141018')
        elif self.three:
            from .three_backend import check_slice
            check_slice(shot, world, self.cast, self.contact)
            focus=self.focus.get(shot['id']) if self.focus and shot.get('focus_depth') else None
            if shot.get('focus_depth') and focus is None:
                raise ValueError('focus_depth requires a validated treatment in the Renderer')
            img = self.three.frame(shot, world, c, p, self.cast, t, elapsed, self.speech, contacts, wind, leaves, moved, flash,
                                   strict_ghost=self.project.get('script_gate')=='cinematic',walk_light=walk_light,
                                   crowd_groups=self.crowds.get(shot["world"],()),palette_name=name,carry=self.carry,
                                   focus_depth=focus.frame(t,c,moved) if focus else None)
            if world.weather:
                from .weather import illuminate
                img=illuminate(img,world.weather.conditions(elapsed),any(a.inside(c.eye) for a in world.decks))
            if walk_light:
                pov_art.walk_grip(img,c,walk_light,p,self.cast[observer])
            elif holds:
                pov_art.paint(img, holds, p, self.cast[observer])
            img = grade(img, p)
        else:
            custom=rimba_look.enabled(p)
            img=rimba_look.sky_plate(c,p,world.data) if custom else sky(w,h,p,c.horizon,c.basis[0])
            climate=world.weather
            weather=climate.conditions(elapsed) if climate else None
            if climate:img=climate.sky(img,c,p,elapsed,weather)
            d=world.landscape(img,c,p,elapsed,wind)
            bilik_decks=[a for a in world.decks if a.source['kind'] in timber.ENCLOSURES]
            def bilik_host(x,z):
                return next((a for a in bilik_decks if bilik.enclosed(a,x,z)),None)
            if custom:
                if not world.data.get('setting'):
                    img=rimba_look.mist(img,c,p,world.data);d=ImageDraw.Draw(img)
                rimba_look.bulbs(img,c,p,[o for o in world.objects.values() if o['kind']=='practical' and not o.get('_mount') and not bilik_host(*o['at'])])
                for a in shot['actors']:
                    if ghost.is_ghost(self.cast[a['id']]):continue
                    at,*_=state(a,t)
                    rimba_look.cast_shadow(d,c,p,world,at,self.cast[a['id']]['height'])
            inside=next((a for a in world.decks if a.inside(c.eye)),None)
            def placed_inside(x,z):
                if inside is None:return False
                a,b=inside.inverse(x,z)
                return abs(a)<inside.hw and abs(b)<inside.hd
            objects=[]
            if world.landform and world.landform.bridge:
                from .landform_art import bridge_items
                objects.extend(bridge_items(c,p,world.landform.bridge,world.landform.water))
            mask_cache={}
            depth_offset={}
            def glazing(host):
                key=host.source['id']
                if key not in mask_cache:
                    chosen=[poly for poly in bilik.glazing(host,c) if len(poly)>=3 and
                            max(x for x,_ in poly)>0 and min(x for x,_ in poly)<w and
                            max(y for _,y in poly)>0 and min(y for _,y in poly)<h]
                    if chosen:
                        mask=Image.new('L',img.size);md=ImageDraw.Draw(mask)
                        for poly in chosen:md.polygon(poly,fill=255)
                    else:mask=None
                    mask_cache[key]=mask
                return mask_cache[key]
            def window_depth(host,depth):
                # The deepest stage is painted first. Interior content for an exterior view
                # is inserted immediately after that host, clipped to its true apertures.
                key=host.source['id']
                if key not in depth_offset:
                    depth_offset[key]=c.depth((host.x,0,host.z))-.009
                return depth_offset[key]+.004*(.5+math.atan(depth)/math.pi)
            for key,(angle,press) in leaves.items():
                leaf=world.doors[key];host=leaf.stage
                p0=leaf.point(angle,leaf.width*.48,leaf.height*.47)
                dep=c.depth(p0)
                # Solid section exists inside the true doorway; the inside face is
                # not painted on the nearby exterior planks as projective overlap.
                aperture=None
                uu,zz=host.inverse(c.eye[0],c.eye[2])
                if not host.inside(c.eye) and leaf.swing>0:
                    aperture=glazing(host)
                    if aperture is None:continue
                if host==inside:pass
                elif world.doors and inside is None:
                    dep=min(dep,c.depth((host.x,0,host.z))-.011)
                elif inside is not None:dep+=1999.9
                objects.append((dep,6,(leaf,angle,press,aperture)))
            for placed in world.objects.values():
                ob=moved.get(placed['id'],placed)
                x,z=ob['at']
                depth=c.depth(ob.get('_world_origin',(x,0,z)))
                if inside:
                    if ob['id']==inside.source['id']:
                        depth+=1000.
                    elif not placed_inside(x,z):
                        # Exterior stage is composited behind the sealed cabin walls.
                        depth+=2000.
                host=bilik_host(x,z) if ob['kind'] not in (*timber.HOUSES,'tree','bamboo','house') else None
                if ob.get('_mount'):
                    mount_host=ob['_host']
                    if not timber.lamp_facing(mount_host,ob['_mount'],c):continue
                    if not host and mount_host!=inside:
                        # The wall pass owns the face; the bracket is proud of it.
                        depth=min(depth,c.depth((mount_host.x,0,mount_host.z))-.012)
                if host and host!=inside:
                    mask=glazing(host)
                    if mask is not None:objects.append((window_depth(host,depth),3,(ob,mask)))
                else:objects.append((depth,0,ob))
            for prop in world.dressing:
                mode=dressing.visibility(prop,c,inside)
                if mode and dressing.on_frame(prop,c):
                    depth=c.depth(prop.position)
                    if mode=='apertures':
                        mask=glazing(prop.building)
                        if mask is not None:objects.append((window_depth(prop.building,depth),4,(prop,mask)))
                        continue
                    if mode=='door' and not inside:
                        host=prop.building
                        # Paint visible inner details only within the host's real front door.
                        depth=min(depth,c.depth(host.point(0,host.floor,-host.hd)),
                                  c.depth((host.x,host.floor,host.z)))-.002
                    objects.append((depth,2,(prop,mode)))
            stage={}
            for actor in shot['actors']:
                if actor['id']==observer:continue
                if ghost.is_ghost(self.cast[actor['id']]):
                    show,fragment,alpha=ghost_stage.presentation(actor,t,self.project.get('script_gate')=='cinematic')
                    if not show:continue
                    if fragment is not None or alpha<1:stage[actor['id']]=(fragment,alpha)
                (x,z),*_ = state(actor,t)
                depth=c.depth((x,0,z))
                if inside and not placed_inside(x,z):depth+=2000.
                action,event,_,_=active(actor,t)
                if action in SEAT or action in BED or (action=='ready' and event.get('target')):
                    ox,oz=world.objects[event['target']]['at']
                    # Keep the occupant over the furniture; the backrest is a separate drawn plane.
                    depth=min(depth,c.depth((ox,0,oz))-.001)
                host=bilik_host(x,z)
                if host and host!=inside:
                    mask=glazing(host)
                    if mask is not None:objects.append((window_depth(host,depth),5,(actor,mask)))
                else:objects.append((depth,1,actor))
            if climate and weather.rain:
                from .weather import paint_rain
                showers=climate.streaks(world,c,elapsed,weather)
                if inside:
                    # Inside the shell the ordinary exterior mask looks the other
                    # way. Project the actual open apertures from the room side.
                    holes=(bilik.openings(inside) if inside in bilik_decks else ())
                    polys=[c.polygon(bilik.rectangle(inside,o.side,*o.spans,o.bottom,o.top)) for o in holes if o.open]
                    if showers and any(len(poly)>=3 for poly in polys):
                        mask=Image.new('L',img.size);md=ImageDraw.Draw(mask)
                        for poly in polys:
                            if len(poly)>=3:md.polygon(poly,fill=255)
                        outer=[row for _,band in sorted(showers,reverse=True) for row in band]
                        paint_rain(img,outer,p,mask)
                else:
                    objects.extend((depth,7,band) for depth,band in showers)
            def mouth(actor):
                return self.speech.sample(shot['id'],actor['id'],t) if self.speech else None
            for _,kind,v in sorted(objects,key=lambda v:v[0],reverse=True):
                if kind==1:paint_actor(d,c,p,world,self.cast[v['id']],v,t,image=img,mouth=mouth(v),elapsed=elapsed,apparition=stage.get(v['id']),contacts=contacts.get(v['id']))
                elif kind==2:
                    room_prop,mode=v
                    if mode=='plain':dressing_art.paint(d,c,p,room_prop)
                    else:
                        poly=dressing.doorway_mask_points(room_prop,c)
                        if len(poly)>=3 and max(x for x,_ in poly)>0 and min(x for x,_ in poly)<w:
                            scratch=Image.new('RGBA',img.size)
                            dressing_art.paint(ImageDraw.Draw(scratch),c,p,room_prop)
                            mask=Image.new('L',img.size);ImageDraw.Draw(mask).polygon(poly,fill=255)
                            img.paste(scratch,(0,0),ImageChops.multiply(mask,scratch.getchannel('A')))
                elif kind in (3,4,5):
                    obj,mask=v
                    layer=img.copy();ld=ImageDraw.Draw(layer)
                    if kind==3:
                        if obj.get('_mount'):
                            timber_art.lamp(layer,ld,c,p,obj)
                        elif custom and obj['kind']=='practical':
                            rimba_look.lamp_halo(layer,c,p,obj,world.path_support(obj['at']))
                        world.paint_object(ld,c,p,obj,elapsed,wind,image=layer)
                    elif kind==4:dressing_art.paint(ld,c,p,obj)
                    else:paint_actor(ld,c,p,world,self.cast[obj['id']],obj,t,image=layer,mouth=mouth(obj),elapsed=elapsed,apparition=stage.get(obj['id']),contacts=contacts.get(obj['id']))
                    img.paste(layer,(0,0),mask)
                elif kind==6:
                    leaf,angle,press,mask=v
                    if mask is None:door_art.paint(d,c,p,leaf,angle,press)
                    else:
                        layer=img.copy()
                        door_art.paint(ImageDraw.Draw(layer),c,p,leaf,angle,press)
                        img.paste(layer,(0,0),mask)
                elif kind==7:paint_rain(img,v,p)
                elif kind==8:
                    from .landform_art import polygon
                    polygon(d,c,*v)
                elif v['kind'] in timber.ENCLOSURES:
                    host=next(a for a in bilik_decks if a.source['id']==v['id'])
                    walkers=[(state(a,t)[0],self.cast[a['id']]['height']) for a in shot['actors']
                             if a['id']!=observer and not ghost.is_ghost(self.cast[a['id']])]
                    bilik_art.paint(img,d,c,p,host,world.objects.values(),flashlight=flash,walkers=walkers,door_angle=leaves.get(v['id'],(None,0))[0])
                elif v.get('_mount'):
                    timber_art.lamp(img,d,c,p,v)
                else:
                    if custom and v['kind']=='practical':
                        ox,oz=v['at']
                        rimba_look.lamp_halo(img,c,p,v,world.path_support((ox,oz)))
                    world.paint_object(d,c,p,v,elapsed,wind,image=img)
            if climate:
                from .weather import illuminate
                img=illuminate(img,weather,inside is not None)
            if holds:pov_art.paint(img,holds,p,self.cast[observer])
            img=grade(img,p)
        edge=min(.58,shot['duration']*.25)
        cut=shot.get('cut')
        if cut=='fade_to_black' and t>shot['duration']-edge:
            img=Image.blend(img,Image.new("RGB",img.size,'#141018'),clamp((t-shot['duration']+edge)/edge))
        elif cut=='fade_from_black' and t<edge:
            img=Image.blend(img,Image.new("RGB",img.size,'#141018'),1-clamp(t/edge))
        paint_title(img,shot.get('title_overlay'),t)
        if subtitles and self.project['captions']=='burn':
            if self.karaoke:
                seq=self.caption_groups.get(shot['id']) if self.caption_groups is not None else None
                if seq is None:
                    seq=tuple(g for cue in shot.get('captions',[]) for g in karaoke.groups(cue))
                karaoke.paint(img,seq,t)
            else:
                paint(img,shot.get('captions',[]),t,rimba=rimba_look.enabled(p))
        return img

def binaries(*spec):
    for name in spec:
        if shutil.which(name) is None:raise RuntimeError(f"install {name} first (FFmpeg tools)")
def run(cmd,cwd=None):
    return subprocess.run(cmd,cwd=cwd,text=True,capture_output=True,check=True)

def render_video(ep,plan,project,cast,worlds,treat,proxy=False,caption_schedule=(),sound_plan=None):
    binaries('ffmpeg','ffprobe')
    from .speech import prepare
    if sound_plan is None and treat.get('sound_direction'):
        from . import screenplay, speech, sound_direction
        source=screenplay.optional(ep)
        bound=screenplay.bind(source,project,cast,worlds,treat,speech.optional(ep)) if source else None
        sound_plan=sound_direction.compile(ep,project,treat,bound)
    r=Renderer(project,cast,worlds,prepare(ep,project,cast,worlds,treat),treatment=treat,caption_schedule=caption_schedule); out=ep/'final';out.mkdir(exist_ok=True)
    fps=plan['fps']; w,h=(450,800) if proxy else (1080,1920)
    partial=out/('preview.video.mp4' if proxy else 'episode.video.mp4')
    target=out/('preview.mp4' if proxy else 'episode.mp4')
    # Raw stream directly into encoder. One honest native render, never a proxy upscale.
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
        '-s',f'{w}x{h}','-r',str(fps),'-i','pipe:0','-an','-vf','setsar=1',
        '-c:v','libx264','-threads','3','-preset','fast','-crf','17' if not proxy else '21',
        '-pix_fmt','yuv420p','-movflags','+faststart',str(partial)]
    process=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for row,s in zip(plan['timeline'],treat['shots']):
            for frame in range(row['frames']):
                time=frame/fps
                process.stdin.write(r.frame(s,time,row['start']+time,(w,h)).tobytes())
            print(f"Rendered {s['id']} ({row['frames']} frames)",flush=True)
        process.stdin.close()
        if process.wait():raise RuntimeError("ffmpeg video encoding failed")
    except BaseException:
        if process.poll() is None:process.kill()
        process.wait();partial.unlink(missing_ok=True)
        raise
    finally:
        r.close()
    try:
        mix_external(ep,partial,target,treat.get('audio',[]),plan['frames']/fps,
                     sample_exact=bool(treat.get('continuity',{}).get('sounds')) or bool(sound_plan),sound_plan=sound_plan)
    finally:
        partial.unlink(missing_ok=True)
    srt(out/'captions.srt',plan,treat['shots'],project['captions']!='off',karaoke_groups=r.caption_groups)
    return target

def mix_external(ep,video,target,cues,length,sample_exact=False,sound_plan=None):
    if not cues:
        video.replace(target);return
    inputs=[]; fx=[];labels=[]
    for i,c in enumerate(cues,1):
        path=ep/c['file']
        import json
        probe=json.loads(run(['ffprobe','-v','error','-select_streams','a:0','-show_entries',
           'stream=duration:format=duration','-of','json',str(path)]).stdout)
        if not probe.get('streams'):raise ValueError(f"no audio track: {c['file']}")
        raw=probe['streams'][0].get('duration') or probe.get('format',{}).get('duration')
        trim=c.get('trim',0.)
        avail=float(raw)-trim if raw not in (None,'N/A') else length
        desired=c.get('duration',length-c['start'])
        if c.get('duration') and desired>avail+.035:raise ValueError(f"audio cue longer than source: {c['file']}")
        dur=min(length-c['start'],desired,avail)
        if dur<=0:raise ValueError(f"no audible time after trim: {c['file']}")
        if c.get('fade_in',0)+c.get('fade_out',0)>dur:raise ValueError(f"audio fades exceed source: {c['file']}")
        inputs+=['-i',str(path)]
        chain=f'[{i}:a]atrim=start={trim:.6f}:duration={dur:.6f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,volume={c.get("gain",-6):.2f}dB'
        if c.get('fade_in',0):chain+=f",afade=t=in:st=0:d={c['fade_in']:.6f}"
        if c.get('fade_out',0):chain+=f",afade=t=out:st={dur-c['fade_out']:.6f}:d={c['fade_out']:.6f}"

        if sound_plan:
            from .sound_direction import mix_filters
            extra=mix_filters(sound_plan,i-1,c)
            if extra:chain+=','+','.join(extra)
        delay=f"{round(c['start']*48000)}S" if sample_exact or sound_plan else str(round(c['start']*1000))
        chain+=f",adelay={delay}:all=1[a{i}]"
        fx.append(chain);labels.append(f"[a{i}]")
    limit=f"{sound_plan['ceiling']:.6f}" if sound_plan else '0.90'
    fx.append(''.join(labels)+f"amix=inputs={len(labels)}:normalize=0,alimiter=limit={limit}:level=0:latency=1,apad,atrim=duration={length:.6f}[mix]")
    tmp=target.with_name(target.stem+".mixing.mp4")
    try:
        run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(video),*inputs,
         '-filter_complex',';'.join(fx),'-map','0:v:0','-map','[mix]','-c:v','copy',
         '-c:a','aac','-b:a','160k','-movflags','+faststart',str(tmp)])
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)
