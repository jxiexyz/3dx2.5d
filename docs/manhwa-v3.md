# Manhwa V3.2: art-directed human illustration

Use `manhwa_v3` for art-directed variants; see [Manhwa V3 Source](manhwa-source.md) for the full-body stock port of the reference. This earlier mode adapts the supplied V3 human designs,
not the cloth/silhouette ghost rig and not a rendered PNG. Previously saved records
with `organic_v2` or no illustration version continue to use their existing art and
kinematics; old exports are not migrated.

```bash
python main.py init --episode manhwa_sample --renderer threejs
python -m examples.manhwa_study --episode manhwa_sample
python main.py plan --episode manhwa_sample
python main.py review --episode manhwa_sample
python main.py stills --episode manhwa_sample --native
python main.py design --episode manhwa_sample --character ika --compare
```

You can declare the style explicitly on a human cast or NPC blueprint entry:

```json
{"version":"manhwa_v3","model":"ika","frame":"slender","head_size":1.0,"hair_motion":1.0}
```

For new compatible blueprints, `python main.py npc --episode MY_EPISODE --modern --apply`
appends the applicable full-body source or art-directed V3 cast IDs. Existing explicit style fields win, and the NPC command never
rewrites an existing cast ID. Without `--modern`, older blueprint defaults are
unchanged. `main.py init` leaves the actor roster empty and does not change any global
renderer defaults.

- The **Rana** drawing family uses the short comma-fringe art. Choose `hair: short_part`
  for the closest reference look. The compatible short tags share that same drawn
  haircut, not three newly drawn hairstyles.
- The **Ika** family uses `hair: long`: two loose waves that sit in front of the shoulders
  plus a separately drawn curtain behind them. This is not a ponytail. Choose a new
  episode ID, name, size, body frame, skin, fabric colours, and acting. These template
  names describe drawings, not rules about a person's gender or age.
  Ika's default arched brow uses a tapered silhouette and a few directional hairs
  in close views. Set the existing `brow_shape: straight` on a cast or NPC to
  flatten the curve and omit those hair marks. Both respond to acting; neither
  is attached to the eyelash/eye. Rear views do not show facial features.
- The stock short-sleeve torso is retargeted from the source outline, collar and folds.
  Pants, cuffs, shoes, gesture hands and foot supports reuse the articulated rig to
  keep contacts. Existing outer wardrobe and accessory overlay system remains separate;
  an opaque jacket/vest uses the supported articulated garment instead of forcing the
  reference shirt through it. New complex hair or clothing needs actual authoring.
  Use explicit V2 for an old scarf, tied hair or other required design not supported here.
  The adult Ika stock blouse has a slight fitted silhouette and a restrained fold
  in the fabric in front, diagonal and side views. It stays covered; it does not
  change body or limb joints. Use `illustration.shirt_fit: straight` for the
  former unshaped drape. This override belongs to the adult Ika drawing family
  only, not to every woman or to any teen/child character.
- V3 air response is restrained and scalable with `hair_motion` from 0 to 1.2. The
  fixed-root front-left/front-right/far waves sample older movement/turn and the same
  authored Three.js weather wind field; deterministic in episode time and without
  camera shake. It is not cloth collision simulation; review long hair at extreme
  bed, collar, hand and foreground-prop overlaps.

## Visual and motion architecture

`kampung/character_assets/manhwa_v3.json` contains flattened, reviewed vector commands,
original gradient stops and the supplied SVG SHA-256. The exact front, right profile
and rear source contours were read from the provided SVG without executing the
attached Python. The reference has no diagonal drawings or skeleton. The new 48°
and 136° jaw/skull/front-and-back-hair/ear/eye placements are separately authored
geometry. Continuous curve correspondence and a single signed outline contour for Ika’s complex hair topology produce a **single matte** as the camera
or torso rotates; no crossfading plates or claiming a rotated flat front is a
three-quarter drawing. Opposite-side intermediate geometry is mirrored with continuous
front/rear boundary mapping; that side is not a second independently drawn asymmetry
reference. The illustration is still 2D in Three.js, with the same metric part depth
and occlusion, not a 3D head model. Avoid extreme overhead/upward beauty close-ups
without reviewing the ear, jaw and neck overlap.

The expressive layer preserves skin curves, eyelids, lip shape, brow, iris, highlight
and pupil positioning at close scale. A wide frame gradually suppresses tiny glints
and thin interior decoration as projected face height drops; the silhouette, source
face geometry and acting track do not switch to a different asset. A blink compresses
eye shapes and closes the line. A speaking mouth follows the existing authored
viseme/externally supplied dialogue timing. The demonstration is silent; it does not
generate voice, infer speech or claim phoneme recognition. The original caption,
exposure and lens-focus systems are still independent.

| Animation scope | Reuse and evidence |
| --- | --- |
| Idle, walk, run, look, call, point, hold, turn | Shared terrain IK/pose and existing hand contacts; tested all in rig/draw, with native motion proof of walk, run, turn, hold/carry, and a captioned face. |
| Sit-down, seated, stand-up | Existing support pose and transition; fixture includes actual seated frame. |
| Bed-sit, lie-down, sleep, wake, get-up | Existing named bed support, reuse joint/contact pipeline. Test diagnostic pose sampling; not every bed/camera/hair overlap is art-certified. |
| Ready, crouch down/hold/up, reach low/hold, straighten, startle | Existing hard/soft pose transitions; fixture shows actual crouch; samples guard skin/cloth over joint path, not a new rig. |
| Ghost haunt | Not a human motion and unchanged. |

The 3.1 correction keeps cheek pigments and mouth paint within the animated
skin shape and refines the jaw path across yaws. Plans/review evidence for
previous V3 pictures should be regenerated; V2 and unversioned source hashes
do not change. Version 3.2 also restores the short reference neck between the
existing animated head and the actual shirt collar. It uses the supplied skin
contour with softer cel shadow, connected to the head and torso independently
without moving any skeletal joint. Long hair can naturally cover the nape.
Inspect unusual jacket collars and strongly reclined or extreme lens angles
with native footage rather than assuming the stock close-up proof covers them.

The five-angle design screen and matched V2/V3 comparison are diagnostics,
not a film approval. Always inspect a native full/medium/close comparison, one actual
moving/turning passage, and local imported lip timing for important dialogue. P24 DOF
can be enabled as usual; focus the real actor head when the eyes/voice matter.
