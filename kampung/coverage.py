"""Review picture attention, geography and what is heard across edit boundaries."""
from collections import defaultdict
from math import hypot
from statistics import median
from . import facing, ghost
from .character_art import joints
from .cut_sound import clock
from .motion import sample
from .pov import solid_between
from .world import World
from .zoom import view, _prop

SUGGEST = {
    "place": "Orient the viewer with a readable landmark or relation; move only when it reveals geography.",
    "action": "Keep the hands, object and contact together for the action. Use a full body only if the mechanics matter.",
    "exchange": "Compare a shared frame, medium or motivated OTS. Stay with a listener when their reaction is the new information.",
    "reaction": "Test a tighter chest/face frame or an off-center hold. The speaker can stay out of picture.",
    "detail": "Use a grounded insert only when the detail adds a clue or necessary physical evidence; preserve the audio thread.",
    "subjective": "Show whose view it is through neighboring objective geography; use real POV when useful.",
    "hold": "Maintain visual attention while the meaning changes; do not move or cut merely to add coverage.",
}


def check(shot, objects):
    """Fast structural checks called by the normal load/plan flow."""
    q = shot.get("coverage")
    if not q:
        return
    label = shot["id"]
    ids = {a["id"] for a in shot["actors"]}
    p = q["watch"]
    kind, ident = p["kind"], p["id"]
    if ident not in {"actor": ids, "prop": objects, "world": {shot["world"]}}[kind]:
        raise ValueError(f"{label}: coverage.watch must reference an actual staged actor, prop or this world")
    if "part" in p and (kind != "prop" or objects[ident]["kind"] != "authored" or
                         p["part"] not in {r["id"] for r in objects[ident]["parts"]}):
        raise ValueError(f"{label}: coverage.watch.part must reference an authored prop part")
    if q["purpose"] in ("reaction", "exchange") and kind != "actor":
        raise ValueError(f"{label}: reaction/exchange coverage needs an actor to watch")
    if q["purpose"] == "detail" and kind != "prop":
        raise ValueError(f"{label}: detail coverage needs a prop or prop part")
    if q["purpose"] == "subjective" and "pov" not in shot:
        raise ValueError(f"{label}: subjective coverage needs existing POV camera configuration")
    if q.get("eyeline") and (kind != "actor" or q["eyeline"] not in ids - {ident}):
        raise ValueError(f"{label}: coverage.eyeline needs a different staged actor")
    if q.get("axis") and not set(q["axis"]["pair"]).issubset(ids):
        raise ValueError(f"{label}: both coverage axis anchors must have actual positions in this shot")


def _actor(shot, preferred):
    select = preferred or shot.get("direction", {}).get("target", {})
    if select.get("kind") == "actor":
        return select["id"]
    key = shot.get("focus")
    ids = {a["id"] for a in shot["actors"]}
    return key if key in ids else next(iter(ids), None) if len(ids) == 1 else None


def _mark(w, design, a, t, elapsed, c):
    x,z = sample(a["path"],t,"at")
    y = w.path_support((x,z),continuous=True)
    h = design["height"]
    if ghost.is_ghost(design):
        p = ghost.anchors(w,design,a,t,elapsed)
        return p["head"], [p["base"]], None
    if design.get("rig") == "illustrated":
        j,_,_ = joints(w,design,a,t,c)
        return j["head"], j["feet"], (j["body_angle"], j["head_yaw"])
    # Legacy hints are camera-facing by design, only classify the explicit front pose.
    from .poses import active
    hint = 0. if active(a,t)[1]["face"] == "front" else 90.
    return (x,y+.92*h,z), [(x,y,z)], (hint,None)


def _inside(p,c):
    return bool(p and .055*c.width < p[0] < .945*c.width and .055*c.height < p[1] < .91*c.height)


def _axis(c,a,b):
    dx,dz=b[0]-a[0],b[1]-a[1]
    ox,oz=c.eye[0]-.5*(a[0]+b[0]),c.eye[2]-.5*(a[1]+b[1])
    norm=hypot(dx,dz)*hypot(ox,oz)
    return (dx*oz-dz*ox)/norm if norm>.16 else 0.


def _sign(v):
    return 1 if v>.19 else -1 if v<-.19 else 0


