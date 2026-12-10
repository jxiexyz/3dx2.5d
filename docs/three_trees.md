# Old trees with brown wood

Add `old_growth` to a `kind: tree` object in a Hybrid Three.js episode.
It is an **optional** complement to the kit's established green tree and
bamboo. Show the old fork, bark or rooted slope when the scene benefits,
not every tree in every world. Use normal trees to build a distant canopy
and keep the engineered volume for a few readable nearer landmarks.

```json
{
  "id": "nangka_tua", "kind": "tree", "at": [-1.88, 5.42],
  "height": 7.8, "spread": 4.85, "seed": 191,
  "old_growth": {
    "diameter": 1.12, "root_reach": 1.1, "branch_scale": 1.2,
    "crown": "sparse", "bark": "#896048"
  }
}
```

- **Structure.** Metres, not pixels: `height` and `spread` are the normal
  tree controls, `diameter` is the width of the trunk (about 6.5–24.5% of
  height), `root_reach` the nominal exposed spread beyond its base, and
  `branch_scale` a multiplier for branch reach. An old-growth tree needs
  height of at least four metres. Wood has a volume, a tapered fork and
  broad painted facets, rather than texture noise or a stack of dry cards.
- **Color and crown.** `bark` selects brown wood within the authored
  day/night treatment; ordinary `stem_color` remains a fallback. Choose
  `sparse` to show gaps and branches, `full` for more foliage, or `bare`
  when leaf loss belongs to the story or season. Ordinary `leaf_color`
  is separate: keep it green or choose a sober dry leaf color for this
  one tree. `seed` keeps layout stable at each angle and across frames.
  The example species names describe the film's intended world; the kit
  does not attempt botanical identification.
- **Planting.** Choose dry ground off the route, stair, paddy, sealed asphalt
  or flooded bed. The trunk samples actual support; exposed roots sample
  the same grade and stop before those boundaries. A root may shorten on
  the path side. The branch geometry can occlude an actor naturally; the
  kit does not solve general branch collisions with walls, roofs, other
  trees or walking actors. Leave air around the crown near buildings
  and check actual alternate angles. No automatic uprooting, terrain
  deformation or tree physics.
- **Weather.** Default trees and old trees use the same authored wind clock.
  Old wood limits sway to the upper branches and crown. The named root mesh
  remains still. If no wind is authored, do not pretend that still branches
  moved. A scene has a maximum of 16 authored old-growth trees; ordinary
  trees remain cheap for background use.
- **Compatibility.** `old_growth` is only available in Hybrid. Existing
  trees and the default legacy renderer need no migration. New projects
  without this option do not adopt thicker trunks automatically.

```sh
python main.py init --episode pohon_tua
python -m examples.three_old_tree_story --episode pohon_tua
python main.py plan --episode pohon_tua
python main.py review --episode pohon_tua
python main.py render --episode pohon_tua --proxy
```

The sample uses a village approach, then a hillside with actual uneven
footing; existing green trees remain alongside one brown focal tree in
each. For a matched comparison use another episode and add `--regular`,
which keeps the lens, marks and timing but selects regular trees for those
same positions. Watch the feet and grounded roots, branch gap, backdrop
contrast, foliage motion and house clearance before final render.
