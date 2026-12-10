# A smooth optical zoom from wide to close

For an opt-in take with several stages, a physical pull-back or a same-eye POV redirect, use the separate [continuous take recipe](continuous_take.md); do not combine it with the single locked zoom.

Use one when moving attention **within a shot** helps the audience understand the yard first, then read a face or object. The sample holds about 1.3s, changes the lens for 5.8s and holds close for about 1.8s. No hidden cut, bitmap crop, upscale, or shake.

Add this fragment to a normal shot in `treatment.json`:

```json
{
  "camera": [{
    "t": 0,
    "eye": [0.16, 1.62, 3.57],
    "look": [-0.53, 1.55, 8.01],
    "lens": 0.385,
    "anchor": 0.42
  }],
  "zoom": {
    "start": 1.28,
    "end": 7.08,
    "to_lens": 2.98,
    "screen": [0.50, 0.38],
    "target": {"kind": "actor", "id": "raka", "anchor": "head"}
  }
}
```

- `camera` has one locked tripod key; `eye` stays fixed and `look` sets the initial direction. Starting lens is `camera[0].lens`; `zoom.to_lens` is the actual end lens, not focal millimeters or editor crop percentage.
- `start/end` are shot seconds. The lens holds outside the interval and uses quintic easing on log lens during it. Allowed ratio 1.10×–8×, minimum .40s. Give a quiet long move several seconds and holds.
- `screen:[x,y]` is normalized 0–1; `[.50,.38]` favors upper center. Default `[.50,camera[0].anchor]`. This sets a target point, **not** a guarantee the whole actor or prop fits.
- Target an illustrated actor in the same shot and `anchor:"head"` (default) or `"chest"`; aim follows the actual joint with light damping, not a change to pose, gaze or foot contact.
- Target a prop with `{"kind":"prop","id":"peti","part":"kunci"}` when the authored object has that part. Omit `part` for the object anchor. Lantern and bell follow their actual centers; do not generate separate view props.
- Zoom is not a dolly: it changes field of view without translational parallax. For physical travel around a foreground obstruction, use normal eye/look/lens keys and no `zoom`. Both use the real projection, not image resizing.

`plan` rejects missing IDs/parts, extreme distances, out-of-shot timing and more than one tripod key. `review` reports ratio, projected position and size and times under `build/review.json → zooms`. It flags small final targets, safe-frame violations, caption conflict, abrupt aiming and target paths through a closed stilt/bilik wall. That is a geometric test; inspect other occluders, light, gaze and composition in playback. If too tight, reduce the final lens or target a smaller part, not move the actor to hide it.

```sh
python main.py init --episode zoom_raka
python -m examples.zoom_story --episode zoom_raka
python main.py plan --episode zoom_raka
python main.py review --episode zoom_raka
python main.py stills --episode zoom_raka
python main.py render --episode zoom_raka --proxy
python main.py approve --episode zoom_raka --by "Actual reviewer" --note "Checked starting/ending holds, eyeline, and framing."
python main.py render --episode zoom_raka
python main.py validate --episode zoom_raka --decode
```
