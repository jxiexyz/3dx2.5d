# Background extras in a 3D crowd

For optional [per-profile wardrobe and held/back gear](civilian_wardrobe.md), keep variations simple and the edition identity stable.

Use optional extras to suggest an active village, a peaceful public march, or residents quietly moving away from an unsettling event. Keep close acting, dialogue and important prop contacts on the ordinary illustrated cast. Reserve the sparse extras for the middle and far depth.

Extras sample the existing illustrated rig. The renderer places them at real world positions in an instanced sprite batch and adds small, ground-following contact shadows. Real walls and the cast can hide them. They have front/profile/rear art, seeded stature and clothes, and distance-driven gait phases. This is not full locomotion IK, crowd simulation, dialogue, or choreography for violence. No weapons or campaign marks are generated. The extras do not appear in water reflections or receive local flashlight light.

## Pick the illustrated family

New projects made with `init` set `project.json → crowd_art` to `kampung_riso`.
A previous project without that field keeps its original extras, even if its
featured cast already uses Riso. Add `"art": "kampung_riso"` to one group to try
it there, or set the project default to change all unpinned groups. Explicit
`"art": "legacy"` stays on the original atlas. No crowd is created or moved by
this choice.

Riso backgrounds use six stable profiles derived from the same two illustrated
families as the featured cast: deliberately varied face width and lids, body
build, complexion, short or long hair (including gray), muted plain clothes,
optional stock sash, and sandals. They use the existing front/profile/rear atlas
and retain the old group motion and world grounding. They are not six separately
drawn NPC bodies. One Riso pack in a world gets a 2× stamp for cleaner medium
distance edges; when combining packs they use the existing total atlas budget.
Use an ordinary named actor for closeups, dialogue or hero actions.

For Riso `looks`, use `hair` (`crop`, `short_part`, `short_wave`, or `long`),
`face_shape`, `shirt`, `bottom`, `shoe`, and `carry` to customize a seeded profile.
Use `art: legacy` for headwear, scarves/tied hair, outer layers, patterned
garments, shorts or skirts. The planner rejects unsupported Riso combinations
rather than silently repainting them incorrectly. Everyday carries and plain
peaceful signs keep their existing mount and separation rules in both families.

## Author groups

Select the Three.js renderer. Add `crowds` at the top level of `treatment.json`, alongside `shots` and `audio`. New groups do not change previous episodes unless authored. Each group belongs to one authored `world`, with time in **episode seconds**; changing camera angle does not reset their positions.

```json
{
  "crowds": [
    {
      "id": "near_the_hall",
      "world": "village_hall",
      "mode": "residents",
      "at": [
        -0.63,
        9.09
      ],
      "count": 29,
      "columns": 8,
      "spacing": [
        0.84,
        0.94
      ],
      "heading": 180,
      "look_at": [
        0.34,
        8.12
      ],
      "seed": 676,
      "variation": 0.93,
      "wardrobe": "earth",
      "art": "kampung_riso",
      "keep_clear": [
        "front_lane"
      ],
      "avoid": [
        {
          "at": [
            2.25,
            9.4
          ],
          "radius": 0.74
        }
      ]
    },
    {
      "id": "walking_together",
      "world": "village_square",
      "mode": "peaceful_march",
      "at": [
        0.85,
        12.27
      ],
      "count": 39,
      "columns": 8,
      "spacing": [
        0.8,
        0.93
      ],
      "heading": 180,
      "signs": 0.37,
      "travel": [
        {
          "t": 3.08,
          "offset": [
            0,
            0
          ]
        },
        {
          "t": 6.65,
          "offset": [
            0.14,
            -1.84
          ]
        }
      ]
    }
  ]
}
```

- `at`, `look_at`, `offset` and `spacing` use world meters. Spacing is side-to-side and row-to-row before seeded variation. Change the seed once for a new arrangement, not once per shot. Composing several small groups at different depths looks more like neighbors than a single rectangular block.
- `mode` is `residents`, `peaceful_march` or `disperse`. Only the peaceful scene uses `signs`, the fraction holding a small plain placard. `disperse` uses eased travel and an optional `spread` (up to 0.85) to separate people without charging, contact or panic. With a quiet group use `look_at` to give it a reason to face an entrance or speaker. Moving members face their direction of travel. Heading uses the ordinary KitKampung convention (+Z = 0°, +X = 90°). `wardrobe` can be `village`, `earth` or `muted` and still uses the shot palette.
- Up to 48 extras per group, 72 total per world. Travel starts at a zero offset, has strictly increasing episode times and stays at its ending position. Use spacing near 0.8–1.2 m for ordinary neighbors. Use a real route for the featured actor and protect it with `keep_clear`; `avoid` creates additional round clear zones.
- `plan` samples placement against real stairs, porches, known solids, terrain/water, group overlaps, protected routes and featured actor routes. This is a sampled guard, not a pathfinder or a general physics engine. Check the decoded coverage for silhouettes, occlusion, foot contact, and a clear main focus. `review` shows projected count and warns on unusually close extras; actual visible count may be lower behind other people or objects.

## Run the example

```sh
python main.py init --episode crowd_proof --renderer threejs
python -m examples.three_crowd_story --episode crowd_proof --art kampung_riso
python main.py plan --episode crowd_proof
python main.py review --episode crowd_proof
python main.py contact-sheet --episode crowd_proof
```

The first shot places villagers behind a featured resident at dusk. The second uses a different public space, with a peaceful march in daylight. The contact sheet is a still review, not a motion test. Choose `--art legacy`
for the older atlas; the example keeps the same featured cast and group
positions. Use the ordinary approval, native render and full-decode workflow
for a final export.
