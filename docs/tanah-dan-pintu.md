# Packed earth, hinged doors, and handle contact

These are opt-in features for physical footing, an entrance or a door state that matters. Older episodes retain their original soil and doors.

## Warm earth without screen grain

Add to the world in `worlds.json`:

```json
"earth_material": {
  "color": "#9d754f", "damp": 0.16, "contrast": 0.68, "scale": 1.10, "seed": 226
}
```

- `color` is soil material, not a camera grade; the default is warm brown. It affects existing ground and `yard`, not sky, interiors, rice/water, plants or custom scenery cards. Use `yard` for contoured footing.
- `damp:0–1` gives illustrative darker damp soil, not reflections, rain or particle effects. Dusk/night palettes still apply.
- `scale:.65–2.5` sets variation in meters; wider patterns use larger values. `contrast:0–.85` sets pattern strength; zero retains material color without variation. Keep `seed` stable across cuts. Start with shape; do not use contrast or tiny detail as filler.
- The pattern follows world X/Z and yard triangles, not an image overlay. Reduce detail at distance.

## Door geometry and initial state

Within `timber` on a `timber_house`:

```json
"door": "open",
"door_width": 1.20,
"door_height": 2.12,
"hinge": {
  "side": "left", "swing": "inward", "initial": 0,
  "handle_height": 1.087, "color": "#936944"
}
```

`door:"open"` describes the architectural opening, not hinge angle. Omit it or leave it open with `hinge`; `hinge.initial:0` starts with a closed leaf. `side` is left/right viewed from outside, `swing` inward/outward, and angles span 0–98°. Handle height is measured above the same floor. The old closed shutter remains available without hinges and does not move.

Keep the handle clear of posts and set edges. From outside the closed leaf fills the opening; from inside the opened leaf stays open across a cut. It is a volume, not a sliding overlay. Closing reduces the doorway's light without extinguishing other windows.

## A real hand operates the handle

Use illustrated rig, `contact:"terrain"` and world `heading`. Block approach, stop on the handle side, reach, follow the push/pull arc, release, then pass when the route clears. Do not flip a head or rotate an actor just to follow a camera label.

In `treatment.json`:

```json
"doors": [{
  "world": "beranda_ulin", "building": "rumah_ulin",
  "actions": [{
    "start": {"shot":"buka","t":0.7},
    "end": {"shot":"buka","t":2.8666666666666667},
    "angle": 78,
    "by": {"actor":"danu", "hand":"left", "face":"outside"}
  }]
}]
```

- Use rendered local frame times such as 21/30 and 86/30, not the previous shot's end. A swing may cross cuts within a world; keep the operator present while holding it.
- `by.face` is the physical handle side when closed; `by.hand` is the anatomical hand. The rig reaches, depresses, follows and releases the lever. Keep the body's path and foot placement authored.
- Close with a following action at `angle:0` and a reachable pose from the correct side. An intentionally nonhuman or offscreen operation may omit `by`; still author timing, direction and reason. Do not omit it when visible contact matters.
- `plan` blocks leaf crossings, camera intersections, absent operators, a hand assigned another prop, unreachable handles, an arm through the leaf and invalid timing. Watch grip readability, accidental body occlusion and whether the action reads without text.

```sh
python main.py init --episode beranda_pintu
python -m examples.door_story --episode beranda_pintu
python main.py plan --episode beranda_pintu
python main.py review --episode beranda_pintu
python main.py storyboard --episode beranda_pintu
python main.py render --episode beranda_pintu --proxy
# Review the 9:16 proxy before signing off on that same plan.
python main.py approve --episode beranda_pintu --by "Nama peninjau aktual" --note "Pegangan, daun, pijakan, dan sudut kamera sudah dilihat."
python main.py render --episode beranda_pintu
python main.py validate --episode beranda_pintu --decode
```

Use a new episode with `--day` for a right-hand outward hinge that closes and damper ground. The one-shot daylight proof uses `stills` rather than storyboard because it has no editorial brief. Neither example uses VO/TTS or a default title.

The current support is one front leaf per timber house, not sliding/double leaves, automatic windows or a custom bilik door. Wrist IK and conservative collisions are not rigid-body physics, finger grip, full skeletal collisions, locking, full optical shadows or a universal Z-buffer. Doors do not move cast automatically. Inspect extreme angles and keep the camera clear of the moving leaf.
