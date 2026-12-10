# Rimba style: daylight and night in a timber village

Choose `rimba_night` or `rimba_day` in project or shot. These do not replace Magrib or Late Dusk. Both use the same metric world; change palette when story time changes. There is no automatic title, logo, source video/audio, or TTS.

- **Night:** navy to blue-gray sky, world-oriented moon and soft halo, dark but colorful forest, amber local lamp rather than a full orange grade. No digital grain or matte. The moon's yaw/elevation is not tied to the crop. Daytime practical fixtures may remain visible without glow.
- **Day:** clearer blue-gray sky, ocher yard and brighter olive/green canopy. It is not merely night exposure lifted. Light fixtures, wood, openings and vegetation keep their positions.
- **Forest:** varied rounded leaf clusters, localized small accents, reduced contrast with distance and rooted trunks. Wind bends upper growth, not the camera. A subtle distant haze does not rescale actors or props.
- **Cast:** readable face lines, clothing colored separately from background, head/elbow gestures and optional local dots/parts. Do not copy a reference costume; local lamp does not turn the actor into a black silhouette. Existing motion presets still work.
- **Stilt house:** `stilt_house` gives deck, posts, undercroft, rail/steps, roof, walls and a defined door. Inside has floor, ceiling and corners. Outdoors remains behind wall geometry.
- **Camera/edit:** orient with a wide when geography matters, then use a genuinely different stair or porch angle. OTS/reverse/close should convey information. Move eye/look selectively; dialogue can stay locked. No forced pan, shake, or roll.
- **Captions:** small bright captions, subdued inactive words when timed, and optional speaker labels from data. Clean SRT remains available. Do not copy source labels.

    {
      "id": "rumah_papan",
      "kind": "stilt_house",
      "at": [0.72, 14.0],
      "dimensions": [4.34, 3.70, 2.36],
      "yaw": 0,
      "elevation": 0.99,
      "porch": 0.92,
      "stairs": {"width": 1.19, "run": 1.92, "steps": 6}
    }

Dimensions are width/depth/wall height in meters; elevation is floor height and porch projects forward. At yaw zero stairs/door face lower z. Here each step rises .165m on a .32m tread. `plan` rejects implausible steps; checks share building position and rotation.

    {
      "id": "pelita_teras",
      "kind": "practical",
      "at": [1.91, 11.80],
      "height": 1.21,
      "intensity": 0.81,
      "radius": 2.25
    }

Height is relative to support, intensity 0–1 and radius meters for illustrative glow. Optional `world.atmosphere`: mist 0–1, moon_yaw −180…180°, moon_elevation 3…55°, moon_strength 0–1. House geometry works in legacy palettes; specific lamp/atmosphere presentation requires Rimba.

For footing, add `contact:terrain` and `step_m` (e.g. .318 near this tread) to the actor. Walking plants one foot on real ground/steps while the other swings; hips use a smooth ground height. Mark the approach, tread centers, porch and door. At a stop use idle/look or a motivated gesture and match the next shot's world position. Review flags side/back wall crossings. Check actual stair dimensions, rails, two-cast overlap, foot phase at cuts and floor readability; this is not full limb collision.

    python main.py init --episode pelita
    python -m examples.rimba_story --episode pelita
    python main.py plan --episode pelita
    python main.py review --episode pelita
    python main.py stills --episode pelita
    python main.py render --episode pelita --proxy

After watching, approve, render and `validate --decode`. Use `--baseline-palette` on a **separate blank episode** for the same set/blocking with a legacy palette. Existing projects are not rewritten. Stock stilt has one door; [bilik](rumah-bilik.md) supports authored windows. These are 2.5D rooms and lights, not ray tracing, shadow maps, arbitrary apertures, or cloth simulation. Reference software, automatic phoneme alignment and a universal animal/monster rig are not promised. The director decides staging, timing and visual match.
