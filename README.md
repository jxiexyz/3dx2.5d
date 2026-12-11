# Kampung Senja Kit

A local **native 9:16** animation kit for illustrated village stories: mauve and copper dusk, muted materials, readable faces and clothes, rooted rice plants in field plots, and stable cameras with real depth layering. This is an independent project; it does not need ShadowKit or a network connection to render.

For the optional Three.js exterior renderer, installation and shot coverage, see [the migration guide](docs/threejs.md).
The [native ground guide](docs/three_ground.md) covers loam, brick paving, worn treads and planted verges.
For a deeper inhabited interior, use [room-local staging, open-window light and depth review](docs/three_set_direction.md).
Mix ordinary foliage with [old-growth brown trees](docs/three_trees.md) when a real trunk and roots should read.
Use [the settlement recipe](docs/three_settlement.md) for authored neighboring houses or intentional isolation.
For roads that continue behind the set or join another route, see [road continuity](docs/three_routes.md).
For a strong gust with loose leaves or lightweight paper, see [native wind debris](docs/three_wind.md).
For an optional one-take reveal or a held POV redirect, see [continuous camera takes](docs/continuous_take.md).
For a stable first-person route with a real world-space cone, see [walking flashlight POV](docs/walking_flashlight.md).
For groups of villagers, a peaceful march or a worried dispersal, see [native background extras](docs/crowd.md).
For editable in-world phone pages and timed grip cues, see the [Phone Screen Story Kit](docs/phone-screen-kit.md).
For authored clothing layers, small civilian gear and mixed extras, see [wardrobe and carrying](docs/civilian_wardrobe.md).
For places that feel used rather than filled, see [functional set construction, world-clock residents and circulation review](docs/lived_set_activity.md).
For a warung name, painted wall or cloth banner in the actual world, see [Three.js surface lettering](docs/three_signage.md).
To invent reusable scenery or props instead of guessing presets, use the [local component workshop and extension guide](docs/extend_world.md).

In the original demo, **Lonceng di Pematang** (*Bell on the Field Path*), Sari catches up to Bayu on a raised path. Bayu hears something, and an insert separates a moving bell from a stationary ribbon. The story, characters, art and example audio were made for this kit. Reference footage is not bundled; see the [reference breakdown](docs/reference-breakdown.md).

The kit uses one local filmmaking workflow: author the episode, check the actual picture and sound, then approve and export.

## Start a new Hybrid production

[Start Here](START_HERE.md) gives the canonical Hybrid commands; the [Production Bible](docs/production_bible.md) separates fixed visual identity from the designs a new story can invent. Read [native contact sheets](docs/contact_sheet.md) if you only need still evidence. Have a story already? [Use the story-plan CLI](docs/story_plan.md) to choose kit options per scene before building.

## Run locally

Requires Python 3.10+, FFmpeg and ffprobe, with the libx264 encoder on your PATH.

```sh
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

python main.py demo --episode lonceng
python main.py plan --episode lonceng
python main.py review --episode lonceng
python main.py stills --episode lonceng
python main.py render --episode lonceng --proxy
```

Watch `episodes/lonceng/final/preview.mp4` and check warnings and stills in `build/`. Revise the source as needed, then rerun the plan, review, and proxy. Use the actual reviewer's name and an accurate note before exporting the master:

```sh
python main.py approve --episode lonceng --by "Actual reviewer" --note "Watched the preview and checked continuity."
python main.py render --episode lonceng
python main.py validate --episode lonceng --decode
python -m unittest discover -s tests -v
```

The master, `final/episode.mp4`, is H.264/yuv420p with square pixels at **1080×1920**, not upscaled. Projects accept 24 or 30 fps. The 450×800 proxy is for review only. Master approval is tied to a hash of the actual sources, not a name; editing story, cast, world, shots, or audio invalidates the previous approval. Local approval is neither publication nor owner approval.

Use `python main.py init --episode new_story --living` for a new narrative production. Use plain `init` for a minimal practice project.

**Reopening an older episode:** A previous Studio/Lean episode can use the same local commands. The old `studio_gate` marker, crew folder, and research/sound handoff sidecars are ignored; nothing is deleted or replayed. The actual story, shots, mix and local ElevenLabs recordings remain in their ordinary sources. Stop any older process editing the episode before reopening it; unmerged proposals do not become part of the film. Rebuild the plan, review, storyboard and proxy and record any required script and final approvals before exporting. Old Lean receipts may be stale because their handoff files are no longer part of the media fingerprint. Previously rendered files remain on disk.

