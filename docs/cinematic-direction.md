# Intent-driven cinematography in Kampung Senja

This is an authorable **camera and review framework**, not a model that reads a story and decides what looks good. Choose a shot because it reveals information or changes a feeling, then let the kit calculate a real view on the shared 2.5D stage. The schema is optional; manual camera keys and existing films still work unchanged.

## Agent workflow

1. Establish who is present, where the audience is, and what the scene is about. Use the existing editorial workflow to link a beat to visible evidence and a reviewed frame.
2. For each shot, record the beat, who acts/observes, what the audience should learn, what is concealed, emotional intent, and the continuity from the preceding shot. Match world position, face and eyeline before adding movement.
3. Choose a size, angle, target and movement that serve that decision. A locked wide can orient; a slow push can give a reaction time to register. A hidden view or negative space often does more for suspense than shaking or repeatedly zooming.
4. Pick **one** camera owner per shot: manual `camera` keys; `direction` compiled view; `pov` character-eye view; or the existing [optical zoom](zoom-optik.md). Use an intentional cut to switch perspective when a single take would obscure the action.
5. Run `plan → review → stills/preview → revise → approve → render → validate --decode`. Inspect the actual portrait playback. Measure geometry separately from the subjective questions “Was the reveal legible?” and “Was the move motivated?” The kit never claims to approve pacing, taste or retention automatically.

## Structured directed camera

Add this optional object to a shot whose ordinary `camera` has **one** seed key:

```json
{
  "direction": {
    "intent": "Let Raka register that the marker confirms the message.",
    "emotion": "concern",
    "angle": "three_quarter",
    "size": "medium",
    "movement": "push",
    "range": [0.31, 1.4],
    "amount": 0.14,
    "side": "right",
    "target": {"kind": "actor", "id": "raka"},
    "continuity": "Raka stays on the same ground mark; his torch has lowered."
  }
}
```

- **Size** selects lens and physical distance appropriate to `extreme_wide`, `wide`, `full`, `medium_wide`, `medium`, `medium_close`, `close`, `extreme_close`, `insert`, or `two_shot`. A two-shot needs `secondary`, the ID of another staged actor. Use `insert` for a prop or its authored `part`. Some templates intentionally crop the body, not the target face.
- **Angle** is an actual viewpoint: `eye`, `low`, `high`, `profile`, `rear`, `three_quarter`, or `over_shoulder`. The last needs an `observer` distinct from the target and uses their position, choosing a shoulder via `side`; supports locked, push and pull. A shoulder is an intentional foreground overlap, not a first-person POV.
- **Movement**: `locked` (stable relative to the chosen subject), physical `push`/`pull`, sideways `truck`, `arc`, and `dolly_zoom`. A dolly zoom changes distance and lens together so the main subject's approximate projected size holds as background perspective changes. Ordinary optical zoom uses `zoom` and holds the eye at a fixed point. The resolved camera still tracks an authored moving mark; `locked` here describes no added move, not world fixation on a moving actor.
- **Time and composition**: `range: [start,end]` establishes holds in shot seconds; `amount` is the proportional strength (or arc size), with conservative emotion-specific defaults when omitted. Emotion never silently adds moves. Optional `screen: [x,y]` uses normalized coordinates. The kit lens value is scaled to portrait frame height; the report shows approximate vertical field of view, not a claimed physical millimetre equivalent.
- **Review** emits evaluated eye positions, FOV, target coordinates and timing from the same camera used by rendering. It flags solid cabin intersections and repeated identical setups for inspection. For 180°/screen direction and audio edits such as J/L cuts, make and review the explicit continuity and treatment choices; no semantic auto-editor.

## First-person POV with hands

Author the **observer's normal actor mark and facing** in that shot. Their eye comes from the articulated head. Existing `camera.look`, lens and timing define where that eye looks; the drawn body is omitted in its own shot, not removed from the world. A regular surrounding shot still shows that person. Do not point behind a head to imitate an impossible neck turn; write a real head/body turn and keep geography.

