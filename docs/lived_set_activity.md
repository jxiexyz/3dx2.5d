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
