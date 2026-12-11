# Color by material for authored objects

Choose what an object is made of before choosing a hue. On a warm dirt set, a painted panel, charcoal tire and dull steel frame read as separate things; changing every part to another shade of brown does not. Do not recolor the whole set or adopt teal as a new universal look. A dark wood bench, unpainted bamboo fence, faded ceramic jug or dusty vehicle can be exactly right for its location, era and story.

## On every newly authored element, pick its physical roles first

1. Determine which parts carry the silhouette and which tell the audience how the object is used. Add different **values** and temperature where they help separate the silhouette or contact point from the background. In daylight, test the outline in grayscale as well as color. For night, inspect the actual lamp-side values; do not compensate for weak exposure by boosting every surface or adding emissive paint.
2. For a local object defined in `components.json`, use meaningful named roles and a swatch from `configs/object-materials.json` or the shared `configs/environment-materials.json`:
   ```json
   "materials": {
     "housing": {"swatch": "lagoon_enamel"},
     "grip": {"swatch": "graphite_rubber"},
     "fitting": {"swatch": "dull_steel"},
     "lens": {"swatch": "ice_glass"},
     "handle": {"swatch": "indigo_canvas", "color": "#747981", "strength": 0.38}
   }
   ```
   Each participating part keeps its usual `"material": "housing"` or other role. Only list roles used on a real part. Coverage, sockets, scale and geometry are not chosen by material. There is no palette selection by object name.
3. Adjust paint for age/region/designed identity through the role's optional `color`, or the existing placed instance's `materials: {"housing":"#627957"}`. Both preserve the material family. Objects may also use intentionally vivid paint such as `#FF2449` for a clearly painted element, toy, tool grip or local sign. There is no saturation clamp. Choose where the bright color belongs; do not recolor the whole scene to make it pop. Existing hex-only roles stay valid and pixel-stable unless explicitly edited. For a one-off authored world object, keep its normal `color` and add an optional part field, e.g. `"finish":{"swatch":"blue_steel","strength":0.35}`. Here the authored `color` is still the base paint; the finish changes the surface response only.
4. `strength` is optional, bounded 0–1; zero keeps paint but removes the extra finish. Additional Hybrid native finish is off at night by default, or set `night_finish: true` deliberately and review both shots. The selected base paint remains the object's identity in either lighting. Legacy rendering uses the authored paint without the new surface finish. Existing world-level `environment.material_design` keeps precedence for an explicitly bound part (its order/behavior does not change). For building walls, roof, soil and planting use [environment material direction](environment-materials.md) rather than adding a part to an entire set.
5. Run `python main.py components --episode EPISODE` to list actual swatch/family/resolved paint and metric sockets. `material_review` may note a similar color/value to the named soil; it does not reject browns or certify lighting. Inspect `plan`, actual `contact-sheet --verify`, and the final visual framing before approval. Look for clean shape separation from the object’s actual backdrop; water, foliage, plaster and sky are not evaluated by the soil hint.

| Subject | Useful separation, not a required recipe |
|---|---|
| Scooter, bike or toolbox | Choose paint for the housing, keep rubber low-value, use dull steel for fittings and a light tinted surface for the once-visible lamp or cover. Change paint for place or age without making every part painted. |
| Utility vessel or food stall | Cool metal, blue-green plastic or muted ivory enamel can sit beside medium-aged timber or creams. Keep used edges, signage and actual human interaction readable. |
| Soft item or furnishing | Indigo, muted rose or moss canvas give region-appropriate variety; derive the accent from use. Keep broad folds/model silhouette, not fine texture noise. |
| Bare timber or clay foreground | Differentiate worn top, shadow, and construction where it helps. A genuinely wood-only object is valid, especially if placement, lighting, and outline already separate it from earth. |

The new finish is a restrained orientation-based value response on actual native solid surfaces. It is not photoreal PBR, true glass refraction/transparency, textile simulation, directional brushed-metal scratches, or an automatic color grader. Line parts take the resolved base paint only. No animated grain or screen-space texture is added; the existing geometry and object animation still control all projections, occlusion and lighting.

## Try a reproducible comparison

```sh
python main.py init --episode materials_lamp --renderer threejs
python -m examples.three_open_interactions --episode materials_lamp --variant carry
python main.py components --episode materials_lamp
python main.py plan --episode materials_lamp
python main.py contact-sheet --episode materials_lamp
python main.py contact-sheet --episode materials_lamp --verify
```

The same setup supports `--variant motor` and `--variant scooter`. For a matched comparison only, use a separate fresh episode and pass `--previous-paint`; casting, geometry, timings, route, light and camera stay the same. Examples are proof of the kit, not default paint for all productions.
