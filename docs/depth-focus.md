# Lens focus and cinematic depth of field

Use focus to clarify a story beat, not to give every shot a blur filter. A wide view can stay
deep while location and exits matter. Try separation for a face, hand, or clue only when competing
masses take attention away. For an exchange, choose whom the **picture** should follow; that
need not be the voice heard. In an ordinary two-shot, leaving both people readable may be better.

## Author a shot

Set `focus_depth` only on selected shots in an episode with `project.renderer: threejs`.
Without it, the original picture path is unchanged; `intensity: 0` is also a true bypass.
The field does not turn the camera, change its optical zoom, scale an actor, create motion, or
alter the cast/ghost timing. It works with normal camera keys, director, zoom, take and POV.

```json
{
  "profile": "close",
  "target": {"kind": "actor", "id": "rana", "anchor": "head"},
  "aperture": 2.8,
  "range_m": 0.55,
  "intensity": 0.78,
  "max_radius_px": 18,
  "bokeh": 0.12,
  "quality": "final",
  "racks": [
    {
      "cue": {"kind": "line", "id": "lihat_tanda", "offset": 0.12},
      "duration": 0.68,
      "ease": "smooth",
      "target": {"kind": "prop", "id": "trail_marker", "part": "sign"}
    }
  ]
}
```

This is the value for one shot's `focus_depth`; all IDs must exist in that shot. A marker is an
authored point, not a new object. Available targets:

- `actor` / `id`: articulated head by default, or `anchor: "chest"`; a POV observer is not rendered
  as a subject in their own shot. A human is tracked from their real pose and path.
- `prop` / `id`: current world position, with optional named authored `part`. An attached/moving
  authored prop uses the current frame's continuity state. Prefer an exact named part or a
  marker for a small important clue on a large object.
- `marker` / `point: [x,y,z]`: metric world point. `distance` / `metres`: fixed view-axis
  working distance. `look` (the default) uses the physical aim point, not a screen crop.
- `auto: "story"`: reuse the actual `coverage.watch`, shot `focus`, or direction target (in that
  order), otherwise a single readable staged human. Useful for a moving person or a deliberate
  on-camera listening reaction. If the story calls for a specific emotion, frame the character
  showing it and name that reaction in coverage or author a timed rack. The kit does **not**
  infer the strength or meaning of an expression.
- `auto: "dialogue"`: look at a clearly staged speaker with a sustained checked screenplay cue
  or locally authored dialogue row; no inference from the waveform/words. Present but
  offscreen cue roles, short overlaps, and ties cannot trigger new targets. A pause keeps the
  last readable choice. Use story/coverage for a reaction rather than following each voice.
- `auto: "gaze"`: a human POV observer, or explicit `observer`, with a staged `look` event
  naming its real target. An ambiguous/absent/blocked cue keeps the fallback target. This
  reads authored gaze intent and sampled framing; check actor's actual eyeline in a preview.

Choose either automatic cues or explicit racks, not both. A rack is a focus-only transition
within one existing shot. Supply exactly one `at` (shot-local seconds) or `cue` to begin a rack.
Cues reuse the existing take timing: a bound line with offset, a beat time, a staged gaze, or
an explicitly timed caption word (never an estimated karaoke word). `duration` is at least .16 s
and four output frames, and the entire transition fits within the shot including prior racks.
Quintic `smooth` (default) and `ease_in_out` settle smoothly; `linear` is deliberately mechanical.
Focus transitions interpolate reciprocal distance. They do not pan or zoom the lens.

## Choose a starting profile

| Profile | Starting aperture | Total sharp band | Typical intent |
| --- | ---: | ---: | --- |
| `establishing` | 8 | 6 m | Place, route, and geography stay legible |
| `wide` | 5.6 | 2.2 m | Quiet distance separation |
| `medium` | 3.5 | .95 m | Acting and gesture, without losing place |
| `dialogue` | 3.5 | .85 m | Speaker or listener is clear; protect timing |
| `close` | 2.8 | .55 m | Face or real prop, behind the nearest plane |
| `extreme_close` | 2.2 | .27 m | A small precise detail once it matters |
| `pov` | 4 | .84 m | Follow the observer's real world attention |
| `horror` | 2.8 | .67 m | Wait for evidence, then bring shape into focus |

