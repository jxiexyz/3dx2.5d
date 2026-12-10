# Episode-time weather

Weather is **opt-in per world**, not per screen or at random. A world without a `weather` section retains its palette, existing optional `wind`, and original pixels. The ground cover kit is independent; weather can bend its short blades if present. Cameras stay as authored. Do not use camera shake to sell wind.

## Pick the cue the scene needs

| Profile | Rendered behavior |
|---|---|
| `overcast` | Soft gray cloud structure and reduced diffuse outdoor light; dry and calm. |
| `rain` | Cooler diffuse light, slanted projected drops, additional darkening of configured packed earth, modest wind movement. |
| `wind` | Dry gusts: fixed tree roots, directionally bending trunks, upper branches/foliage and covered ground blades. |
| `lightning` | A timed diffuse pulse without requiring rain; an optional distant bolt. |
| `storm` | Rain, hard wind, darker sky and separately scheduled lightning. |

Use one subdued main effect when a scene needs it: e.g. ordinary rain outside the house, a gust at a market before the storm, or one thunder cue in a long silence. An exposed place should not look like the near side of a wet camera lens.

## worlds.json

```json
{
  "weather": {
    "profile": "storm",
    "strength": 0.85,
    "direction": -35,
    "seed": 3491,
    "bounds": [[-12, 1], [12, 29]],
    "lightning": [{"t": 12.5, "at": [-0.85, 34], "height": 19, "energy": 0.8, "bolt": true}]
  }
}
```

- **`strength`:** 0 to 1. Optional `keys` with `t`, `strength`, and optional `ease` (`linear`, `smooth`, `hold`) replace the fixed value; first key is 0. These are **episode seconds**, not local shot seconds. Reuse the same world across a reverse angle to preserve wind phase, rain and lightning timing. Don't re-seed each shot.
- **`direction`:** a world bearing in degrees, 0 toward +z, 90 toward +x; an indication of where the air is going. Gusts vary smoothly in space and time. A stronger upper bend and light branch motion sit above stationary trunks.
- **`bounds`:** required for rain and storm. Opposite corners for the rain volume in x/z metres, each side 2–72 m. Plan for the actually filmed area including the space in front of the lens; leave a margin. Don't fill the horizon and don't place weather inside a room.
- **`lightning`:** required for `lightning` and `storm`, and omitted in the other profiles. Every strike must occur in a visible shot of that world. At least 4 s between strikes; pulse rises once and decays within 0.62 s. `at` and optional height place the optional drawn bolt in metric space behind foreground silhouettes. Offscreen diffuse light also works. Never make the entire screen white or flash repeatedly to announce tension.
- **`seed`:** reuses the same regional drop trajectories, gust and atmospheric structure across time and lenses. All new weather is deterministic for the same authored time.

The emitter rejects droplets physically inside modeled shelters and beneath the eaves. In an enclosed timber/bilik interior, rain is drawn only through the true open door/window projection; the visible leaf still occludes it. Exterior depth bands let closer rain pass in front of objects and distant rain stay behind them. This is illustrative 2.5D—not a fluid, volumetric cloud, splash or collision simulator for arbitrary props. Other authored awnings aren't inferred. Dampening of configured earth follows current rain strength, without accumulation physics.

## Reproduce and mix

```sh
python main.py init --episode uji_cuaca
python -m examples.weather_story --episode uji_cuaca
python main.py plan --episode uji_cuaca
python main.py review --episode uji_cuaca
python main.py render --episode uji_cuaca --proxy
```

The study contains dry weather, a calm overcast shot, rain, dry gusts, one storm strike, and a cut to shelter within the same storm. It writes original local nonvoice rain/wind/thunder WAVs as reusable example Foley, not automatic per-world audio. In a production set cues in the existing treatment audio tracks: e.g. start distant thunder 0.64 s after a strike, allow the roll to bridge the cut if appropriate, and don't bury dialogue or reaction. External voice recording remains separate; there is no TTS.

Before approval inspect the decoded storm just before/during/after its peak and two views of the physical shelter. Check that the camera isn't shaking, the same lamp keeps its position and warmth, the graded route remains bare enough to walk, and rain is not visible over walls/dry foreground. Keep scenes without weather unchanged.
