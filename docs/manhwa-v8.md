# V8 source-backed character authoring

V8 remains available for existing cast and as an explicit illustration
selection. Newly initialized episodes now start with [Kampung Riso](kampung-riso.md).
V8's source art and renderer are unchanged; migrate existing cast only by
changing their authored selections and reviewing a side-by-side proof.

## Sources and view art

The author's V8 SVG contains front, right profile, back and a detailed frontal
bust for each original character. The supplied Python has the same ink and
color geometry as literal source strings; it is **not** a rig and is never
executed here. The companion PNG is visual evidence only (not shipped or read
at render time). The audited importer verifies both byte fingerprints and
every shared Python/SVG contour, and retains all eight authored vector
drawings with the original ink, even-odd holes and gradients. To reproduce the
ledger, use the same approved attachments:

```sh
python scripts/import_manhwa_v8.py ORIGINAL.py ORIGINAL.svg --out /tmp/v8.json
```

Runtime reads that numeric geometry with a bounded parser, never arbitrary
SVG/Python, linking, scene markup, image plates, or executable textures.
The additional 3/4 front and back pictures are nonlinear perspective cages of
their respective source drawings. Left profile reflects the supplied right
profile; it's not a separately inked left-side wardrobe. Large turns can
show a handoff between source contour families; this isn't a volumetric face
rig or frame-perfect interpolation of every angle.

Body poses retain real ground, exact leg and hand targets, supported furniture,
restraint against arbitrary head spin, and original interaction times.
The illustrations apply bend strips, per-part local vector clipping and separate
footwear/board masks. Look, gait, grip and foot anchoring remain the original
action solver. Damped long strands follow previous motion and world wind, with
a reduced bed response. This is authored 2D secondary motion, not cloth or
collision simulation; inspect hard crouch, recline and prop wedges instead of
assuming every camera angle has clean overlaps.

Close front shots can sample the separate source detail: lids/brows/lip geometry
and bounded eye movement, with high-detail facial state on the same actor. A
mouth shape comes from the existing authored/imported cue track; no dialogue is
generated, and timing-only examples don't prove phonetic sync. Wide and profile
use the appropriate full-body artwork (the source has no separate profile
portrait), so tiny eye details and some subtle visemes are not visible. In
deliberately close 3/4, side and rear, favor the original silhouette and ensure
your chosen expression still reads. Added V8 mood keys accept `happy`, `sad`,
`angry`, `confused`, `frightened`, `shocked`, and `crying` in addition to the
existing moods. They interpolate into restrained brow/lid/mouth poses; crying
does not emit physical tears. Keep externally recorded dialogue in the standard
speech workflow.

## Make a new person, not just a renamed model

Pick a source form (Rana's curtain fringe or Ika's long, loose waves), a measured
height, shoulder/build width, stage, face profile and palette. Stage, age
proportions, head size and outline width vary without swapping out the ink.
The default fair bases/shadows are Rana `#FFF1E9/#F1D2C8` and Ika
`#FFF5EF/#F4D8D1`; choose a character's skin independently and preserve contrast
under the actual scene light. Design clothing colors independently, or use the
small sleeve-volume and trousers-leg contour adjustment (no new garment mesh).
The V8 preset supports collars, cuffs, trousers and original shoes. Do not call
a painted pair of trousers a skirt or hide unsupported art behind an automatic
old-rig fallback; an uncut new garment, a third hairstyle topology, or an
additional asymmetric angle needs original vector authoring plus measurements.

Use the existing person blueprint schema, with illustrated overlays in
`cast.json` when desired. V8 uses two source fits, not unlimited unique
hand-drawn designs for every occupation/age. The existing costume layers are
not an automatic fit over new V8 faces/bodies: use visible, measured accessories
or add compatible V8 geometry and test all views. Independent editable
`illustration.palette` roles: `skin_base`, `skin_shadow`, `shirt_base`,
`shirt_shadow`, `hair`, `eyes` (visible close artwork), `pants`, `shoe`.
Palette is independent of the P29 environment preset. Use accessories' own
colors in the ordinary authored parts. `sleeve_volume`, `trouser_width`,
`loose_length` are modest geometry adjustments on the neutral and light-motion
cage, not clothing physics. `head_size`, `frame`, and `hair_motion` are the
existing supported fit controls.

```json
{
  "version": "manhwa_v8",
  "model": "ika",
  "frame": "slender",
  "head_size": 1.02,
  "hair_motion": 0.77,
  "sleeve_volume": 1.04,
  "trouser_width": 0.96,
  "palette": {
    "skin_base": "#CF9E84",
    "skin_shadow": "#A97562",
    "shirt_base": "#A8828E",
    "shirt_shadow": "#765D6B",
    "pants": "#28373C"
  }
}
```

```sh
python main.py init --episode v8_proof --renderer threejs
python -m examples.manhwa_v8_study --episode v8_proof
python main.py plan --episode v8_proof
python main.py review --episode v8_proof
python main.py contact-sheet --episode v8_proof --proof
python main.py contact-sheet --episode v8_proof --proof --verify
python main.py design --episode v8_proof --character ika
```

Before finishing a film, use normal approval and video decode. Test the actual
rig at screen scale with a planted foot and a visible heel release, untroubled
wide, face close to camera, turn, crouch, bench/bed set, and a carry or authored
handle where supported. Confirm actor/environment depth, foreground occlusion,
caption safety, and source color within practical lighting. Separate what was
watched in a specific motion from structural runtime tests of action names.

### Compatibility matrix

| Area | Evaluation |
|---|---|
| Exact source rest | Match the two original front/right/back vector artworks with the production pose, at matching physical height/floor and neutral light. Compare silhouette as well as shared color. |
| Additional facing | Separate source-derived front/rear 3/4, true back, mirrored left, existing gaze/turn. The drawing families still differ at large angle boundaries. |
| Physical solver | All 24 action names use original support/pose targets; joint tests sample the same feet and wrists, not art quality for all possible motions. |
| Actual motion evidence | Short clips show selected walk/carry, run, crouch/rise, seated movement and stand, front close speaking cues and windy turn. Audio not generated. |
| Specialized contact | Existing door, carry, route, IK and support mechanisms remain the production source. Test the intended exact camera/pose when touching articulated object surfaces; there is no automatic self/world collision or physically rigged fingers. |
| Fresh designs | New starter and NPC-authoring routes choose V8; handmade cast can explicitly set `illustration.version`. Prior episodes retain version, palette and geography. |
