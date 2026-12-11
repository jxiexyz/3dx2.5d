# Lived-in sets: place, use, evidence, access

Build a place people use, not piles of scenic objects. A market is defined by
trading and circulation, not one house named "market." A workshop has work in
progress and hands that can reach storage, not a machine centered in an empty
room. A closed market, a temporary farm stall and an empty garage are also valid
when their condition is the point of the shot.

## Design from use, not from density

1. **Name the use now.** What happens here today? Who gets here, what do they
   reach for, and what stays where? If the place is shut, weathered shutters,
   stacked crates or one hand-painted notice can show it without crowds.
2. **Block the route first.** Draw the entrance, aisle, turn and exit. Give the
   main actor a camera-visible gap and real distances. Park equipment beside the
   route. Open shelves and door swing must not suggest impossible access.
3. **Build distinct functions using measured art.** Put transaction at the
   counter; stock behind, under or to the side. Put parts near the workbench and
   hang hand tools near the work. Use [episode-local components](extend_world.md)
   for repetitions with changes in materials, sizes, orientation and what is
   stocked. Use [settlement shells](three_settlement.md) for the few background
   roofs that imply a wider neighborhood. No crowd, vehicle, stock or prop is
   placed automatically. Use [anchored dressing and light](three_set_direction.md)
   for interior work; don't place a light through a solid wall or a tool through
   an opening.
4. **Compose at least the necessary angles.** A receiver/foreground frame,
   a clear activity, and a deeper continuation can fit even in portrait.
   Stagger depth rather than making a symmetrical set of vendor copies.
   A useful crate under a stall, partly occluded, says more than six foreground
   random objects. Preserve individual store names on actual
   [sign surfaces](three_signage.md), not subtitles. Let a major route or stall
   disappear around geometry, not abruptly mid-frame.
5. **Show one useful human sign of use where motivated.** A vendor waiting behind
   the counter, a repair underway, an opened tool case or a bike parked off the
   lane is enough. Keep ordinary activity before dialogue. If people are absent,
   carry the history through placement, not fake movement or decorative clutter.

## Production review contract

`worlds.json` can opt in to a functional evidence layout. List only real unique
object placement or part IDs, not semantic guesses or catalog IDs. A single
assembly can serve different named functions when the groups reference distinct
parts; the same geometry is not counted as two groups.

```json
{
  "set_activity": {
    "use": "Repair is in progress. Arrivals leave the walkway clear.",
    "groups": [
      {
        "id": "bench",
        "function": "Clamp a small part on the service bench.",
        "evidence": [{"object": "mesin_cap", "part": "desk"}]
      },
      {
        "id": "parking",
        "function": "Keep the customer motorbike beside the entry.",
        "evidence": [{"object": "motor_pelanggan"}]
      }
    ],
    "keep_clear": ["jalur_servis"]
  }
}
```

`treatment.json`: add `activity_view` only to shots that promise the audience
can read one or more of those functions. A wide may promise two exchanges; a
tight reaction of the customer need not show a single stall. An intentional
isolated scene may declare one function or none. For a cut with delayed visibility,
set `sample` (fraction 0–1 of that shot) to the readable beat. Default: midpoint.

```json
{
  "activity_view": {
    "expects": ["bench", "parking"],
    "why": "Orient the audience to repair and parking before cutting inside.",
    "sample": 0.55
  }
}
```

Run `plan` then `review`: unknown IDs, repeated evidence and missing paths
are validated at load. Review reports measured projected sizes and each group's
candidate geometry at the actual camera/timeline sample, then flags a group
with no plausible on-frame candidate. It also tests authored objects from the
groups (their real parts, not just the nominated label) against the listed
path corridors at those samples, reporting the crossing part and position if
it is in ordinary walk/head space. This **does not** force a new art style,
number of market stalls, occupancy or prop count. It is advisory: bounds can't
know if scenery behind a foreground object is truly visible, if an object looks
recognizable, or if a person can pass every frame. Review the real stills at
phone size. The geometry path test is a sampled authored-assembly check, not a
physical collision engine, building audit or crowd navigation.

## Reproduce the two original sets as stills

```bash
python main.py init --episode ruang_terpakai
python -m examples.three_lived_places --episode ruang_terpakai
python main.py plan --episode ruang_terpakai
python main.py review --episode ruang_terpakai
python main.py stills --episode ruang_terpakai
```

Use another newly initialized episode with `--bare` for matched art-direction
comparison. These are deliberately original comparison scenes, not exact frames
of an earlier film. The example's market components include roofs, independent
posts, counters, trays, food/drink silhouettes and sign panels; change them for
another marketplace. The workshop provides a shelter, tools, rack, task bench and
stationary metric motorcycle built from 3D parts (no vehicle animation or new
physics). The workbench has a reusable measured press design. Do not confuse
example assets with mandatory production templates. For example, a home, clinic,
dock or school can instead declare the actual objects and functions of that set.

## The place is active before the lead arrives

