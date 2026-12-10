# Build a river, lake, or mountain for your story

These are **ingredients, not finished backgrounds**. The same kit can make a short muddy reach, a calm mountain lake, or a winding ridge trail. Nothing automatically places a bridge, repeats an example landscape, or changes older projects. Start with the action and the geography it demands. Are they crossing, skirting a bank, climbing, or listening on a shore? Put the nearest obstacle, a landmark and the real entrance/exit on a metre-based sketch before choosing the lens.

## A river with two banks

Use one `landform.water` per world:

```json
{
  "id": "aliran",
  "mode": "river",
  "origin": [0, 0],
  "heading": 0,
  "sections": [
    {"along": -5, "center": -0.3, "width": 4.2},
    {"along": 6, "center": 0.1, "width": 4.5},
    {"along": 17, "center": 2.1, "width": 3.8},
    {"along": 28, "center": 3.3, "width": 4.7}
  ],
  "flow": 0.8,
  "ripple": 0.46,
  "reflection": 0.19
}
```

Sections are cross-channel marks: `along` climbs in local metres heading downstream (+Z at zero degrees); `center` bends sideways and `width` changes bank separation. Rotate/move the reach with `heading`/`origin`. Signed `flow` changes velocity/direction of the visible world-space marks; it does not animate a ferry or change water level. `ripple`, `reflection`, optional `color`, `level` and `seed` change appearance without moving the banks. Marks sample the shared edit clock and stay consistent through cuts. Extend the ends past the lens or motivate where the channel stops. Use the existing `ground_cover` for a few dry verges; the painted grass and blades stay back from the real water margin and deck.

For a crossing, put `bridge` beside `water` inside `landform`. Example with the water above:
```json
{
  "id": "titian",
  "ends": [[-4.6, 6], [4.8, 6]],
  "width": 1.42,
  "rise": 0.77,
  "rails": true,
  "posts": true
}
```

Both full-width ends must meet dry ground and the board has clearance over the entire wet span. Set the approach paths **to** the landings, not **through** the river; the bridge is the support surface. On the actor, use `contact: "terrain"` and a continuous walking path centered across the deck. Distance and rise are authored; the planks, banks, and feet agree from both sides. Watch crossing orientation and actor position at the cut. An unbridged crossing or body walking beyond the planks is not a way to stage swimming; use dry banks with this kit.

## A quiet lake, including in the mountains

Use `water.mode: "lake"` with an `outline` of 4–28 simple convex x/z points, not river sections or flow. An irregular closed perimeter reads differently from a channel. A dark far bank with two or three distinct groups of plants, a small near-bank rock or reeds, and a bit of open water give the reveal somewhere to look. Don't overdraw an even ring of rocks. Low ripple and slightly stronger reflection make the water distinct without inventing a second horizon. The mirrored camera uses the same authored plants and ridge profiles, but composites them only inside the projected water boundary. It does not render a full reflected duplicate of actors, houses, and every prop. The decor on the dry land remains unchanged.

Mix cleanly with hills: put distant `setting.ridges` at separated world depths, then optionally use `landform.terrain` to lift the arriving trail above the shore. That terrain must actually contain the basin and stay below the single authored water surface there; do not put another land plane over the water. The alternate demonstration uses both. A night palette and one existing practical shine work without needing to redraw the shore.

## A mountain that the characters can climb

Use `landform.terrain` to author a small elevation grid with `x`, `z`, and rows of `heights` in metres. Each row is for one z station, with one value per increasing x coordinate. The triangles you see are the same triangles used for foot support. `max_grade` is rise/run; a .5 grade rises half a metre per horizontal metre. Increase horizontal distance or use a turning path before raising the configured limit. Paths automatically follow this surface; with terrain contact, the named rise of a path is only a small offset above it, not a new flat platform.

- Set three depth bands from story geography: one readable near edge, the walkable path/landmark in middle distance, one farther ridge or saddle. Keep the camera able to show the rise and the next turn. Connect a real descending or ascending route; don't add taller shapes behind a flat walk cycle to imply a climb.
- Keep vegetation appropriate to the stage. Use fewer low crowns nearer an exposed crest, distinct closer branches on a sheltered slope, and avoid placing upright timber props across abrupt height changes. Near a body, put an outcrop on even ground with clear approach space. Use modest `ground_cover` outside the path.
- Use the existing ridge authoring for distance. Existing palette haze softens far faces instead of adding texture noise. Avoid forcing every mountain into generic peaks, clouds or forest. Check front, downstream/upstream or wider alternate framing against the same positions, and keep faces, feet, banks and the current visible when they carry the beat.

## Try it, then make your own composition

```sh
python main.py init --episode bentang_baru
python -m examples.bentang_alam --episode bentang_baru
python main.py plan --episode bentang_baru
python main.py review --episode bentang_baru
python main.py stills --episode bentang_baru
```

Use `--variation` in a different empty episode for reverse river flow and an unrailed crossing, a shifted lake with a new graded shoreline and angle, and a shallower mountain route. For a short story, create your own episode-local `worlds.json`. Name a real landmark, paths and 0–3 useful cues in `setting` (river, lake, mountain or custom). Link your scene evidence to the actual world/actor; do not make the decorative shoreline a dialogue action just to trigger it. Use the normal local [review and rendering flow](review.md) and [story workflow](cinematic-narrative-gate.md). This example is a silent landscape study, not a required story, final blocking recipe or soundtrack.

## Honest boundaries

This is projected geometry and painter-based occlusion, not a terrain/flow simulator. There is one water surface per location, no floating craft, fluid collision, underwater view, arbitrary water elevation, branching channel, terrain erosion, or physically traced mirror. Hills and rail visibility still need a two-angle review, particularly with extreme cameras and terrain hiding people in the distance. Place angled ramps, grade and steep cliffs deliberately. Side rails do not let actors walk off a deck. Complex slopes do not support houses or the legacy flat yard/shelf/paddy overlays; use separate worlds or a flat dry house location. Current weather still uses the existing shared clock/cloud/rain/wind controls; it does not automatically flood the landscape or modify the flow. Do not force a phase of water movement, horizon height, or camera move into every scene.