To regenerate **Tutup Kaleng** locally, start with `init --episode rice --living` and run `python -m examples.tutup_kaleng --episode rice`. See the [water and rice rehearsal](docs/water-surface.md).

| Location | Purpose |
|---|---|
| `AGENTS.md`, `docs/` | Production and QA workflows, art direction, authoring, and reference analysis |
| `configs/`, `schemas/`, `templates/` | Local palettes, starter files, and version 1 schemas |
| `episodes/<id>/story.md`, `treatment.json` | Story and shot intent, time, camera, action, cuts, captions, and audio mix |
| `episodes/<id>/cast.json`, `worlds.json`, `audio/` | Character design, world geometry, and audio you are authorized to use |
| `kampung/` | Camera projection, validation, actor and environment animation, rendering, captions, and export |
| `examples/`, `tests/` | Original data-driven demos and tests |

The runtime includes eye/look/lens keyframes, depth layering, assembled paths/fields/plants/houses/props, front/rear/profile staging, blinks and gestures, wind in foliage, color grading, clean SRT captions, and imported music/effects/VO. It does **not** provide TTS, automatic phoneme alignment, video tracking, reference assets, automatic networking, or full 3D generation. Illustrative walk cycles, contacts, and visual references still need to be watched. See [authoring](docs/authoring.md) and [review](docs/review.md).

## Story, performance, and editing

New projects use [three-word subtitles](docs/subtitles.md): white text with the current word in yellow. Author word timings to match a recording; otherwise review labels them as estimates. Existing projects retain their classic captions until switched.

