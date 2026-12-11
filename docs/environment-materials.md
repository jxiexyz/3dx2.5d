# Material direction in Hybrid worlds

A lived-in location should remain readable when desaturated. Pick the
working surface, lane, and shade structure before choosing colors. A
dusun recipe might have a dusty warm tread, cooler pale plaster, dark
structural posts, a medium wooden counter, and blue refill vessels;
that selection is not a palette for every Indonesian village or film.

**`worlds[].environment.material_design`** is an opt-in Three.js surface
layer, and requires the normal `environment.look`. It does not change shot
lights, actor art, world geometry, staging, the production palette, or
unbound scenery. It uses existing authored surfaces and measured placement.

1. Bind the terrain earth and worn routes. Use warm dusty loam with broad
   scale variation, not brighter saturation or randomly colored triangles.
   `earth` requires the regular `earth_material`; `cover` requires native
   `ground_cover.grass`. These swatches do not move a path or a plant.
2. Pick the façade before the roof, then pick a distinctly darker beam.
   Assign different plaster/roof variants to different nearby buildings.
   Mix weathered material only where context supports it. On an authored
   canopy, choose a separate fascia, roof, walls, concrete pad, and
   supporting timber.
3. Name a prop material by actual use. Give the table visual separation
   from the floor; use muted cool facets for plastic rather than forcing
   every wooden and nonwooden prop into the same hue. An attached or
   moving authored part keeps its explicit material assignment through
   both world-clock and camera changes.
4. Choose foliage by actual plant place/species (a dusky bamboo, a warmer
   banana, a distant softer green). Optional `air` makes environment fog
   and the fallback hills cooler at depth. It is not a fullscreen grade,
   and it does not recolor illustrated characters or the sky directly.
5. Inspect same-camera grayscale and color, then the actual whole view:
   wall/soil, post/wall, table/floor, roof/wall, gallon/wood contrast. Be
   selective with bright values, and make the eye find the work station.
   Single-object shots or isolated places do not need all material roles.

```json
{
  "earth": "dusty_tan",
  "cover": "yard_grass",
  "cool_shadows": 0.65,
  "air": "#9caaad",
  "swatches": {
    "washed_plaster": {"family":"plaster","color":"#d6d5c4","strength":0.27}
  },
  "bindings": [
    {"target":"rumah_ujung","slots":{"wall":"washed_plaster","roof":"terracotta"}},
    {"target":"jalan_kecil","slots":{"color":"ochre_tread"}},
    {"target":"meja","roles":{"top":"counter_wood","base":"cool_legs"}},
    {"target":"front_bamboo","slots":{"leaf":"bamboo_leaf"}},
    {"target":"kiosk_fence","parts":{"rail_a":"bamboo_fence"}}
  ]
}
```

Select one of `slots` (existing builder surfaces), `roles` (original named
component materials), or explicit solid `parts` per target. Set the exact
IDs used in your world; the example above is a shape, not automatically
created assets. The engine rejects invalid targets, impossible material
families for typed slots, duplicate rows, and renamed/nonexistent parts.
For native built-ins the available slots are `wall`/`roof` on stock,
neighbor, timber and bilik houses, `leaf_color`/`stem_color` on ordinary
trees and bamboo, `leaf`/`stem` on grove groups, and `color` on paths.
Old-growth tree components retain their dedicated bark/crown builder.

The built-in swatch source is `configs/environment-materials.json`;
explicit episode-local swatches can extend it and can set the procedural
amplitude `strength` to zero. Earth/worn routes and bound authored mesh
faces receive subtle material-specific shading: broader soil/plaster,
anisotropic timber/clay/metal marks, or an opaque plastic highlight.
Short detail fades with the projected footprint. Color-only builder
bindings retain the stock mesh shaders. The shadow control biases **indirect**
light on bound faces, leaving sun direction and intensity intact; this is
not a relight, photorealistic roughness, transparency, refraction, or
independent AM/PM tint. On lower light, the entire new layer opts out when
the selected palette marks `night`, unless `apply_at_night: true` is explicit.
Avoid assuming a daytime material chosen for a portrait still works throughout
a sequence.

## Verified still workflow

Create two fresh Hybrid episodes. Use the same camera and set definition in
both; the optional `--control` only omits the material layer.

```sh
python main.py init --episode depot_finish --renderer threejs
python -m examples.three_depot_materials --episode depot_finish
python main.py plan --episode depot_finish
python main.py review --episode depot_finish
python main.py contact-sheet --episode depot_finish --proof
python main.py contact-sheet --episode depot_finish --proof --verify
```

The example is one composed depot study, not an auto-generated village.
Grayscale and per-property evidence are visual QA, not an automated quality
score. Matching color design and grayscale shots says nothing about motion
playback, exact hand animation, or sound.
