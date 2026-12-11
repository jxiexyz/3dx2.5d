# Story-to-video planning

**Use this when a story already exists**, before constructing the set or
writing camera keys. The planner is local and read-only. It preserves the
exact UTF-8 input and source digest in its JSON report, accepts deliberate
scene/beat direction notes, and compares compatible KitKampung ingredients
based on those choices. It does not interpret arbitrary prose, write a new
story, invent shot timings, search the web, make assets, call a provider,
approve a scene or generate a movie.

## 1. Bring the story

    python main.py init --episode new_film --renderer threejs --living
    python main.py story-plan --episode new_film --input path/to/my-story.md

To paste from a terminal, run the command with **--input -** and paste until
end of input. To read the existing episode's **story.md**, omit **--input**.
These routes do not overwrite the episode or write any file. To save an
advisory report, explicitly redirect stdout to a file outside the production
sources. Markdown headings (levels 2–4), INT./EXT. screenplay slugs, and
numbered SCENE/ADEGAN headings are hints, not an inferred narrative
structure. Otherwise a text becomes one review section. A title/preface may
fall outside scene ranges; it remains in the exact JSON text. No language or
keyword guessing. Raw prose is an intake report: the filmmaker/agent
supplies the missing choices rather than operating on a fictional inference.

## 2. Turn the real scene into production decisions

Read each beat and name what changes and whose attention matters. Compare a
steady place-first wide against a purposeful cold open when acceptable. A
wide shows routes and relationships; a closer angle shows an action, detail
or reaction only when the audience needs it. A composition may hold through
several beats; this is not one camera cut per beat. POV/one-take are optional
moves authored from a visible eyeline or specific target. Do not put a phone,
flashlight, creature, weather or crowd in a story for which it has no job.

Supply **--notes path/to/direction.json** (see the
[notes schema](../schemas/story-plan-notes.schema.json)). Notes are suggestions,
not another screenplay or render source. They identify the required work:

| Note | How the planner uses it |
| --- | --- |
| Scene ID and source **lines** [first,last] | Exact 1-based inclusive source quotation, with ranges in source order; mandatory before a screenplay exists. |
| Scene **setting**, **light**, **activity** | Select a documented geometry/layout or lighting recipe; specify what is already happening at entry, even if deliberate stillness. Being labeled rural does not imply a crowd or a village reveal. |
| Scene **needs** | Optional supported kit parts/systems, **custom_piece** for a metric episode-local component, or **custom_mechanics** when supported art/rig/physics cannot do the job. Needs are choices, not new schema properties for the renderer. |
| Beat ID, source **lines**, **lead** | Which real change is driven by image, action, dialogue, sound, silence or optional context narration. Exact VO, SFX, visemes and times are never inferred. |
| Beat **purpose**, **attention**, **intent** | Compare options (place, action, exchange, reaction, detail, subjective, hold). Name a world, actor or prop and optional real prop part; say why this angle has a job. Where sufficient, the JSON includes a valid-shaped **shots[].coverage** suggestion for author review, not a camera solution. |
| Optional **layout_intent**, **light_intent**, **blocking_intent**, **sound_intent** | Add story-specific surfaces, light sources, hand and foot contact, and a cue or an intentional silence. These are attributable direction notes, never generated production values or timing. |
| Beat **motion**, **withhold** | Optional locked, track, one_take or walking_pov starting choice; say what not to show prematurely. Bind actual optics/pose/cue and verify the unseen thing does not leak. |
| Optional **source_sha256** | Copy from the JSON intake when fixing notes to that revision. A later text change fails instead of silently pointing ranges at different words. |

Compare an inhabited dusun reveal (different neighboring roof/wall forms,
route continuity) to an intentionally isolated porch (no extra houses).
Build the room or dry ground and foot supports before props; limit details
to what explains use and read the near/middle/far planes on a phone. This is
how to avoid a house used as a paddy, a blank sweep of ground where a verge
matters, or a workshop with only an unmotivated machine. Choose one
recognizable cue, then compose, register or extend honestly. Where the
input does not settle a choice, defer it explicitly. Reuse the existing
[World Builder](production_bible.md) and [camera coverage](coverage.md)
constraints, not an automatic visual style.

Keep actual sounds and visual clues first. Plan hearable ambience, contact
Foley or intentional quiet and let reactions have space. For a recurring
narrator use observations, memories and transitions that add something,
not announcements or recaps of what the audience sees. A dialogue-led scene
or a full silent story is valid. Use the separate
[external voice](../.agents/skills/elevenlabs-voice/SKILL.md) and
[external SFX](../.agents/skills/elevenlabs-sfx/SKILL.md) instructions;
no recorder, TTS, ASR, API or synthetic actor audition is triggered.

## 3. Bring decisions back to the normal editor

Once **screenplay.json** exists, **story-plan** uses its actual scene/beat IDs
and substantive fields rather than creating or reconstructing them. Use the
same IDs in direction notes (or omit notes). Proposed visual attention can
differ from screenplay evidence, but you must explain and review the result.
Where applicable it uses declared world **setting** or the presence of
fields/routes for a recipe, not a diagnosis of what renders. A home is not by
itself a claim of isolation. With no known room/lighting meaning the report
asks instead of choosing a stock scene. For a real production, keep
**screenplay.json**, **narrative.json**, **cast.json**, **worlds.json** and
**treatment.json** in their existing roles; do not feed this report to the
renderer. Write/review the screenplay and normal narrative approvals.

After authoring edits, **--check-picture** runs the existing screenplay
binding over the current episode, returning actual scene/shot/frame evidence,
project source fingerprint and any authored cue intervals (including a
**timing_only** vs **external_vo** distinction). It does not verify spoken
word timing, human performance, audio levels or whether the suggested
angles look good. The normal path remains **plan → review → contact-sheet
--proof → contact-sheet --proof --verify**. Managed stories still require their
pre-picture read-through; the planner cannot sign or bypass approvals.

## Two different stories and one method

In the commands below, the pre-pictured plans are saved only when you opt
to redirect the output. The example inputs and their JSON note files are
separate, intentionally short, and not templates for the story you bring.

    python main.py init --episode plan_demo --renderer threejs --living
    python main.py story-plan --episode plan_demo --input examples/story_plan/kain-biru.md --notes examples/story_plan/kain-biru.notes.json --format markdown
    python main.py story-plan --episode plan_demo --input examples/story_plan/payung-hijau.md --notes examples/story_plan/payung-hijau.notes.json --format markdown

*Kain Biru* moves from dusk paddy geography through a listening reaction
and grounded insert to an isolated night porch. *Payung Hijau* is a quiet
afternoon market and lived-in bilik conversation; it prioritizes ordinary
carry contact and subtext, not a reveal or extra camera motion. Try changing
the shot intention, place, prop needs and context to suit your own story.
No scene data are changed.

The first *Kain Biru* scene has an expressly silent physical layout study:
paddy wide, Ika listening from a second lens, then an insert of the same
post. A native 1080×1920 sheet proves the visual handoff, not a complete
scene or the implied knock. Start a separate, explicitly non-managed study
for the example only:

    python main.py init --episode kain_slice --renderer threejs
    python -m examples.story_plan_slice --episode kain_slice
    python main.py plan --episode kain_slice
    python main.py review --episode kain_slice
    python main.py contact-sheet --episode kain_slice --proof
    python main.py contact-sheet --episode kain_slice --proof --verify

For a finished film use the real managed production workflow, not the study
shortcut. No video is made by any command above.
