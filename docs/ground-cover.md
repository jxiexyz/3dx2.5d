# Ground cover: grassy verges and worn dirt

An optional world feature for illustrated ground. The base soil remains exposed on the walkable route; small irregular grass patches occupy authored, less-trodden areas. This is not a new palette or a full-screen texture. A world without `ground_cover` looks exactly as before.

## Author an inhabited place first

1. Lay out the actual walk from entrance toward the objective using the `yard` tread or `paths`, then place decks, stairs, furniture, crops, and place landmarks.
2. Choose `home_yard` for worn packed earth between a house and its gate; `garden` for denser growth along unworked edges; `trail` for sparse track verges; `cemetery` for lower, subdued regrowth away from paths and designated grave or maintenance areas. Context does not guess whether a cemetery is maintained. Keep the amount appropriate to the story.
3. Set one or more convex `regions` in world x/z metres. List protected convex `exclude` polygons for grave plots, fresh earth, water, courtyards or arbitrary authored prop footprints. Existing paths, the threaded center strip of graded yards, stairs/decks, fields, stock furniture and houses are already protected; arbitrary OBJ-like authored prop footprints, water painted as a ground polygon, and ritual/maintenance areas are **not** inferred.
4. Match the same world ID across cuts; validate a wide view and a distinct angle. Don't place grass separately for each cut. A tiny rush tuft is not a dirt trail. Lower density or break up a region if greenery obscures shape.

```json
{
  "ground_cover": {
    "context": "cemetery",
    "regions": [[[-6, 5], [6, 5], [6, 18], [-6, 18]]],
    "exclude": [[[-4.2, 12], [-2, 12], [-2, 14.2], [-4.2, 14.2]]],
    "density": 0.56,
    "patch_scale": 1.05,
    "seed": 803
  }
}
```

`density` from 0 (no new growth, no pixel change) to 1 controls the target patch count, not an exact green-area percentage. Context supplies the default. `patch_scale` from .65 to 1.6 changes the physical extent of clumps, not camera scale. Seed fixes dispersal across cameras. Regions are capped at six, each takes 3–10 vertices in perimeter order; overlaps do not make a second layer of grass. Limit coverage to the playable hundred metres around the shot, not the horizon. Distinct convex exclusions can protect irregular plot layouts; all growth patches are conservatively set back.

Grass sits on the same graded-yard elevations as actual foot support. The paint pass doesn't alter collision/heights. Patch color mixes with the underlying world material; sparse short blades have world positions and recede with distance. There is no pixel noise or changing patch pattern from frame to frame. This is not simulated ecology, terrain sculpting, or an excuse to skip readable geography. For real topography outside the graded yard, use the existing landscape tools.

## Reproduce with the CLI

```sh
python main.py init --episode uji_tanah
python -m examples.ground_cover_story --episode uji_tanah --context cemetery
python main.py plan --episode uji_tanah
python main.py render --episode uji_tanah --proxy
```

Try `home_yard` or `garden`. Use `--bare` with a **separate empty episode** for a matched comparison. These are reusable illustrations, not required story layouts.
