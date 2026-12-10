# Ground, brick paths and grass verges

For continuous roads, place real extension marks or a route junction using [road continuity](three_routes.md).

Use these optional ground recipes in the **Hybrid Three.js** renderer. They use
the existing location files, metres, 2-D acting and camera. The legacy renderer
remains the default, and previous projects do not change automatically. An
empty scene should still have evidence of use: orient a step, walking line,
wheel route or garden edge before adding any detail.

## Choose the surfaces for the place

| Place | Useful starting choices, not requirements |
| --- | --- |
| House approach | Leave packed brown ground between the steps and its grassy verge. Pave only the route that people actually use. Use a garden or home-yard growth region set back from the doors and stairs. |
| Village lane | Use a narrow brick walk on the shoulder, a dry-foot dirt strip or both as separate footprints. A short crosswise running bond reads differently from a lengthwise one. |
| Urban sidewalk | Separate the sidewalk, asphalt and planted verge. Use longer concrete kerb units on the road side; the paver field keeps its own joints. Keep garages/driveways and roads bare unless there is an intentionally planted strip. |
| Forest or mountain | Author the triangulated terrain, dirt trail and footholds first. Plant shorter and sparser leaves beside the worn tread. Keep some ground bare. Add paving only where the story calls for it (for example, a maintained trailhead). |
| Water edge | Grass is for dry banks, not the channel or bridge decking. End the brick path at the dry landing. Do not pave over a paddy or swamp as a visual shortcut. |

## Fields an agent can actually use

1. Set `"renderer": "threejs"` in the episode's `project.json`.
2. In the appropriate world in `worlds.json`, add optional `earth_material`
   for the low-frequency local damp/dry brown (`color`, `contrast`, `damp`,
   `scale`, `seed`). It is evaluated in **world XZ**, not sprayed over the
   picture. Hybrid also supports it on the triangles of an authored
   `landform.terrain`, replacing that terrain's base color but not its grade.
   It is a static earth material: changing rain does not simulate mud, sinking,
   puddles or footprints. The older flat earth workflow is unchanged.
3. Author a normal `paths` center line with `points` and `width`. Omit
   `paving` for dirt. Add `"worn": true` for a native dirt tread: the raised
   center and tapered shoulders share the terrain, with restrained local
   wear, not a solid color strip. It is optional; omit both for older dirt
   paths. Choose `worn` or `paving`, not both. Add a `paving` object to get physical clay units with
   staggered joints, bevels, dark mortar and sides that meet the soil. Example
   **inside a world**:

   ```json
   {
     "id": "halaman",
     "extent": 25,
     "earth_material": {"color": "#a58056", "contrast": 0.55, "damp": 0.21},
     "paths": [{
       "id": "jalur_bata", "points": [[0, 0], [0, 4], [0.7, 8]], "width": 1.55,
       "rise": 0.034,
       "paving": {
         "lay": "lengthwise", "brick": [0.24, 0.12], "joint": 0.011,
         "relief": 0.014, "color": "#ad785b", "seed": 21
       }
     }],
     "ground_cover": {
       "context": "home_yard", "density": 0.58, "patch_scale": 0.9, "seed": 17,
       "regions": [[[0.88,0], [3.4,0], [3.4,8], [0.88,8]]],
       "exclude": [[[2.3,5.5], [3.1,5.5], [3.1,7], [2.3,7]]],
       "grass": {"height": 0.15, "lean": 0.66, "color": "#596741"}
     }
   }
   ```

   The default bond alternates by half a tile. `lay` rotates the rectangular
   dimensions between lengthwise and crosswise. `brick` is the nominal
   [length, width] in metres; whole rows adapt modestly across the width.
   `joint` is the gap in metres and `relief` is the real recess below the
   brick top. Safe ranges are in the schema; omitted paving rise is 0.026 m.
   Explicit `rise` must be above the relief by at least 0.005 m and no more
   than 0.085 m. Bends use authored marks and miter joins; sharp hairpins,
   overlapping paving, water, paddy and overlapping step/porch/graded-yard
   footprints are rejected. Use a separate adjacent approach instead of
   layering an independent yard over the same path. There is no freehand
   tessellated courtyard outline or simulated loose brick. A worn dirt tread
   accepts 0.008–0.055 m rise (default 0.021 m); its side bands meet the grade.
   Near endpoints or existing structures, use an intentional change of material
   and inspect the seam. In the example the hill stays an unpaved worn walk.
   For a sidewalk, add `"kerb": {"side": "left", "width": 0.21,
   "unit_length": 0.79, "color": "#b2aaa0"}` inside `paving`.
   `left`/`right` follow the direction of the path marks; `both` also works.
   The kerb is a course of longer units with a face down to the road, flush
   on top with the pavement, not an invisible trip hazard. Author road and
   footway footprints separately. Mark a flat asphalt/concrete overlay
   `"sealed": true` in `worlds[].ground` so its convex outline is an automatic
   plant exclusion; it does not create a drivable-vehicle system.