Start from **what people are doing at this hour**, not from a crowd or
decoration quota. A closed reading room can hold a book waiting to be shelved,
an unfinished log, and light through a real side window. A water-refill bay
can have one person preparing a work surface before the first customer. A
mountain checkpoint can just show recently used equipment and a clear
approach. Keep one purpose legible behind the story's focal action. Use close
and reverse stills to verify that the activity remains readable and the place
actually continues outside the frame. No title, palette, lighting, camera
preset, ambient motion, or background person is added automatically.

For an optional small number of independently animated residents, add
`set_activity.life` to the existing functional groups. These are **silent
set residents**, not a second source of narrative acting:

```json
{
  "condition": "Preparing the depot before its first customer",
  "why": "Show a real routine already underway; leave the public lane clear.",
  "residents": [{
    "id": "yadi",
    "group": "prepare",
    "routine": "Steadies the empty return jug while sliding it into its working position.",
    "heading": 180,
    "path": [{"t": 0, "at": [0.014, 7.9]}],
    "acting": [{"t": 0, "act": "look", "face": "front"}],
    "gestures": [{
      "hand": "right", "start": 0.42, "touch": 1.03, "hold": 2.75, "end": 3.23,
      "socket": {"object": "galon_siap", "socket": "rim"}
    }]
  }]
}
```

- Choose an existing illustrated **cast ID** that does not also appear in a
  shot or another resident lane. Up to four residents per world; an omitted or
  empty list is a legitimate authored quiet set. Use the real [crowd kit](crowd.md)
  for extras at scale, ordinary shot actors and continuity for someone speaking,
  owning a carried prop or interacting with the main cast/door.
- The resident occupies the same physical xyz space and uses the same Hybrid
  depth, illustration, foot contact, signed heading, lighting and wrist solver
  as a regular actor. In `path`/ `acting`, `t` is **episode** picture seconds,
  not seconds since the latest camera cut. Both start at zero; completed paths
  and actions hold their sample, not a looping animation. Use a physical
  off-camera route or architecture for an entrance/exit; there is no visibility
  switch in this lane. A story-time jump is not a physics fast-forward; for
  a materially different later state use an authored later track state, or
  another measured world with a separate resident lane.
- `idle`, `walk`, `look` and `turn` reuse existing actions. `heading` is a world
  angle, and `face` a consistent starting hint. Use continuous walkway keys
  during `walk` (optional `step_m`), then settle before a new task. `turn_to` and
  `turn_seconds` use the normal whole-body turn. Checks reject teleports,
  implausible speeds, open-water paths and paths through enclosed solid walls.
  This isn't automatic navigation, crowd avoidance, or a general swept-body
  collision test. Check bodies, thresholds, door leaves and sightlines.
- A gesture is an eased wrist reach, physical held contact, then release. Link
  it to a real component socket on a part named in the group's evidence (or a
  group naming the whole object). The solver rejects unreachable held targets.
  Use no gestures if the activity doesn't need them. Align the order: reach,
  touch, move together, then release. Do not key a moving prop as a conflict
  with an independent hand.

A registered component placement can now opt into a **rigid translation**
in its scaled local coordinates. This shifts every part, named socket, and
attached sign as one piece on the same episode clock. Keep the first
`at: [0,0,0]` offset at time zero. Keep the entire body on its measured table
or floor; this does not simulate mass, friction, lift or collision. Choose
`shift` **or** the existing per-part `motion`, not both for one instance:

```json
{
  "id": "galon_siap",
  "component": "waiting_jug",
  "at": [-0.28, 7.42],
  "lift": 0.861,
  "shift": [
    {"t": 0, "at": [0, 0, 0]},
    {"t": 1.35, "at": [0, 0, 0]},
    {"t": 2.65, "at": [0.28, 0, 0], "ease": "smooth"}
  ]
}
```

For an interior, a registered component instance may also use
[`room_anchor`](three_set_direction.md) with the same checked local placement
as an authored object. Ordinary shell, wall, floor and landing checks still
apply. Author one light near an actual open window or fixture, not a
full-frame brightening. Use a fixed reading surface or clear access, not
items dispersed across the main foot zone.

For evidence only, add `"moments":[{"t":0,"why":"Already working at the counter."}]`
to an existing `activity_view`. Here `t` is **shot-local**: a still marks the
nearest existing frame, while the resident and prop sample **episode** time
even after a cut. Use up to five distinct ordered marks per shot. Review
records the routine, projected candidates, contact phases and path
clearance at marked frames. Bounds do not prove that people/parts are
unoccluded or that the intended action reads; inspect actual thumbnails.
No automatic success criteria or approval are introduced.

Two **composable studies**, not inherited settings:

```sh
python main.py init --episode depot_study --renderer threejs
python -m examples.three_set_life --episode depot_study --setting depot
python main.py plan --episode depot_study
python main.py review --episode depot_study
python main.py contact-sheet --episode depot_study --proof
python main.py contact-sheet --episode depot_study --proof --verify
```

Use a new initialized episode with `--setting reading` for the closed room
without residents. Use `--plain` in a separate newly initialized episode for
matched comparisons (no resident/jug motion in the depot, base dressing in
the room). These studies request stills only; use actual sequenced playback
for judging a finished film. In a structured [story-plan](story_plan.md), add
`set_life` to scene `needs` only when these controls serve the story. The
planner recommends the existing authoring fields; it does not fill a scene.
