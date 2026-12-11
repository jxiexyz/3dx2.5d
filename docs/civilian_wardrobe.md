# Civilian wardrobe and carried items

Choose day-to-day clothes and small belongings based on the character’s work, surroundings and reason for traveling. Make one or two strong visual choices, not a costume for the whole crowd. All pieces are opt-in. A state of dress or a genre is not evidence of historical accuracy: any later historical script needs its own research and reviewed references.

## Featured characters

Add `wardrobe` on an illustrated character in `cast.json`, or in a person’s NPC blueprint. Base `shirt`, `bottom`, `garment`, `hair` and the existing per-view costume overlays still work. Match colors across front, profile and rear. An outer `jacket` has longer sleeves and a separate hem and lining; `vest` keeps the shirt sleeves; `apron` has an actual front panel and tie. Headwear is a `cap`, `brim_hat` or `headwrap`, drawn by the same head pose model in all four art views.

```json
{
  "wardrobe": {
    "outer": {
      "kind": "jacket",
      "color": "#436866",
      "trim": "#9e8d68"
    },
    "headwear": {
      "kind": "brim_hat",
      "color": "#9e7a51",
      "trim": "#604f47"
    }
  }
}
```

For an outfit beyond those shapes, use per-view `cast.parts` for small painted details anchored to the head, torso or hip. Start with one piece, vary shape deliberately between views, keep its seam and color stable. Drawings that change fundamental limbs, silhouettes beyond these layers, cloth that drapes, or new head silhouettes need new renderer art; an arbitrary outfit name is not an asset.

## Carry everyday objects

Add `carry_items` beside `shots` in the Three.js `treatment.json`. Each record assigns one identity, owner and physical mount for the whole episode. A named object stays with that actor across a walk, cuts, and world changes while they are staged. Drop/handoff actions still use the existing world object and grip track instead; never use both for the same item/hand. Carry is for upright poses, and the existing first-person prop system handles the observer’s hands separately.

```json
{
  "carry_items": [
    {
      "id": "market_pack",
      "owner": "raka",
      "kind": "backpack",
      "mount": "back",
      "size": [
        0.33,
        0.17,
        0.38
      ],
      "color": "#956348",
      "trim": "#59463f"
    },
    {
      "id": "market_basket",
      "owner": "nia",
      "kind": "basket",
      "mount": "right_hand",
      "color": "#b18f5e"
    }
  ]
}
```

- `size` is `[width, depth, height]` in world meters. Supported mounts are `back`, `torso`, `left_hand`, `right_hand`. `backpack` fits the back, `bundle` fits back/torso or a hand, and `tote`, `basket`, `bottle` and `parcel` fit one hand. There is no two-handed grip, rigid-body sim, cloth physics, or automatic hand-off. Keep props human-sized and their handles near the wrist. The renderer draws real geometry that is depth-tested by the same scene; it does not simulate intersections with every wall or rewrap a strap during a wardrobe change.
- For a new geometry, choose `kind:"custom"`, provide `size` and up to seven named box `parts`. Each `bounds` has two ordered normalized XYZ corners measured from the mount, multiplied by width, height and depth respectively. One box must touch the mount; put the grip around zero and hang the thing beneath it (negative Y) for a hand. Use `color` per part if needed. `examples/three_civilian_wardrobe.py → custom_parcel()` contains a small original example: folded paper, two handle uprights, and cross grip. More detailed curved or mechanical geometry needs a new builder.

## Give extras stable variation

In an existing [crowd group](crowd.md), add up to six `looks`. A seeded profile is selected for each extra; a profile stays with that individual across cuts. An entry may change `hair`, `garment`, `shirt`, `bottom`, `shoe`, `pattern`, `face_shape`, `wardrobe`, and assign one `carry` spec (same kind, mount, size, parts and colors; no `id` or `owner`). For Riso-specific limits and how to pin the original wardrobe art, see [the atlas family guide](crowd.md#pick-the-illustrated-family). Missing slots use the stock assortment; repeat a profile in several slots to make it more common. Up to three distinct look packs per world share the same atlas budget.

Extras are lightweight articulated 2D animations with projected gear baked on their current pose. They are behind real foreground geometry but are not separate independently colliding prop meshes. Handheld piles and signs must go in separate groups; backpacks can coexist with peaceful signs where appropriate. Reserve any person who prominently displays, puts down or hands off an item for the featured cast.

## Render the example

```sh
python main.py init --episode market_carry
python -m examples.three_civilian_wardrobe --episode market_carry
python main.py plan --episode market_carry
python main.py review --episode market_carry
python main.py render --proxy --episode market_carry
```

The example shows two people walking with an individual jacket/hat, apron/headwrap, backpack, one custom paper parcel, a basket, and a mixed group farther back. It is a neutral scene, not a reenactment. Inspect front/profile/reverse views, keep an eye on the handheld contact, and compare against official costume references separately when needed.