4. Add `ground_cover` only where vegetation belongs. Reuse its `context`
   (home_yard, garden, cemetery, trail, street_verge), convex `regions`/`exclude`,
   `patch_scale`, `density` and `seed`. Optional `grass` enables native
   folded leaves with varied height and directions, plus feathered growth
   footprint; `height` is the typical height in metres (0.055–0.26), `lean`
   changes the shape and `color` is a subdued base color lit by the preset.
   It does not insert a layer of green on the entire ground. Hard exclusions
   protect the worn walk, the exact mitered paving footprint, known structures,
   paddy boundaries, bridge and wet banks. Add explicit exclusions for any
   authored bench/object/practical clearing not covered by a standard footprint.
   The seed is world-stable; if weather is present the leaf bends are rooted
   and share the existing wind. Omit `grass` to retain the original cover.
5. Use `"contact": "terrain"` on walking actors. Each support sample uses the
   existing shared road/terrain/step/bridge hierarchy. Paving support at a
   hairline joint uses the **brick top**, not the mortar recess, so a shoe
   does not snag in a 5–22 mm gap. It is a continuous acting support, not
   pressure, tile-by-tile fracture or rigid body simulation. Walk up and
   down a slope; check that planted feet follow the grade rather than the
   camera. Do not infer any surface from its name alone.

## Put near growth where the camera can see it

A patch far behind the walking line will not break up an empty foreground.
For a new village/home reveal, look through the wide and reverse cameras
before planting. Sketch the swept threshold, worn lane and wheel tracks as
bare first. Pick the less-travelled bank, fence foot, toe of the grade or
outside of the curve for growth. Keep some warm earth between uneven clumps
and vary radius and height, not placement on an evenly spaced grid. In a
swept yard, plaza, dry field or dramatic bare location, leave it bare; there
is no vegetation quota. Keep foliage natural to the place and time.

Use `ground_cover.grass.clumps` to aim that detail instead of retrying a
scatter seed. It accepts up to 24 patches. Place each in real world XZ
metres with `at`, `radius` (0.18–1.60 m) and optional `height` (0.055–0.26 m,
otherwise inherited from `grass.height` or context). Clumps can coexist with
`regions` (the old seeded fill), live beyond them, or be the only source of
growth. These are low irregular mats and short folded blades, not full grass
carpet. Never plant in a tread, hardscape, stair/porch, house footprint,
paddy, bridge or shoreline clearance. The whole authored patch must fit.
Use `exclude` to mark a cleared patch or floor/circulation for less obvious
structures or custom geometry; mark paved overlays `sealed`. Use
`grass.color` for a subdued scene-specific color; the normal renderer
still controls day/night. To keep the scene bare, omit `ground_cover`, or
set its regional `density: 0` and omit `clumps`. No grass is auto-added.

For example, **inside a world** whose edge `[-1.8, 2.7]` and shoulder
`[1.9, 5.3]` are both clear soil:

```json
"ground_cover": {
  "context": "home_yard",
  "seed": 19,
  "grass": {
    "height": 0.13,
    "color": "#778153",
    "clumps": [
      {"at": [-1.8, 2.7], "radius": 0.62, "height": 0.17},
      {"at": [1.9, 5.3], "radius": 0.33}
    ]
  }
}
```

Generate `contact-sheet --proof` and inspect the whole portrait frame plus
ground detail. Follow a bare track across the wide and reverse; look for
broken blocks, grass under shoes or terraces, overly tall leaves against
legs, or grass that is only a distant fleck. The optional
`GROUND_COVER_DISTANT` advisory in managed Hybrid reveals samples a phone
sized projection when you already authored native grass with a relevant
setting. It is not a gate and does not recognize vegetation hidden by an
object, lighting, unusual framing or intentional bare soil. The image is
still the authority. The clinic in `examples.three_production_places` is
a placement example; `--p18-ground` keeps the earlier treatment for
same-camera comparison, not a recommended preset.

## Verify, then judge at phone size

```sh
python main.py init --episode tanah_three
python -m examples.three_ground_story --episode tanah_three
python main.py plan --episode tanah_three
python main.py review --episode tanah_three
python main.py render --episode tanah_three --proxy
```

Use a separate episode and add `--bare` to the example command for the same
camera, landmarks, actors and clock without the new ground choices. Observe the
lane in both shots, the joints at shallow and high angles, bare wheel/foot
routes, rooted plants and the different height on the unpaved slope. The city
shot is a modular ground cross-section, not a built-in city generator. Pay
attention to readable areas of soil, not grass quantity. End on readable dry
land, not a hard-edged colored plate. Then use the ordinary reviewed native
`approve → render → validate --decode` flow. No live service or synthesized
speech is used. This still depends on supported Three.js/WebGL2 scene features.
