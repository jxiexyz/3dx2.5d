# Hybrid 2-D characters on Three.js worlds

The optional `threejs` picture backend draws supported metric worlds in WebGL and preserves KitKampung's illustrated characters. It is the Hybrid path, not the earlier mesh-body prototype. Use it through the ordinary KitKampung CLI. Existing episodes select the Pillow renderer when the project omits `renderer`. The backend is an episode source setting. Changing it invalidates the plan, picture approval and export receipts through the existing source fingerprint.

For an opt-in unified landscape with measured sculpting, water-level terraces, rooted species, directional shadows and authored depth, see [Hybrid Environment Studio](environment_studio.md).

For brick paths with shared foot support, rooted grass and terrain-aware loam, see [the native ground kit](three_ground.md).
See [set direction](three_set_direction.md) for fixed room-local assembly, open-window light and optional layer review.
Use [old-growth trees](three_trees.md) for optional solid brown wood, grounded exposed roots and sparse/dry crown variation.
Use [settlement staging](three_settlement.md) for lighter neighbor hulls along a shared lane, with optional coverage review.
Use [native wind debris](three_wind.md) for loose leaves or paper on the same gust clock as trees.
Use [native background extras](crowd.md) for lightweight opt-in neighborhood and peaceful group staging.
Author reusable custom scenery and real local reach points with [the component extension guide](extend_world.md).

## Run locally

Install the normal Python requirements and FFmpeg tools first. The following dependencies are needed only for Three.js. Use a local Chromium with WebGL2 or install Playwright's headless Chromium. A GPU is optional if Chromium can create a software WebGL2 context.

```sh
python -m pip install -r requirements-three.txt
npm ci --prefix kampung/three
python -m playwright install chromium --only-shell
python main.py demo --episode sawah_three --renderer threejs
python main.py plan --episode sawah_three
python main.py review --episode sawah_three
python main.py stills --episode sawah_three
python main.py render --episode sawah_three --proxy
```

Set `KITKAMPUNG_CHROMIUM` to a compatible Chromium executable to use an existing browser. On a minimal Linux installation, install the system libraries required by that browser. All JavaScript modules are served inside the local browser session from the pinned npm package and repository files. Rendering needs no CDN, open network port or browser sign-in.

Use `init --renderer threejs` for a new empty project. In an existing episode, set `"renderer": "threejs"` in `project.json`, then plan and review again. Set the value to `legacy` or omit it to select the original engine. For editorial projects, run the ordinary storyboard and evidence checks. After the filmmaker reviews the proxy, follow the existing named approval, native render and `validate --decode` steps in the README. The renderer writes to the usual episode output paths. Use separate episode IDs to keep both versions for comparison.

## Where the frame comes from

| Stage | Implementation in this slice |
| --- | --- |
| Episode sources and time | Python validates the same project, cast, worlds and treatment. The plan supplies the frame count, local shot time and absolute episode time. |
| World | Three.js draws depth-tested terrain, fields, foliage, enclosed bilik/timber stages and furniture. River/lake footprints, shoreline, reflective water and bridge planks/piers use the existing landform authoring data. |
| People | The original Python art paints legs, body, arms, head and authored accessories using the existing projected joints, pose/contact, speech shapes and camera. Each final visible painted fragment gets its depth from its articulated part. Three.js tests that depth against world geometry, so a foreground pole cuts only the portions it actually covers. |
| Camera | The existing keyframe, director, optical-zoom and character-eye controllers still choose the camera. The bridge maps the sampled eye, yaw, lens, horizon, principal point and near plane to a Three.js perspective camera. The POV observer is omitted from the visible cast. |
| Finishing | Full-size WebGL frames return to the original grading, cut, title, classic/karaoke subtitle and SRT stages. The shared encoder receives the requested raster directly. FFmpeg still mixes the external audio sources. External VO files use the ordinary audio workflow. |

