# Contextual set dressing without clutter

Start with place and activity, not the count of objects. Pick 2–4 grounded details that answer what a room is for or what grows/falls there. A handled prop, seat, moving object or story clue stays in `objects` with an ID, support and blocking. Dressing supplies atmosphere and layers, not interactivity.

| Context | Options | Examples |
|---|---|---|
| `room` | `living`, `work`, or `sleep`; choose finish | Simple living room: mat, basket, cloth hanger. Working room: useful shelf, not random display. A refined room can use bound mat, paneled storage and a small frame. |
| `porch` | `use:"entry"`; choose finish | Water jar and woven tray; plant and tray; glazed planter and screen. Keep the full stair/door approach clear. |
| `forest` | `bamboo`, `humid`, or `dry` | Bamboo litter/fern/mossy stone, damp forest log and fern, or dry litter and uncoated stone. Keep these off the path and out of the rice plot. |

`modest`, `ordinary` and `refined` describe material and finish, **not** wealth, cleanliness or moral character. Any household may have mats, baskets, heirlooms or good care. Do not infer class from text, face, region or clothing.

## Author once per world

Add a `dressing` section to the world, not each shot. The sample world already contains the `rumah_papan` stilt house and trees near the forest anchor. Room and porch share the house but use different support/clearance rules.

```json
{
  "dressing": [
    {
      "id": "ruang_tamu",
      "context": "room",
      "building": "rumah_papan",
      "use": "living",
      "finish": "modest",
      "reason": "Orang duduk di tikar; kain dan barang sehari-hari tetap di tepi."
    },
    {
      "id": "di_ambang",
      "context": "porch",
      "building": "rumah_papan",
      "use": "entry",
      "finish": "ordinary",
      "reason": "Teras habis disapu, pot dan tampah dikembalikan ke sisi.",
      "items": [
        {"kind": "porch_plant", "offset": [0.08, 0]},
        {"kind": "reed_tray"}
      ]
    },
    {
      "id": "tepi_bambu",
      "context": "forest",
      "habitat": "bamboo",
      "at": [0.18, 8.18],
      "yaw": 0,
      "reason": "Ferns and damp stones sit beside the path under the shelter of the bamboo."
    }
  ]
}
```

This is a fragment. `configs/dressing-presets.json` lists combinations that render. If `items` is omitted, use its contextual preset. If supplied, it **replaces**, not extends, that list. Choose 2–4 unique appropriate kinds. Geometry for shelves/chests, cloth, weave, plants, stone, logs and litter is native; it follows the shot palette without replacing light or cast colors. No external image/video textures are needed.

- Room: `woven_mat`, `bound_mat`, `reed_basket`, `low_shelf`, `paneled_chest`, `cloth_peg`, `vessel_shelf`, `glazed_shelf`, `picture_rail`.
- Porch: `water_jar`, `reed_tray`, `porch_plant`, `glazed_planter`, `slat_screen`.
- Forest: read the compatible habitats in `kampung/dressing.py` (`FOREST`); a forest object is not furniture.
- `offset:[x,z]` is a local meter adjustment from the selected slot. House offsets follow the building yaw; forest offsets follow group yaw. Wall-mounted pieces move horizontally along the wall, never detach. Use at most one room and one porch group per house. Forest groups need real nearby trees/bamboo.
- A preset may not fit a small room or short porch. Choose fewer compatible items or reblock, not scenery penetrating the structure. A generic `house` is only an exterior facade; use a true support such as `stilt_house` for interior layouts.
- A named clue, touched object, or pointing target should be an authored object with IDs and the appropriate parts. Dressing does not add pose targets, lights, interaction, or simulation.

`plan` checks context, support, dimensions, walls/doorways, overlaps, travel and camera clearance. This is conservative geometry, not a full collision mesh. `review` records IDs, world positions, purpose and author intent; foreground/caption warnings are signals for playback, not artistic verdicts. Interior pieces seen from outside use a real opening and do not shine through the back wall. Use stills/proxy to check grounding, continuity, stairs, feet, faces and captions. Editing world dressing invalidates the plan. Omitting it leaves old appearance unchanged.

```sh
python main.py init --episode konteks
python -m examples.dressing_story --episode konteks
python main.py plan --episode konteks
python main.py review --episode konteks
python main.py stills --episode konteks
python main.py render --episode konteks --proxy
python main.py approve --episode konteks --by "Actual reviewer" --note "Checked set details, walking routes and captions in the proxy."
python main.py render --episode konteks
python main.py validate --episode konteks --decode
```

For a control, start a separate episode and use `--baseline`; shots, timing and framing match without the dressing pass. The author covers porch, three room options and bamboo forest; tests cover other habitats. The kit does not decorate every corner just because dialogue names a house.
