# Start here: one local filmmaker, one Hybrid episode

Read the [Production Bible](docs/production_bible.md) first, then choose the
existing recipe that serves the story. Do not start by copying a finished
episode. The recommended path below explicitly selects Hybrid; plain
`init` still opens the legacy-compatible workflow and no old episode changes.

## Start the episode

Follow the [Three.js installation and coverage guide](docs/threejs.md), then:

```sh
python main.py init --episode my_film --renderer threejs --living
```

If you already have the story, paste or import it into the read-only
[story-plan CLI](docs/story_plan.md) and choose a scene/beat direction before
writing production sources. This walkthrough and its approvals still apply.

1. Write a short brief in `story.md`: whose experience, what changes, what
   place and time, what must be visible or heard, what must stay hidden. Use a
   screenplay, not a list of shots illustrating every word of narration. Start
   from the [screenplay guide](docs/storytelling-workbench.md) and the existing
   [template](templates/screenplay.example.json) to author `screenplay.json`.
   Inspect it without a complete cut with
   `python main.py screenplay --episode my_film --draft`. Also author the
   episode's `narrative.json` (scene intent, lead channels, reveal and living
   patterns) against the [cinematic narrative contract](docs/cinematic-narrative-gate.md).
   Use `narrative --draft` to obtain the fillable script-review packet. Put a real
   read-through and findings in episode-local `script-review.json`; the report
   cannot approve your own writing on your behalf.
2. Build fresh `cast.json`, `worlds.json` and `treatment.json` from that brief.
   Put reusable made-to-measure pieces in optional `components.json`; place
   them in the world using local IDs. Use the
   [world extension steps](docs/extend_world.md) and the World Builder section
   of the Bible to decide what to compose versus invent. Decide how the place
   was being used before the lead arrived; [set-life tracks](docs/lived_set_activity.md#the-place-is-active-before-the-lead-arrives)
   are optional for ongoing work, not obligatory crowd or motion. For an outdoor rural
   set, map the worn ground and decide what is swept or grows; place any
   [readable verge clumps](docs/three_ground.md#put-near-growth-where-the-camera-can-see-it)
   beside the route rather than depending only on far scatter. Confirm the
   ground on the wide and reverse. For an original actor,
   author the [illustrated cast](docs/character-design.md), then check front,
   side and back with
   `python main.py design --episode my_film --character YOUR_ACTOR_ID`.
   If the story is voiced, import external takes and authored timing only.
   See [voice](.agents/skills/elevenlabs-voice/SKILL.md),
   [SFX](.agents/skills/elevenlabs-sfx/SKILL.md) and
   [subtitles](docs/subtitles.md). Silent and dialogue-led films are valid.
3. Plan, review, then resolve the existing script/narrative checks before
   requesting picture evidence. Inspect the narrative report and approve with
   a real name and review note when the work is ready. The normal process, not
   this document, determines required approvals. For an inhabited village,
   declare its [settlement context and actual reveal](docs/village_reveal.md).
   The new Hybrid production path checks that reveal from real shot geometry
   and requires current still proof before picture approval. See
   [narrative gate](docs/cinematic-narrative-gate.md).

```sh
python main.py plan --episode my_film
python main.py review --episode my_film
python main.py narrative --episode my_film --action check
# After the actual narrative read-through and revisions, record script approval:
python main.py narrative --episode my_film --action approve --by "Actual reviewer" --note "Read the exact current script and verified the required checks."
# Still-only visual check with shot and authored proof frames:
python main.py contact-sheet --episode my_film --proof
python main.py contact-sheet --episode my_film --proof --verify
```

The [contact-sheet guide](docs/contact_sheet.md) explains the timestamp, panel
selection and source receipt. A sheet is not moving footage, audio review or
approval. For a finished film follow the existing reviewed
`storyboard → render --proxy → approve → render → validate --decode` path,
checking the real proxy with audio before picture approval. If only stills
were requested, stop at the sheet.

## Practice in two different places without producing a video

These are independent original authoring studies, **not** two templates for
films or replacements for the narrative workflow. The minimal `init` here
selects Hybrid but intentionally omits `--living` because they are layout studies,
not approved narrative productions.

```sh
python main.py init --episode clinic_study --renderer threejs
python -m examples.three_production_places --episode clinic_study --setting clinic
python main.py plan --episode clinic_study
python main.py review --episode clinic_study
python main.py contact-sheet --episode clinic_study --proof

python main.py init --episode terminal_study --renderer threejs
python -m examples.three_production_places --episode terminal_study --setting terminal
python main.py plan --episode terminal_study
python main.py review --episode terminal_study
python main.py contact-sheet --episode terminal_study --proof
```

Change a fact and its visible consequence: a closed clinic might need a
notice and a locked door, not more furniture; a rush-hour terminal needs a
different lane and foreground sight line, not more scenery behind the van.
An entirely different story can share the commissioning/review method without
reusing these locations, characters, signs or camera marks.

Optional actor art: [Organic illustrated actors](docs/character_illustration_v2.md) explains local cast/acting design, same-action cross-cut phase and visible proof.

For new character design, use the [Kampung Riso authoring and still review guide](docs/kampung-riso.md). This does not migrate existing cast.