List portable equipment in the same world, separately from fixed scenery:

```json
{
  "handheld": [
    {"id":"phone","kind":"phone","color":"#333b43",
     "screen":{"title":"Pesan dari Iwan","body":["Cari tanda kecil","di kiri pintu."]}},
    {"id":"torch","kind":"flashlight","color":"#42504d"}
  ]
}
```

Example shot field:

```json
{
  "pov": {
    "observer": "raka",
    "intent": "Let the audience read the clue Raka cannot yet see on the wall.",
    "hands": [
      {"side":"left","item":"phone","screen":[0.43,0.55],"distance":0.35,
       "show":[0.16,2.68],"reveal":0.40}
    ]
  }
}
```

- Up to one item per left/right hand. The item's centre uses normalized portrait `screen` and a `distance` in metres from the virtual eye. The cuff, forearm, palm, and fingers connect to that grip. `show` and `reveal` raise/lower the entire unit, not just the object. Avoid crossing forearms unless directed through a separately built rig.
- A phone is a real framed illustrated object with localized diegetic text, not a subtitle or a branded overlay. Use one short title and one or two short message lines. Keep above burned captions and give it a readable hold. Never place an unrelated clue on the screen.
- A torch's hand can add `"beam":{"building":"rumah_bilik","side":"front","at":[-1.14,1.43],"radius":0.76,"strength":0.77}`. The camera and torch share world coordinates; the target `at` means wall-local lateral metres and height over that floor. This local patch only affects the selected solid bilik panels; it cannot turn them transparent. It does not apply to open windows, generate a volumetric cone, or light every unrelated material. A physically blocked beam is suppressed.
- Another handheld item needs no new renderer if stylized flat art is enough: `kind: "custom"`, `size: [width_m,height_m]`, and normalized `shapes` polygons with their own colors. This covers cards, notes, badges and simple tools. A complex weapon, mechanism, rotating 3D prop or a third-person prop exchange is **not** inferred from these fields. In this demo the hand raises after the POV cut and lowers before leaving; there is no implicit world inventory or rig handover.
- Preview the before/POV/after cut in sequence. The review checks staged observers, left/right placement, shot timing, selected receiver, line of sight through cabin walls and caption competition at samples. The POV arms are a camera-space illustration with a coherent grip, not full body IK.

## Rehearsal

```sh
python main.py init --episode tanda_pov
python -m examples.pov_story --episode tanda_pov
python main.py plan --episode tanda_pov
python main.py review --episode tanda_pov
python main.py stills --episode tanda_pov
python main.py render --episode tanda_pov --proxy
python main.py approve --episode tanda_pov --by "Reviewer" --note "Check approach, phone, beam, and reaction."
python main.py render --episode tanda_pov
python main.py validate --episode tanda_pov --decode
```

The silent native demo establishes Raka, reveals a phone message from his physical eyeline, illuminates the left side of the same door with his other hand, then returns to a directed reaction. Unit tests exercise authored handheld art, framing, perspective movement, over-shoulder, two-shot, dolly zoom and the actual beam effect. Keep clean finishing; no TTS, added shake or roll is required.

### Scope of the current directing slice

Useful implemented choices are listed above. Automatic story interpretation, automatic semantic cut revision, free camera collision/occlusion for every mesh, optical DOF/rack focus, handheld shake/roll, true overhead/aerial/crane rigs, cloth/hand contact physics and all genre-specific examples from the larger brief are not claimed as complete. Use manual keys and edit grounded on the story where appropriate; don't invent unsupported fields or call the renderer a 3D physics system.

For a second working rehearsal using two different people and a forest setting, run `main.py init --episode arah_bambu` and `python -m examples.direction_lab --episode arah_bambu`, then the normal review/master flow. It renders a two-shot, a real over-shoulder setup and a restrained dolly zoom; review records the physical camera move and varying lens.
