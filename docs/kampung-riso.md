# Kampung Riso · Simple v2 character art

The canonical art comes from the owner's `kitkampung_simple_v2.py` (not Manhwa
V8 or V8 Simple). In a newly initialized project the starter cast and `npc`
use `kampung_riso`; existing episodes keep their selected versions, including
explicit V8 or older art. The Hybrid renderer, pose clock, background set,
camera, rain, sound and subtitles do not change. This is a 2D illustration
with real depth-stamped parts in a Three.js world, not a 3D actor.

## What should match

- Original colored fill and precise ink are a little out of register, like
  sablon, without randomized wobble or screen-space grain. A close front view
  progressively uses the lighter-weight ink and offset from the original
  detail bust. Preserve clean contours and the original small eye/lid.
- Rolled cuffs, red thong sandals, diagonal X plaster on the right forearm,
  Rana's jambul and chili-red sarung, Ika's hair clip and loose wall of hair.
  The illustration has no sheet stamp, text plaque, paper texture or crop in
  the episode. Red is an accent, not a scene grade.
- The authored views are front, right profile and back. Three-quarter
  images are shaped from these with a bounded nonlinear cage, not separate
  authored plates; left profile reflects the right, without incorrectly
  transferring the plaster to the left arm. Real source art does not show a
  clip in right profile. Family transitions can be noticeable in a big turn.
- Body, neck, arms and feet use the same keyed metric pose and scene contact
  targets as earlier versions; rounds and fabric bends are still simplified.
  Check bent knees, overlapping legs/hands and footwear at the shoot angle,
  especially for chairs and beds. No new physical clothing solver or exact
  finger pose was added.

## Cast authoring

Use a stock `rig: "illustrated"`, plain trousers and either
`illustration: {"version":"kampung_riso","model":"rana"}` for short hair or
`{"version":"kampung_riso","model":"ika"}` for loose hair. Keep `height` in
metres and supply the normal `portrait_age`, skin, clothes and hair fields.
Vary `build`, `face_shape`, portrait age, and bounded illustration head,
trouser and sleeve dimensions. The optional `illustration.palette` sets
`skin_base`, `skin_shadow`, `shirt_base`, `shirt_shadow`, `hair`, `eyes`,
`pants` and `shoe` directly on the art; if only a base is set, the original
base-to-shadow difference is retained within the available gamut. Gray hair
or other palette choices require a useful in-scene preview. Keep the red
markings restrained. `npc` maps its authored blueprint colors to these
fields. Upgrading an existing story is a deliberate per-cast opt-in, not a
new coat for all prior projects.

Use the NPC and design workflow for original people. These controls retain
the two families, not new authored garments, differently cut hair, age
lines, arbitrary external art or every possible knee bend. Alternate
headwear and jackets are not silently supported by this variant; use a
supported episode-local overlay or make and review a new vector family.
Move the rig with the same acting, heading, path, furniture, and hand/contact
keys. The lip lane uses existing manual visemes or imported audio with
authored timing; the rig does not invent speech or verify lip sync.

## Inspect the still proof

```sh
python main.py init --episode riso_study --renderer threejs
python -m examples.kampung_riso_study --episode riso_study
python main.py plan --episode riso_study
python main.py review --episode riso_study
python main.py contact-sheet --episode riso_study --proof
python main.py contact-sheet --episode riso_study --proof --verify
```

Check front/profile/rear first in a neutral light at matched height and
floor baseline. Then check a real close frame with a cue, a side or rear
gait, a low pose and the visible hand/prop contact in the production lens.
Use an additional timed frame for any animated claim; a still sheet does
not establish continuous motion or audible speech.

The offline importer `scripts/import_kampung_riso.py` pins the exact reviewed
owner Python file by SHA-256, extracts only its geometry declarations with
restricted builtins, and exports a validated inert path ledger. It rejects
an alternate file, doesn't import or run the attached CLI, and is not for
third-party uploads. In an actual scene neither Python/SVG attachments,
reference PNGs, URLs, sheet markup nor executable assets are loaded.