`range_m` is the **total** sharp band centered at the requested view depth. Lower
`aperture` (real-lens-inspired f-stop scale, not a calibrated camera), greater `intensity`,
and smaller band create more softness. `max_radius_px` is a hard aperture radius cap at
1920 picture height, scaled at proxies. `quality` changes samples (12 deterministic preview /
24 final), not the scripted focus plane. `bokeh` is a bounded weighting of existing small
bright areas within the same soft layer, not a synthetic glow or artificial bokeh dots.

## Horror and verification

Do not plan focus before a clue the audience should discover. Automatic selection never
chooses a ghost. An explicit actor rack to a ghost requires the existing `reveal` stage,
starts no earlier than the first fully formed **export frame**, and stays subject to
the cinematic screenplay/narrative gate. A named protected prop or actor likewise waits
for its screenplay embargo release. A focus choice neither makes an invisible ghost show
nor reveals a masked face. A measured rack can settle after a shape is already in picture.
An unrelated surface at the same distance can still look sharp: use framing/occlusion to hide
information, not blur alone. A narrative hold can be used instead of a motivated rack.

```bash
python main.py init --episode dua_gores --renderer threejs
python -m examples.focus_study --episode dua_gores
python main.py plan --episode dua_gores
python main.py review --episode dua_gores
python main.py stills --episode dua_gores --native

python main.py init --episode palang_focus --renderer threejs --cinematic
python -m examples.focus_study --episode palang_focus --horror
python main.py plan --episode palang_focus
python main.py review --episode palang_focus
python main.py narrative --episode palang_focus
```

`build/review.json` lists the profile, direction method, rack and cue provenance,
sampled focus distances/CoC, plus framing/fallback notes. Check contact sheets and phone-size
motion before approvals. The ghost recipe is draft source: ordinary review/sign-off gates still
apply. Compare the identical time, camera and lighting with `focus_depth` disabled (or intensity 0)
if diagnosing harsh edges. No audio is generated; example dialogue is silent captioned/viseme timing.
A previous plan/review cannot silently survive a lens-setting change.

### Renderer boundaries

The Three.js lens pass samples the **real** perspective depth texture at each visible location,
including per-pixel depth stamped by the existing Hybrid human rig; opaque ghost ink contributes
its world-anchored plate depth. Sky uses far depth. Distance and the sharp band determine near/far
circle of confusion; a depth-aware sample gate keeps outside layers from bleeding into focused
ink. Occlusion remains with scene geometry. Existing reflections are seen at the water surface,
not their own reconstructed reflected depths. Faint ghost fragments/fades, rain, fog, thin foliage
overlays, crowd atlas edges, and contact-shadows do not get independent translucent-layer reconstruction;
they inherit scene depth in this pass. Keep the effect conservative for layered atmospherics.
POV hand/device/flashlight artwork remains the kit's independent foreground insert; its HUD/intended
text remains readable, not simulated bokeh. Subtitles and titles are drawn after the lens.

This is a bounded screen-space approximation, not a physical aperture ray tracer, optical depth
of thin transparencies, a lens-brand emulation, or a visual/story approval. Opaque silhouettes are
conservatively protected, so extreme foreground bokeh cannot wrap fully around unseen surfaces.
No additional GPU API/dependency beyond the existing WebGL2 browser is required; use preview quality
where rendering time matters, and test the delivery browser. Technical reference:
[Three.js DepthTexture](https://threejs.org/docs/pages/DepthTexture.html) and
[Three.js RenderTarget](https://threejs.org/docs/pages/RenderTarget.html).
