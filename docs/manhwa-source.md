# Manhwa V3 source: whole-body reference artwork

Choose `illustration.version: manhwa_v3_source` and `model: rana | ika` for the
stock adult short-sleeve and trouser drawing. This path is not Manhwa V3.2 with
another color. It uses the full-body vector artwork, including the original
shirt/collar, arm/fingers, leg panels, trouser seams/pockets/cuffs, and shoe
uppers/sole stripes. Existing `manhwa_v3` (including the cheek, brow, blouse-fit
and neck changes) and `organic_v2` entries keep the exact existing renderer.
`npc --modern` chooses the source mode for **new stock adult** entries; older,
layered costume, or explicitly recolored entries keep the authored V3 route.
The kit's renderer default is not changed.

```bash
python main.py init --episode source_art_test --renderer threejs
python -m examples.manhwa_source_study --episode source_art_test
python main.py plan --episode source_art_test
python main.py review --episode source_art_test
python main.py stills --episode source_art_test --native
python main.py design --episode source_art_test --character rana --compare
```

The table at `kampung/character_assets/manhwa_source.json` consists of **223**
allow-listed path/ellipse records (54 original trouser and footwear records
included). With the exact authorized input, `scripts/import_manhwa_source.py
SOURCE.svg --out TEMP.json` reproduces it without executing the supplied Python,
using SVG markup at runtime, fetching assets, or copying rendered images into
the kit. The importer is scoped to the original chart fingerprint, not a
general SVG or external font pipeline. Source colors and gradient stops are
preserved under neutral light; the ordinary world can add practical light,
focus and depth effects to the resulting 2D art.

## What the reference gate actually proves

The included working demo uses the same drawing backend as the transparent
actor plates, not a separate “reference sheet” renderer. The review paired all
six neutral front/profile/rear plates with clean rasterizations of the original
SVG groups, excluding reference labels and guide layout. The matching
transparent layer was aligned with **one analytic scale and floor origin per
view**, without separately fitting head, trousers or shoes. Mask IoU at alpha
>150 was 99.57–99.71% overall; the separate face/upper head strip was
99.62–99.84%, trousers 99.57–99.77%, and footwear 98.52–98.60%. Mean neutral
shared-opaque RGB difference across all pixels was 0.79–1.22 levels of 255.
Curves are sampled into supersampled vector strokes: anti-aliasing,
object-relative gradient interpolation, and stroke ends are not pixel-identical
to the SVG's renderer. These static values are not a validation of every pose
or lighting setting.

## How the artwork moves

- Skinning uses the existing posed vs neutral hip/chest/head,
  shoulder/elbow/hand and hip/knee/ankle shapes. Closely separated vector
  contours and original paint details are deformed together; the trouser
  cuffs and illustrated shoes remain part of the source material. Deep
  crouches add an overlap panel whose widths are measured from the original
  trouser sections, keeping the diagonal folded knees connected.
- Existing world-space foot/hand contacts, path, action clocks and cameras
  drive the pose unchanged. Shoe profiles are the original authored
  vectors, not an Organic V2 hull. Neutral near/far sole spacing stays as
  drawn; movement uses physical heel/terrain deltas. Four-limb contact can
  still require visual review for a new prop or strongly angled lens.
- Head motion morphs individual vector regions between the three original
  keys and independently authored 48°/136° diagonal head drawings. The
  clothed body uses hand-authored oblique proportion cages on the authored
  front, side and rear part families. Opposite profile is a declared vector
  reflection, not a claim that a fourth source plate exists. Large 2D turns
  can still show a side-family handoff. Review across turn boundaries;
  this is not a textured 3D head or cloth simulation.
- Spoken mouth aperture tracks the existing manual/imported viseme lane;
  the supplied chart only has a static mouth. Close face, plant/lift,
  crouch/stand and turn examples are native animation; the proof has no
  external recording or generated VO. Fidelity at a neutral bind does
  not imply reference movement, because the supplied art has **no rig or
  action poses**.
- Use ordinary Manhwa V3.2 for jacket/vest, authorable wardrobe/pattern/parts,
  an explicitly tweaked neckline/blouse/brow, or age/art variants outside
  this source design. No hidden fallback painter is used by source mode.

Inspect an actual close view and one complete movement on the episode's
real terrain and pose sequence before promising “matches reference.”
