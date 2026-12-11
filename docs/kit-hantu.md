# Apparition design: face, silhouette, and motion

Ghosts are episode cast, never automatic. Let silhouette and direction read at distance; show a face only when it changes the scene. Lids, sockets, jaw planes, and masking carry the expression. Optional eye or cloth color is not emitted light. No automatic blood, flash, noise, or voice.

## Build a cast member without changing the renderer

    python3 main.py init --episode penjaga_sumur
    cp templates/ghost.example.json episodes/penjaga_sumur/ghost.json
    python3 main.py ghost --episode penjaga_sumur --palette rimba_night
    python3 main.py ghost --episode penjaga_sumur --palette rimba_night --apply
    python3 main.py design --episode penjaga_sumur --character penjaga_sumur --palette rimba_day

Edit the blueprint first. Without `--apply`, `ghost` checks it then writes a fragment and sheets to `build/ghost/`. Apply adds new IDs only, never replaces cast. For revision, compare a new fragment and explicitly edit its cast record, then re-plan. Render settings come from imported cast, not an unimported blueprint. `design` uses four views and four expressions in the real renderer. Inspect in the intended palette.

| Blueprint controls | Rendered effect |
|---|---|
| `role,name,id` | Written intent for direction and an ID for the shot. Names/roles are not burned automatically. |
| `preset` | `pocong` wraps cloth around joined feet and a head knot. `rambut_panjang` uses hair covering the cheeks, cloth-linked arms, and a moving hem. |
| `height,build` | 1.05–2.10 m and relative width .70–1.20; base height excludes lift. Compare in the same metric setup. |
| `face.eyes` | `sunken` dull iris in a socket, `milky` pupil-less, or `veiled` dim under a lid. |
| `face.brows/jaw/mouth` | `level/pinched/absent`, `oval/angular/long`, `sealed/hollow/downturned`. Subtle expression, not lip sync. Profile retains a credible chin and one face plane. |
| `face.cover,hollows` | `open/half/narrow`, socket contrast .20–.85. Coverage can leave one eye; it intentionally limits legibility. |
| `colors` | RGB hex: `skin` face, `shirt` main cloth, `bottom` shadow cloth, `hair_color` hair/edge, `accent` visible eyes. Test restrained colors in daylight and night. |
| `motion,lift_m` | `still` holds XZ with no lift; `hop` only on wrapped form, .08–.23 m peak; `drift` only on long cloth, .10–.42 m base clearance with subtle breathing. |

Blueprint: `schemas/ghost.schema.json`; compiled cast: `rig:"apparition"` in `schemas/cast.schema.json`. Do not infer these values from gender, human NPC type or camera selection.

## Stage in the world

`heading` remains a world-body direction in front/rear/profile; `face` stays a consistent initial hint, not a head flip. Stage camera angles around the rig. Use `idle/look` at rest, `haunt` in travel and `still/sorrow/menace/hushed` where faces are shown. Allow ≥.32s between expression keys.

    {
      "id": "penunggu_balok",
      "heading": 170,
      "path": [
        {"t": 0, "at": [0.18, 10.90]},
        {"t": 0.45, "at": [0.18, 10.90]},
        {"t": 1.00, "at": [0.20, 10.55], "ease": "smooth"},
        {"t": 1.60, "at": [0.20, 10.55]}
      ],
      "acting": [
        {"t": 0, "act": "idle", "face": "front", "expression": "still"},
        {"t": 0.45, "act": "haunt", "face": "front", "expression": "menace"},
        {"t": 1.05, "act": "idle", "face": "front", "expression": "menace"}
      ]
    }

- **Hop:** one smooth travel segment on level ground; .30–.76s, .065–.56m, ≤1.15m/s. Hold .24s before the first takeoff, .26s after landing and .34s between hops. Do not use human stepping or force stairs.
- **Drift:** same metric path, smooth, at least .24s per move, ≤.72m/s. A small ground shadow suggests clearance; fabric stays attached to the form. Use stillness when appropriate.
- **Reveal:** orient in a wide/medium before a meaningful close, use occlusion and shadows instead of glowing eyes, shake or red saturation, and give the reveal a reaction or a return to geography. Inspect front, one visible eye in profile, face-free rear, takeoff, landing and decoded motion.

Manual view, `direction` and optical zoom head/chest use actual apparition anchors. A world-layered body can pass behind props/doors. This 2.5D rig has four view families with discrete changes and two forms; no free 3D head, cloth physics, human walk, ghost lip sync or ghost-eye POV. Existing non-ghost scenes remain unchanged; VO remains an external file.

    python3 main.py init --episode batas_pelita
    python3 -m examples.ghost_story --episode batas_pelita
    python3 main.py npc --episode batas_pelita --apply
    python3 main.py ghost --episode batas_pelita --apply
    python3 main.py plan --episode batas_pelita
    python3 main.py review --episode batas_pelita
    python3 main.py render --episode batas_pelita --proxy

*Batas Pelita* is an original silent example, not a required story structure. Review day/night sheets without changing scene palette, then approve/render/validate the 1080×1920 master. In gated production use [partial-before-climax staging](hantu-samar-dan-reveal.md); a blueprint does not authorize an early full reveal.

For regional research, new reusable definitions, optional detached-head parts and native proof, see [Ghost discovery, research and expansion](ghost-library.md). Existing blueprints still work.
