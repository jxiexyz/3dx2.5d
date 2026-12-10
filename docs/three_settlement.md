# Show a hamlet when the story calls it a hamlet

Check both directions of the village lane with [explicit road continuations and joins](three_routes.md).

A lone silhouette of a house can be the right frame for a remote
paddy or a deliberate isolation beat. A shot introducing an inhabited
hamlet should instead let the viewer find different roofs, routes and
distance before meeting the protagonist. This is an optional Hybrid
recipe, not a population generator and not a requirement on close-ups.

For a picture that introduces a kampung rather than an isolated home,
follow [the village-reveal proof and approval check](village_reveal.md).

## Place paths before houses

- Sketch the through-lane and entry/exit. Keep one full hero building
  where the script needs doors, inhabitants or an interior. Roofs or
  porch corners farther back can suggest the rest without reproducing
  the hero building.
- Add a few lightweight `neighbor_house` objects by hand. Vary the
  spacing, yaw, sizes and roof shape naturally, not evenly at a radius.
  Place them on real dry pads, following road and contour, before
  designing camera shots. Keep dry gaps, stairs and the main walkway
  clear. Let a tree break part of one roof silhouette, not hide every
  roof. Use small intentional highlights rather than uniformly luminous
  windows. Nothing adds a building automatically.

```json
{
  "id": "rumah_sela", "kind": "neighbor_house", "at": [-4.79, 7.83],
  "dimensions": [3.02, 2.83, 2.14], "yaw": 12,
  "wall": "#a8896a", "roof": "#69656a",
  "neighbor": {
    "roof_shape": "hip", "roof_rise": 0.6, "porch": 0.49,
    "plinth": 0.17, "side_window": true, "porch_light": 0.32
  }
}
```

Metres: dimensions are width, depth and wall height. `roof_shape` may
be `gable`, `hip` or `shed`; `roof_rise` adjusts the cap independently.
Choose zero porch for a compact edge. `plinth` raises the shell above
sampled ground; supporting faces and any porch posts track the hillside
below. The shell rejects water/paddy, walking/roof encroachment on a path,
overlap with a listed building, or a platform too steep for this simple
support. It does not excavate a terrace. `porch_light` is intensity from
a small physical porch fixture and is active only in night palettes,
not all day and not at every house. Keep it at zero if unmotivated.

The result is an **opaque exterior**, not an inhabitable hero interior.
Have actors stay on the street, or author a real timber/bilik house and
hinges when people enter. This recipe does not simulate zoning, roof
weathering, automatic streets, house interiors or general aerial collision.
It supports at most 24 such shells in a playable world.

## Discuss what the shot establishes

Author a semantic setting only when useful, in the world's existing
`setting`, alongside `context`, `landmark` and `cues`:

```json
"settlement": {
  "intent": "hamlet",
  "homes": ["rumah_papan", "rumah_sela", "rumah_ujung_gang"],
  "why": "The lane connects a few occupied houses, with air between the roofs."
}
```

Use `isolated` for intentional single-home geography. Mark
`"settlement_view": true` only on a shot that depicts that geography.
The ordinary review command identifies sufficiently large in-frame
candidate anchors for that one shot. It warns if a hamlet-marked view
has fewer than two candidate homes, and has no count rule for isolated
views or unmarked shots. There is no universal scene house count; the
specific frame determines the candidates. This is not a visibility or
content-recognition proof: check the decoded image for hidden roofs,
layers, scale, screen direction and real doors.

```sh
python main.py init --episode dusun_tiga
python -m examples.three_hamlet_story --episode dusun_tiga
python main.py plan --episode dusun_tiga
python main.py review --episode dusun_tiga
python main.py render --episode dusun_tiga --proxy
```

Use a separate episode and `--isolated` to compare the same camera,
path, old tree, central house and character, with neighbors deliberately
absent. The built example uses an establishing shot and a reverse
through the same street, not a new background behind the actor. Render
native only after judging the actual proxy and record the real reviewer.
