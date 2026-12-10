# Bilik houses you can stage inside and outside

Use **`kind:"bilik_house"`** for a raised house with opaque woven-bamboo walls, wood frame, undercroft, floor, porch, stair support and a real threshold. Rendered geometry and foot support share metric dimensions. Existing `stilt_house` is unchanged. This depiction is not a reconstruction of a specific regional weaving method.

Add the object to `worlds.json → objects` in one world used by both outside and inside shots:

```json
{
  "id": "rumah_bilik",
  "kind": "bilik_house",
  "at": [0, 13],
  "dimensions": [4.8, 4.18, 2.4],
  "elevation": 0.72,
  "porch": 1.12,
  "yaw": 0,
  "stairs": {"width": 1.25, "run": 1.46, "steps": 4},
  "wall": "#af986b",
  "roof": "#625046",
  "bilik": {
    "pitch": 0.077,
    "door": "open",
    "windows": [
      {"side": "right", "center": 0.28, "width": 0.86, "height": 0.79, "sill": 0.93},
      {"side": "back", "center": -1.19, "width": 0.82, "height": 0.68, "sill": 1.01, "state": "shuttered"}
    ],
    "light_seep": 0.34
  }
}
```

- Dimensions are width, depth and wall height in meters. The door is centered on the front, the stair/porch side. `yaw` rotates the whole set, including supports and openings.
- `pitch` is one weave cell, .035–.12 m (default .066), anchored to the wall. At distance or grazing angles cells resolve into material color. Do not overscale the pattern for a wide; use a motivated closer view if the weave matters.
- The door is `open` or `closed` (default open). Optional windows face `front/right/back/left` and are `open` or `shuttered` (default open). `center` is a local offset from wall center (x for front/back, z for sides); `sill` is height above the floor. Apertures must not overlap or hit corner posts or the upper beam. A window is not an actor route.
- Lamp height is measured above its support. In `rimba_night`, place a true inside `practical` near a wall and optionally increase `light_seep` from zero for a subdued warm tint near its source. It is not alpha transparency, holes, outdoor silhouettes, or a whole-wall glow. A distant or unlit lamp has no effect. This is local illustration, not optical fabric simulation.
- Place sparse function-specific items. `dressing` can add a mat, cloth hanger, woven tray or jar away from travel. A seat, bed or handled object stays an `objects` entry with real position and ID. Move anything blocking a silhouette or route.
- Base bilik openings hold state; the shell alone does not generate open/close motion. Use an authored continuity cut or supported separate door mechanism rather than claiming an angle opened the door. Layered 2.5D is not ray tracing; watch overlaps.

Use `contact:"terrain"`. Set marks near the real stair/door centerline, slow down for footing, and preserve the same world position in the room reverse. Do not shift cast just to fit an initial face hint. `plan` checks scale, door corridor, headroom, wall-crossing paths and cameras. Move through a real clear opening or cut; check stair contact, window scale, quiet weave, opaque walls across angles, and restrained light in playback.

```sh
python main.py init --episode bilik
python -m examples.bilik_story --episode bilik
python main.py plan --episode bilik
python main.py review --episode bilik
python main.py stills --episode bilik
python main.py render --episode bilik --proxy
python main.py approve --episode bilik --by "Actual reviewer" --note "Checked foot contact, openings and walls from both sides."
python main.py render --episode bilik
python main.py validate --episode bilik --decode
```

*Pelita di Dinding Bilik* shows exterior dusk and night, steps and entrance, an interior night reverse, and a morning interior. Keep the same world; the cast and plot are examples, not requirements.
