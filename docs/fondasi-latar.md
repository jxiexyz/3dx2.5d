# Readable settings: geography before detail

The viewer should read the place, key object and walkable route in a wide shot. Do not add detail just to fill the frame. Build a new world for a new story; the kit does not select scenery from dialogue and does not require the sample mountain or house.

1. **Map the action.** Write the spatial relationship in one line: “The ridge path rises to a marker and ends at the drop” or “The garden path turns toward the stair; the same door is visible inside.” Work in world `[x,z]` meters. Build paths, steps, surfaces and openings before decor.
2. **One landmark and up to three attention cues.** Choose a ridge silhouette, bilik roof, bend in the paddy path or old tree. A marker plus rope may define a slope; steps plus a lamp may define a door. Use clues the story needs, not a quota. Keep them grounded, out of the route, and visible in the shot that relies on them. Three refers to attention references, not the world's total object count.
3. **Depth before texture.** Give foreground something that can partly occlude the frame, the midground a form supporting action, and distance simpler, lower-contrast shapes. Do not give all layers equal color, scale and crispness. Ridges and outcrops share the same projection across cuts. Add mist, glow or fill only for a reason.
4. **Two angles as evidence.** Use a wide that orients and a nearer/reverse shot. Preserve world ID and entry/exit geography. Use `focus` or screenplay evidence for a clue a beat needs: `cues` alone does not prove it. For a house, follow outside → stairs → threshold → interior. For a slope, check feet and the edge of the usable path.

## Rendered fields

Add the location to `worlds.json`, not to a shot:

```json
{
  "id": "jalur_tua",
  "setting": {
    "context": "mountain",
    "landmark": "punggungan",
    "cues": ["batu_patok"],
    "route": ["jalur_naik"],
    "ridges": [{
      "id": "punggungan",
      "crest": [[-36, 1.5, 48], [-14, 7, 51], [-2, 12, 58],
                [10, 8, 65], [36, 1.3, 75]]
    }],
    "shelf": {
      "outline": [[-7,-3],[6,-3],[6,9],[2.4,16],[-7,16]],
      "drop": 8,
      "skirt": 3.5
    }
  },
  "paths": [{
    "id": "jalur_naik", "points": [[-0.2,0],[0.0,4],[0.6,9],[0.4,12]],
    "width": 1.35, "rise": 0.06
  }],
  "objects": [{
    "id": "batu_patok", "kind": "outcrop", "at": [2.15,9.0],
    "dimensions": [1.5,1,0.64], "yaw": 22, "seed": 17
  }]
}
```

- `context` describes landmark type, not a palette filter or asset selector: `mountain|forest|home|village|custom`. Select `custom` for an authored bridge, river, or other geography. `landmark`/`cues` must exist in the same world; `route` uses path IDs. A supplied `home` route to a bilik/stilt house should reach the actual stair base. An interior need not show the whole building or roof.
- Optional `ridges` gives 1–4 far silhouettes; each `crest` has increasing x in points `[x,height,z]`. Shape broad undulations, not a stack of triangles. The ends descend to the rendered surface. Optional `color` mixes with palette and distance. Ridges belong beyond the playable area and are not terrain meshes or footing.
- Optional `shelf` gives one genuine drop: a flat top with a convex ordered x/z boundary, `drop` in meters and `skirt` for the slope-foot expansion. The lower floor reads from the right viewpoint. Without it the ground stays flat. Do not use it as water, arbitrary walkable hills, or multiple cliffs. Routes, patches, objects and feet start on the top; use `paths.rise` or real building steps for further elevation. Falling, jumping and climbing need independently verified blocking, not this geometry.
- Optional `outcrop` is a simple stone volume with `dimensions:[width,depth,height]` in meters, `yaw`, stable `seed`, and optional `color`. It also works without `setting`; the renderer does not scatter stones automatically. Place it beside travel, not as a climb support. Choose room-specific objects rather than an outcrop indoors.
- Example real IDs: `"setting":{"context":"home","landmark":"rumah_bilik","cues":["pelita","dipan"],"route":["jalan_ke_tangga"]}`. Create them in one world first. The house remains a `bilik_house`, not a `ground` polygon; see [bilik](rumah-bilik.md) for real openings and [dressing](dressing-konteks.md) only where motivated. Non-opted houses and plots remain unchanged.

```sh
python main.py plan --episode episode_baru
python main.py review --episode episode_baru
python main.py stills --episode episode_baru --native
python main.py render --episode episode_baru --proxy
# Watch, revise if needed, then approve, render and validate --decode.
```

`plan` rejects false IDs, incompatible landmarks, a stilt-house route missing stairs, invalid surfaces, a track leaving the shelf, or actor travel through stone. `review` logs the contract and flags sampled landmark/route misses on establishing/wide shots. A deliberate insert, reaction or interior angle need not show the exterior.

Projection does not prove a viewer recognizes a clue or that it is unoccluded. Actor checks use a route/radius, not per-joint or per-pixel collision. Watch decoded footage: is the place clear without the caption, do feet have support, does the route reach the story destination, and is there a clear focal point? This is 2.5D illustration, not a mesh world, Z-buffer, terrain simulator or creative editor.