def speaker_face(w,shot,cast,who,first,end,shot_start,fps):
    """Geometric face availability. A shoulder/forehead edge is not a speaking face."""
    a=next((r for r in shot["actors"] if r["id"]==who),None)
    if a is None or who==shot.get("pov",{}).get("observer"):
        return False
    for frame in sorted({first,(first+end-1)//2,end-1}):
        t=(frame-shot_start)/fps
        c=view(1080,1920,shot,t,w,cast,frame/fps)
        head,_,angles=_mark(w,cast[who],a,t,frame/fps,c)
        xz=sample(a["path"],t,"at")
        if angles and angles[1] is not None and abs(facing.relative(c,xz,angles[1]))>137:
            continue
        point=c.point(head)
        if (point and .06*c.width<point[0]<.94*c.width and
                .06*c.height<point[1]<.89*c.height and not solid_between(w,c.eye,head)):
            return True
    return False


def audit(project,cast,worlds,treatment,schedule=(),beats=()):
    shots=treatment["shots"]
    fps=project["fps"]
    offsets,_=clock(shots,fps)
    bmap=defaultdict(list)
    for b in beats or ():
        ev=b.get("evidence",{})
        if ev.get("shot"):
            bmap[ev["shot"]].append(dict(id=b["id"],channel=b["channel"],target=ev.get("target",{})))
    reports=[]; issues=[]; registry={}; stages={}; front=[]; turns=[]
    from .hand_continuity import Track
    props=Track(treatment,fps,worlds,cast) if treatment.get("continuity",{}).get("props") else None
    previous=None
    def note(shot,code,msg,severity="review"):
        issues.append(dict(shot=shot["id"],code=code,message=msg,severity=severity))
    for shot in shots:
        sid=shot["id"]; beginning,n,_=offsets[sid]
        elapsed=beginning/fps
        if previous and previous["world"]!=shot["world"]:
            registry.clear();front.clear();turns.clear()
        previous=shot
        cv=shot.get("coverage",{})
        watch=cv.get("watch") or shot.get("direction",{}).get("target")
        actor_id=_actor(shot,watch)
        if not cv and not watch:
            if actor_id:
                watch=dict(kind="actor",id=actor_id)
            else:
                watch=next((e["target"] for e in bmap[sid] if e["target"].get("kind")=="prop"),None)
        # Explicit attention wins over ordinary focus, including foreground OTS shoulders.
        if watch and watch["kind"]!="actor":
            actor_id=None
        subject=next((a for a in shot["actors"] if a["id"]==actor_id),None)
        if shot.get("pov",{}).get("observer")==actor_id:
            subject=None
        wid=shot["world"]
        if wid not in stages:
            stages[wid]=World(worlds[wid])
        w=stages[wid]
        axes=cv.get("axis")
        pair=tuple(sorted(axes["pair"])) if axes else ()
        actors={a["id"]:a for a in shot["actors"]}
        samples=[]; look_errors=[]; sides=[]
        duration=max(0.,(n-1)/fps)
        for i in range(7):
            t=duration*i/6
            c=view(1080,1920,shot,t,w,cast,elapsed+t)
            row=dict(t=round(t,3))
            if pair:
                coords=[sample(actors[a]["path"],t,"at") for a in pair]
                sides.append(_axis(c,*coords))
            if subject:
                head,feet,angles=_mark(w,cast[actor_id],subject,t,elapsed+t,c)
                px=c.point(head)
                toes=[c.point(f) for f in feet]
                tall=cast[actor_id]["height"]*c.lens/max(c.near,c.depth(head))
                row.update(in_frame=_inside(px,c) and not solid_between(w,c.eye,head),
                           feet_in_frame=bool(toes) and all(_inside(z,c) for z in toes),
                           height_fraction=round(tall,3),
                           front=bool(angles and abs(angles[0])<40),
                           x=round(px[0]/c.width,3) if px else None)
                if cv.get("eyeline") and angles and angles[1] is not None:
                    other=actors[cv["eyeline"]]
                    x,z=sample(other["path"],t,"at")
                    angle=facing.from_vector(x-head[0],z-head[2])
                    look_errors.append(abs(facing.wrap(angle-angles[1])))
            elif watch and watch["kind"]=="prop" and watch["id"] in w.objects:
                moved=props.sample(w,shot,elapsed+t)[0] if props else {}
                a=_prop(w,moved.get(watch["id"],w.objects[watch["id"]]),watch,elapsed+t)
                row.update(in_frame=_inside(c.point(a),c) and not solid_between(w,c.eye,a))
            samples.append(row)
        shown=sum(bool(a.get("in_frame")) for a in samples)
        size=median(a["height_fraction"] for a in samples if "height_fraction" in a) if subject else None
        full=bool(subject and shown>=5 and sum(a["feet_in_frame"] for a in samples)>=5 and .31<=size<=.90)
        front_full=bool(full and sum(a["front"] for a in samples)>=5)
        if cv and watch["kind"] in ("actor","prop") and shown<4:
            note(shot,"COVERAGE_TARGET_OUTSIDE","The authored picture subject is not safely visible in most sampled frames. Reframe, retime, or choose the actual subject.","blocker")
        if look_errors and median(look_errors)>70:
            note(shot,"COVERAGE_EYELINE","The visible head mostly points away from the authored partner. Check the actual gaze/stance before reversing.")
        if sides:
            mode=axes["mode"]
            first,last=_sign(sides[0]),_sign(sides[-1])
            prev=registry.get(pair)
            if mode=="neutral":
                if max(map(abs,sides))>.18:
                    note(shot,"COVERAGE_FALSE_NEUTRAL","This is not a neutral setup: the camera remains visibly to one side of the authored line.","blocker")
                else:
                    registry.pop(pair,None)
            elif mode=="cross":
                if not (first and last==-first and (not prev or first==prev[0])):
                    note(shot,"COVERAGE_CROSS_NOT_SHOWN","A motivated crossing must begin on the established side and continuously finish on the other side inside this shot.","blocker")
                if last:registry[pair]=(last,sid)
            else:
                violations=[_sign(x) for x in sides if _sign(x)]
                if violations and (len(set(violations))>1 or prev and violations[0]!=prev[0]):
                    ref=f" from {prev[1]}" if prev else ""
                    note(shot,"COVERAGE_AXIS_FLIP",f"Camera crosses the actor relationship line{ref} without a demonstrated neutral or visible crossing.","blocker")
                if violations:registry[pair]=(violations[-1],sid)
        start=beginning; end=start+n
        speaking=[q for q in schedule if q["channel"]=="dialogue" and q["first_frame"]<end and q["end_frame_exclusive"]>start]
        during=[dict(cue=q["id"],speaker=q["speaker"],watch=actor_id,crosses_in=q["first_frame"]<start,
                     crosses_out=q["end_frame_exclusive"]>end,playback=q["playback"])
                for q in speaking]
        if cv.get("purpose")=="hold":front.clear()
        elif front_full:
            front.append(sid)
            if len(front)==3:
                note(shot,"COVERAGE_FRONT_FULL_RUN","Three neighboring frames return to frontal full-body coverage. Check whether the pivot belongs on a listener, an object, a shared frame or a sustained hold rather than another stage-wide cut.")
        else:front.clear()
        talks=[q for q in speaking if 0<=q["first_frame"]-start<=max(2,round(fps*.15))]
        if subject and len(talks)==1 and talks[0]["speaker"]==actor_id and cv.get("purpose") not in ("hold","action"):
            turns.append((sid,actor_id))
            if len(turns)>4:turns=turns[-4:]
            if len(turns)==4 and turns[-4][1]==turns[-2][1]!=turns[-1][1]==turns[-3][1]:
                note(shot,"COVERAGE_CUT_PER_TURN","Four cuts land on alternating speakers as each line starts. Check for a useful listening hold or continuous line across a clue instead; a fast exchange can be intentional.")
        else:turns.clear()
        leads=bmap[sid]
        pick=cv.get("purpose")
        if not pick:
            channels={b["channel"] for b in leads}
            pick=("place" if "environment" in channels else "detail" if watch and watch["kind"]=="prop" else
                  "reaction" if actor_id and any(q["speaker"]!=actor_id for q in speaking) else
                  "exchange" if speaking else "action" if "body" in channels else
                  "hold" if "silence" in channels else None)
        if cv or watch or leads or speaking:
            reports.append(dict(shot=sid,purpose=cv.get("purpose"),reason=cv.get("reason"),
                 watch=watch,beat_evidence=leads,rehearsal_option=SUGGEST.get(pick),
                 projected_height_fraction=size,front_full=front_full,samples=samples,dialogue=during,
                 axis=dict(pair=pair,mode=axes["mode"],signed_views=[round(x,3) for x in sides]) if axes else None))
    return issues,reports
