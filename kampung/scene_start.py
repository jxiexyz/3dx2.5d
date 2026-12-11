"""Optional first-state contracts checked against real rig activity and blocking."""
from math import dist
from . import character_art, cut_sound, motion, zoom
from .pov import solid_between
from .world import World


OPTION = (
    "Before blocking the cut, name what already exists or is happening in frame one. "
    "If someone arrives, place them outside the crop or behind a real opening, then play the approach before the address. "
    "A composed place, shared activity, POV or intentional stillness can be the right opening."
)


def _shown(world,shot,cast,actor,t,elapsed, *, edge=False):
    """Approximate projected body, including a margin for arms at camera edges."""
    c=zoom.view(450,800,shot,t,world,cast,elapsed)
    j,_,_=character_art.joints(world,cast[actor["id"]],actor,t,c)
    head,hip=j["head"],j["hip"]
    if solid_between(world,c.eye,head) and solid_between(world,c.eye,hip):
        return False
    tops=c.point(head)
    low=[c.point(hip),*[c.point(x) for x in j["feet"]]]
    points=[q for q in [tops,*low] if q]
    if not points:
        return False
    if edge:
        height=max(p[1] for p in points)-min(p[1] for p in points)
        return (max(p[0] for p in points)+.26*height>0 and
                min(p[0] for p in points)-.26*height<450 and
                max(p[1] for p in points)>.0 and min(p[1] for p in points)-.10*height<800)
    return bool(tops and .035*450<tops[0]<.965*450 and .045*800<tops[1]<.89*800)


