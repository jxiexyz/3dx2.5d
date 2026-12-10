# Living scenes: direct people, not a queue of words

Use `python main.py init --episode new_story --living` for cinematic, [causality](kausalitas-cerita.md) and performance checks. Earlier `--causal`, `--cinematic`, and old episodes still work. Existing episodes can opt in with `narrative.living`; set project `living_scene:true` to require it.

## One scene, parallel tracks

Stage what people actually do before, during, and after a line. A memory or the origin of a journey can accompany walking. Dialogue can accompany work. A listener can glance, wait, or continue a meaningful task. Share one clock across cuts for body, head, each hand, camera, voices and ambience/effects. A moving camera or wind is not character performance.

Stillness can convey listening, waiting, or a decision. Do not add random idle gestures to pass validation. In a reveal, [give the original source priority](voice-first-experience.md), not narration over a knock, whistle or voice. Match actor positions and prop grips from the last frame of one setup to the first of the next. Explain real missing time with `continuity_reason`; do not use it to hide a teleport.

## Rendered controls

- Keep the existing `path`, `acting`, terrain contact and furniture support. Plant the actor before walking, and use walk while the mark travels. On an illustrated rig, `travel:"back"` on `act:"walk"` lets an actor step backward while facing the handle or speaker; each foot remains on its correct body side. Stop and use a full turn for a major change of forward direction.
- `actor.head_keys:[{t:0,yaw:0},{t:1.4,yaw:-20,ease:"smooth"},…]` is relative to the illustrated torso. Range is ±32°; space keys at least .12s apart. Do not stack it with nonzero `acting.glance`. Hips, feet and travel remain independent; relevant bed poses keep the neck neutral.
- `actor.gestures:[{hand:"right",start:3.11,touch:3.39,hold:3.42,end:3.54,at:[x,y,z]}]` blends a reach, optional hold, and release to a fixed world point through IK. Use explicit `heading` and illustrated rig. One wrist cannot perform overlapping reaches or compete with a door/prop constraint. Check the mark on the observed surface; this is not a universal collision solver.
- Use `treatment.continuity.props` for holder, grip and support; use `treatment.doors` for hinge, leaf, handle, operator and clearance. A gesture does not replace either state track.

## Audit contract

`narrative.living = {tracks:[…], events:[…], holds:[…]}`. Each track includes `id,actor,lane,role,from:{shot,t},to:{shot,t},intent`. Lanes are `body|head|left_hand|right_hand`; roles are `primary|secondary`. Tracks can run across cuts inside one scene. Choose meaningful motion, not one track per frame. A secondary track overlaps primary performance but cannot own the same actor/lane. A deliberately still passage can declare `static_intent`.

| Event | Real binding |
|---|---|
| `cue` | Scheduled cue ID, including timing-only captions for rehearsal |
| `sound` | Local audio index with `role:fx` |
| `touch` | `actor,hand,at:{shot,t}` at the actual touch frame |
| `mark` | `actor,at,mark:[x,z]`, optionally radius; the actor must actually arrive |
| `pickup/release` | `actor,target,at` at the grip/rest transition on the existing track |
| `door` | `actor,target,at` at the start of a swing they operate |

`after:[{event,edge:"start"|"end"}]` requires the response to follow a source edge (default start). `sync:{event,seconds}` aligns real events such as wood touch and knock onset. `holds:[{cue,actor,at:{shot,t},reason}]` permits a deliberately held narrator interval when the actor is still framed. In `script-review.json.living_readthrough`, fill `status,movement,continuity,holds_checked` from the review template; do not auto-pass or fabricate user approval.

Bound checks use frame time and samples from the rendered rig, including wrist IK. They look for competing lanes, late triggers, an idle pose sliding, continuous-cut jumps, insertions into near-identical framing, and speech with too little measured main action. The working VO threshold is about 35% measured primary performance unless a hold is justified. That is a diagnostic, not an artistic quota. A head/hip projection does not prove the audience can see around walls, people or foreground props: watch the framing and contacts.

```sh
python main.py init --episode uji_pulang --living
python -m examples.living_home --episode uji_pulang
python main.py narrative --episode uji_pulang --draft
# Turn the review template into script-review.json with an actual editor.
python main.py narrative --episode uji_pulang --draft --action approve --by "Actual editor" --note "What was checked"
python main.py plan --episode uji_pulang
python main.py narrative --episode uji_pulang
python main.py storyboard --episode uji_pulang
python main.py render --episode uji_pulang --proxy
# Watch the render, then review, approve, render and validate --decode.
```

**Sampai Sebelum Magrib** is a 29.8s dialogue timing rehearsal. Deni and Sari walk during context VO, reach the porch, greet, and put a bag on the chest. The knock matches actual contact. Nini stops folding, turns and responds, opens the door and takes the bag. Both visitors pass the threshold before the door closes. `--case static` holds the cast during VO while the camera moves, producing `LIVING_STATIC_VO`. Speech is captioned; only local wood effects and ambience are audible. Use external recordings for spoken performances. No voice engine or ElevenLabs call is involved. For the newer place-first example use [the opening guide](pembuka-tempat-dan-tokoh.md).