- **Story and screenplay.** [Draft brief and dialogue](docs/storytelling-workbench.md) before shot blocking, then bind actual evidence, choices, reveals, narration, and clean captions to the cut. Two independent rehearsal episodes use the same tools. [Editorial workbench](docs/editorial-workbench.md) covers hooks, escalation, payoff, `brief`, `storyboard`, `review`, and reusing verified lessons with `learn`. It includes custom prop examples.
- **World interaction.** [Measured components can be picked up, carried and released, or ridden](docs/world_interaction.md) with authored grip, saddle, footrest and wheel anchors. Geometry and behavior are separate; no fixed motorcycle or prop list.
- **Object color and materials.** [Pick material first, paint second](docs/object_materials.md) for new three-dimensional elements or measured components. Customize the scene without applying a global palette shift.
- **Landscape construction.** [River, lake and mountain recipes](docs/river-lake-mountain.md) provide opt-in waterways, calibrated walkable bridges and a shared terrain surface for paths and feet. Bring your own scene layout.
- **Narrative production gate.** [The narrative guide](docs/cinematic-narrative-gate.md) checks story and read-through before preview and render. Choose picture, reaction, dialogue/offscreen voice, sound, silence, or narrator according to the beat. Use [causality](docs/kausalitas-cerita.md) to connect decisions, triggers and outcomes, not to force a formula. [First experience](docs/voice-first-experience.md) protects real reveals, effects and lines from spoilers and recaps. [Narration as a companion](docs/cinematic-narrative-gate.md#narration-as-a-companion) brings a chosen narrator through the film’s major turns without covering real experience or forcing a density. [Story time](docs/story-time-and-narration.md) checks motivated skips.
- **ElevenLabs voice recipes.** [The repository skill](.agents/skills/elevenlabs-voice/SKILL.md) covers natural Indonesian horror narration, dialogue, external take binding and optional offline FFmpeg finishing. Invoke `$elevenlabs-voice` in a skill-aware checkout; it does not run Text to Speech.
- **ElevenLabs sound effect recipes.** [The repository skill](.agents/skills/elevenlabs-sfx/SKILL.md) covers prompts, take selection and local import for screams, echoes, birds, beds and Foley. In a skill-aware checkout, invoke `$elevenlabs-sfx` or open the guide directly. No provider runs from the kit.
- **Horror sound direction.** [Author sound around the reveal](docs/horror-sound-direction.md) using local ambience, Foley, tension, intentional dips and optional sample-locked stingers. The existing mixer protects imported VO; no effect or speech provider runs.
- **Openings and concurrent action.** [Place-to-character openings](docs/pembuka-tempat-dan-tokoh.md) keep location reveals, optional titles and place narration before cutting to already-moving characters. [Living scenes](docs/adegan-hidup.md) verify action and cue timing without counting camera motion as acting. Ordinary titles remain serif; horror overlays can explicitly select bundled Creepster. Old workflows remain compatible.
- **Local performances and sound.** Export clean words per performer and keep directions separate. Record voice externally and import the resulting local media. [Dialogue and NPCs](docs/dialog-dan-npc.md) support manually authored visemes, closed mouths during pauses, and episode-local character blueprints. [Cross-cut sound and prop continuity](docs/kontinuitas-suara-dan-prop.md) keeps one take across picture cuts and one world-space prop with real grip/contact. Useful for a mistaken sound source, reaction, hand-off, or reveal without recap.
- **Character staging.** The optional illustrated rig improves the face, hands, hair, shoes, and clothing on the same motion system. Inspect the real cast with `python main.py design --episode NAME --character ID`. [Character design](docs/character-design.md) and [body heading and gaze](docs/arah-dan-lirikan-karakter.md) cover facing and turns. [The movement library](docs/movement-library.md) covers sit/stand, bed transitions, crouch, low reaches and startles; chairs, beds and benches provide actual support marks. Try `python main.py motion-demo --episode jeda`.
- **Camera direction.** [Long optical zoom](docs/zoom-optik.md) goes from a wide to a focused close view in one stable setup, with a real actor or prop target. [Cinematic direction and POV](docs/cinematic-direction.md) covers authored angle and movement, phone/flashlight inserts, and continuity.
- **Apparitions.** [Ghost design and motion](docs/kit-hantu.md) supports episode-local creatures: a shrouded *pocong* with short hops or a floating/still long-haired silhouette. Set face geometry, eyes, jaw, cloth, color, and expression. Use `ghost` for blueprints/sheets or `design` for imported cast. [Apparition staging](docs/hantu-samar-dan-reveal.md) supports hidden, brief partial, and full climax appearances and measures teaser exposure across cuts. Ordinary human episodes and ungated old projects are unchanged.

## Sets, atmosphere, and finishing

- **Rimba.** Choose `rimba_night` or `rimba_day` for layered canopy, cool lamp-lit nights or warmer daylight, and stilt-house stairs and interiors. See [style and footing](docs/rimba-style.md) and the [Rimba reference notes](docs/rimba-reference-breakdown.md). Existing palettes remain available.
- **Readable geography.** Choose one clear landmark, a real action route, and up to three contextual cues in one world. `setting` supports ridges and slope edges across angles; `outcrop` is a grounded rock, not a backdrop card. [Setting foundations](docs/fondasi-latar.md) covers paths, stairs, framing and checks. [Contextual dressing](docs/dressing-konteks.md) adds a few grounded details in a room, porch or forest without blocking the route. Both are opt-in.
- **Houses and doors.** [Bilik houses](docs/rumah-bilik.md) have opaque woven bamboo walls, wooden frames, steps, porch supports and explicit door/window openings. Interior lamps can tint the weave without making it transparent. [Timber, graded yards and mounted lights](docs/fondasi-rumah-kayu.md) cover an original approach or entrance. [Packed earth, hinged doors and handles](docs/tanah-dan-pintu.md) covers warm earth, real open/close motions, clear thresholds, and a matching door state after a cut.
- **Clean finishing.** The kit does not add digital grain or rely on a sharpen filter. Gradients, lighting, weave and actor edges come from the render; see [clean finishing](docs/finishing-jernih.md). [Ground cover](docs/ground-cover.md) and [weather](docs/weather.md) are authored, opt-in layers.

Repository instructions and starter guidance are in English. Example stories may use Indonesian or another language for cultural authenticity; author your own dialogue, captions and VO in the language of your production. Existing episode content and machine field names do not need translation.

[Optional Three.js picture backend: setup and migration coverage](docs/threejs.md). Legacy remains the default.

For a new adult-proportioned illustrated cast with continuous yaw and optional expressions, see [Organic illustrated actors](docs/character_illustration_v2.md). Existing characters do not change.

For existing or unfamiliar apparitions, see [Ghost discovery, research and expansion](docs/ghost-library.md). Use source-linked profiles, render actual proof, and retain the original timed reveal gate.
- [Cinematic lens focus and depth of field](docs/depth-focus.md): native depth, story/dialogue/gaze targets, and reveal-safe rack focus.
- [Manhwa V3 human illustration](docs/manhwa-v3.md): five-view vector art, layered wind-aware waves, and the existing acting rig.

For new illustrated actors start with [Kampung Riso](docs/kampung-riso.md), the owner’s Simple v2 character artwork on the existing metric rig. Existing cast, including explicit [Manhwa V8](docs/manhwa-v8.md), retain their selected artwork. Migrate explicitly and compare the actual frames before rendering.