def audit(st,data,bound,performance,issue,*,required=False):
    rows=[]
    declared={s["id"]:s.get("start") for s in data["scenes"]}
    track_src={x["id"]:x for x in data.get("living",{}).get("tracks",[])}
    for sid,sc in st["scenes"].items():
        cfg=declared.get(sid)
        if not cfg:
            rows.append(dict(scene=sid,mode="unplanned",suggestion=OPTION))
            if required:
                issue("SCENE_START_REQUIRED",sid,"This new production has no first-state decision for this scene.",
                      "Declare narrative.scenes[].start for each scene, including quiet, empty, group or already-running scenes.")
            continue
        mode=cfg["mode"]
        row=dict(scene=sid,mode=mode,reason=cfg["reason"])
        rows.append(row)
        if mode in ("active","encounter"):
            names=[cfg["work_track"]]
            if mode=="encounter":
                names.extend([cfg["approach_track"],*([cfg["response_track"]] if cfg.get("response_track") else [])])
            if len(set(names))!=len(names) or any(n not in track_src for n in names):
                issue("SCENE_START_TRACK",sid,"An active start needs distinct, existing living performance tracks.",
                      "Bind the actual work, approach, and optional response lanes before planning the edit.")
                continue
        if not bound:
            continue
        project,cast,raw,treat,_,schedule=bound
        fps=project["fps"]; index,_=cut_sound.clock(treat["shots"],fps)
        ids=[q for q in sc.get("shots",[]) if q in index and index[q][2]["type"]!="black"]
        if not ids:
            issue("SCENE_START_NO_PICTURE",sid,"A declared start has no visible shot.",
                  "Bind the declaration to the scene's first rendered picture.")
            continue
        first=ids[0]; opening,n,shot=index[first]
        row.update(shot=first,first_frame=opening)
        if mode=="subjective" and not shot.get("pov"):
            issue("SCENE_START_POV",sid,"The first scene view is not a real authored POV.",
                  "Use actual character-eye camera or choose the real mode.")
        if mode=="ensemble" and len({a["id"] for a in shot["actors"]}-{shot.get("pov",{}).get("observer")})<2:
            issue("SCENE_START_ENSEMBLE",sid,"The declared shared start has fewer than two staged people.",
                  "Use ensemble for actual shared activity, or select a different mode for this first view.")
        if mode not in ("active","encounter"):
            continue
        tracks={x["id"]:x for x in performance["tracks"]}
        work=tracks.get(cfg["work_track"])
        if not work:
            continue  # unresolved rig/timing is reported by the existing living audit
        performer=work["actor"]
        ranges=[(a,b) for z in work["show"] for a,b in z["ranges"]]
        starts=[(a,b) for a,b in ranges if opening<=a<=opening+round(.12*fps)]
        if not starts or work["start"]!=opening or max(b-a for a,b in starts)<max(2,round(.10*fps)):
            issue("SCENE_START_WAITING",sid,"The named work is not visibly in progress at the first picture.",
                  "Start with an in-progress stroke, manipulation, walk or other real rig motion. Camera/environment/idle drift cannot count.")
        row["work"]=dict(actor=performer,track=work["id"],first_shown_frame=min((a for a,b in ranges),default=None))
        if mode!="encounter":
            continue
        approach=tracks.get(cfg["approach_track"])
        cue=next((q for q in schedule if q["id"]==cfg["address"]),None)
        if not approach:
            continue
        who=approach["actor"]
        if (who==performer or not cue or cue["channel"]!="dialogue" or cue["speaker"]!=who or
                not opening<=cue["first_frame"]<opening+n or
                st["cues"][cue["id"]].get("listener")!=performer):
            issue("SCENE_START_ADDRESS",sid,"This continuous encounter needs the entrant's real address to the worker inside its first visible shot.",
                  "Bind a scheduled line and its actual listener; if not showing a first-shot encounter choose another start mode.")
            continue
        f=cue["first_frame"]
        staged={a["id"]:a for a in shot["actors"]}
        a,b=staged.get(who),staged.get(performer)
        if not a or not b or cast[who].get("rig")!="illustrated":
            issue("SCENE_START_ENTRANT",sid,"The approach is not staged as a traveling illustrated performer in the same shot.",
                  "Place both performers in world space even while one is off-frame, then show the entrant step into the composition.")
            continue
        w=World(raw[shot["world"]])
        ts=[i/fps for i in range(f-opening+1)]
        root=lambda o,t:motion.sample(o["path"],t,"at")
        entry=next((i for i,t in enumerate(ts) if _shown(w,shot,cast,a,t,opening/fps+t)),None)
        start_dist=dist(root(a,0),root(b,0))
        at=ts[-1]
        end_dist=dist(root(a,at),root(b,at))
        travel=sum(dist(root(a,t),root(a,u)) for t,u in zip(ts,ts[1:])
                   if motion.action_at(a,t)["act"] in ("walk","run"))
        present=_shown(w,shot,cast,a,at,f/fps) and _shown(w,shot,cast,b,at,f/fps)
        near=cfg.get("max_distance",2.1)
        visible_steps=any(z["shot"]==first and any(x<f and y>=opening+(entry or 0) for x,y in z["ranges"])
                          for z in approach["show"])
        if (_shown(w,shot,cast,a,0,opening/fps,edge=True) or entry is None or entry<round(.18*fps) or
                f-opening-entry<round(.30*fps) or not present or approach["lane"]!="body" or
                approach["start"]<opening or not visible_steps or travel<.43 or
                start_dist-end_dist<.42 or not .48<=end_dist<=near):
            issue("SCENE_START_NO_APPROACH",sid,"The entrant does not move from off-picture into a readable near exchange before speaking.",
                  "Keep the first pose beyond the crop, animate real steps toward the worker, and land with space before addressing them.")
        if not any(a<f and b>=f-round(.46*fps) for a,b in ranges):
            issue("SCENE_START_WORK_STOPS_EARLY",sid,"The worker stops their opening activity before the address could motivate it.",
                  "Keep the routine active until the address or author an earlier, genuinely perceived trigger in a different staging.")
        response=tracks.get(cfg.get("response_track"))
        if response:
            onset=min((a for r in response["show"] for a,b in r["ranges"]),default=-1)
            if response["actor"]!=performer or response["start"]<=f or onset<=f:
                issue("SCENE_START_EARLY_REACTION",sid,"The worker's declared response starts before the cue has reached them.",
                       "Continue the previous action through the cue, then let the new gaze, body, or hand response begin.")
        row.update(entrant=who,entry_frame=None if entry is None else opening+entry,address_frame=f,
                   distance_before_m=round(start_dist,3),distance_at_address_m=round(end_dist,3),
                   walked_m=round(travel,3),playback=cue["playback"])
    return rows