The camera reflects the kit's positive forward Z at the scene boundary. Its vertical field of view is `2 * atan(0.5 / lens)`. The off-axis projection preserves the kit's horizon and screen target during a pan or an optical zoom. Pixel ratio is one at both 450×800 and 1080×1920. The bridge transfers lossless PNG frames and keeps one browser alive for the render. The user scene does not need to enable a different asset format. [PerspectiveCamera](https://threejs.org/docs/pages/PerspectiveCamera.html) · [WebGLRenderer](https://threejs.org/docs/pages/WebGLRenderer.html)

## Historical phase-1 measurements (before Hybrid)

| Matched native exports | Video | Sound and caption checks |
| --- | --- | --- |
| Four-shot production demo | 385 frames, 30 fps, 12.833 s | Both decoded stereo mixes have the same PCM SHA-256; both SRT files have the same SHA-256. |
| Walk to Sari’s POV | 60 frames, 24 fps, 2.500 s | The corresponding PCM and SRT hashes also match. |

These four earlier exports passed `main.py validate --decode` at 1080×1920, H.264/yuv420p, square pixels, display aspect 9:16 and AAC audio. FFmpeg crop detection sampled at 4 fps returned the full 1080×1920 rectangle throughout the sampled frames. These runs used Three.js 0.181.2, Python Playwright 1.62.0 and headless Chromium 143 on Linux. The paired test audio is ambience and effects; there is no spoken track in these exports.

## Read actual color and depth together

Human art is generated by `kampung.character_art`; there is no 3-D human body underneath. `kampung.three_illustration` collects the same painted limb and clothing layers, computes each visible part's perspective-correct depth from its joint chain, and packs color plus depth into two cropped textures. `kampung/three/actor.js` writes that depth per pixel. The raster quad supplies an address, not a single physical depth plane. Foreground world occlusion, distance, and partial concealment are evaluated in the real WebGL scene. Contacts still use actual terrain, furniture and wrist constraints, and small contact shadows follow measured foot/support marks. A bounded warm tint follows the nearby authored practical light and the mount side. This is not a full 3-D human skin, perfect intersection volume, or general real-time rig engine.

The illustrated rig selects the original front, profile and rear art from the actor/camera relationship. Near the existing view thresholds it crossfades compatible paint over moving shared joints. That is a deliberate transition between drawings, **not** a new sculpted ¾ view. Stable authored world heading matters. A very old simple cast is adapted to the existing articulated illustrator in Hybrid; select legacy for exact historical art. Three.js picture approvals have a new generation fingerprint: reopen and re-review older Three.js projects before approving this output. Legacy remains the default and its fingerprints stay unchanged.

```sh
python main.py init --episode hybrid_walk
python -m examples.three_hybrid_walk --episode hybrid_walk --renderer threejs
python main.py plan --episode hybrid_walk
python main.py review --episode hybrid_walk
python main.py render --episode hybrid_walk --proxy
# Inspect the full shot, then record the actual reviewer, render and validate --decode.
```

Repeat with a different episode ID and `--renderer legacy` for the identical tracking setup on the original renderer. In the 6.60-second proof Sita is walking from the first frame. The camera moves from front past a route marker to side and rear. At about 1.90 seconds the physical post covers only part of the person. The final view is real rear artwork, not a mirror or a stale front texture.

## Production coverage and limits

- **Houses and props.** `examples.door_story` verifies one leaf, the same latch/attached wrist, actual threshold clearance and a matching angle inside the same house. `examples.bilik_story` verifies opaque weave/material and closed/recessed or open apertures. Authored polygon/box/line props and carried objects use the original absolute clock and physical grip. Timber warmth is an approximation, not legacy woven light seep or global illumination.
- **Furniture and acting.** The original illustrated rig drives grounded gait, look, turns, gestures, sitting, crouch, reaching and its bed lie/wake/get-up poses. The mattress is normal depth geometry, so an arm or leg can become occluded by it. Hands and motion keep the earlier authored constraints, not arbitrary grabs. Human reflections in lake/river are **not** implemented: the reflected scene contains its actual world scenery, not a duplicate of the actor painted from the wrong viewpoint.
- **Weather, terrain, river/lake and bridge.** Existing authored meter-space grid, world-time weather, slope, routes and shelter rules still apply. A bounded planar [mirror target](https://threejs.org/docs/pages/Reflector.html) renders inverted world geometry below the shoreline; the water shader adds stationary lake ripples or directional river motion. It does not simulate fluid flow, swimming or caustics. The bridge is supported, built from authored boards and rail faces, grounded on both banks and shares walking support with the character kit. Try `examples.bentang_alam` and set its generated project renderer to `threejs`. Set or review reflection/ripple strength per scene rather than expecting a fixed water color.
- **Ghost concealment and reveal.** The same optional cinematic script gate and runtime hidden/glimpse/reveal windows still govern timing. The original pocong/hair art is an explicitly planar illustrated apparition at its metric height, with normal geometric cover. `examples.ghost_staging_rehearsal` provides the causal reveal, not a default jump-scare or a skip of script approval. Do not fake owner approval.
- **POV torch.** The original handheld POV and occlusion check author a beam on a selected physical wall. Only the designated wall panels receive the soft spot; door and aperture depth can hide it. No arbitrary cone placed on top of a frame and no general volumetric lighting. `examples.pov_story` exercises phone, torch and a return to the observer.
- **Still outside this renderer:** legacy cutaway stilt housing, authored setting shelves, roof drips and tabletop runoff; certain incompatible mixtures of a landform with flat fields/ground. These still reject clearly. The engine does not promise identical lighting, atmospheric shapes or textures to legacy, complete mirror effects, fully volumetric human/ghost geometry, or third-party browser/GPU parity. Use `legacy` where required. Keep picture, subtitle and authored local audio verification separate. No code in the migration generates or uploads speech.

The one-shot track and scene tests are reusable rather than a required story. With the optional dependencies installed:

```sh
KITKAMPUNG_TEST_WEBGL=1 python -m unittest discover -s tests -p 'test_three*.py'
```
