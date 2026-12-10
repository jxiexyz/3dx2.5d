# Authoring: from premise to a shot that moves

1. **Premise and blocking.** In `story.md`, describe the place, what characters want, the obstacle, and evidence the audience can see or hear. Give locations and cast unique IDs. In `treatment.json`, assign each `beat` a purpose, time, and actor or prop `focus`. The kit does not fill in the story. Cut on an action or a change in information.
2. **World.** `worlds.json` lists locations. Ground coordinates are `[x,z]` in meters; cameras use `[x,y,z]`, with `y` up. `fields[].bounds` gives two ordered corners; `spacing`, `plant_height`, and `seed` shape planted rows. A `paths[].points` polyline is visible from either direction; `width` and `rise` set its width and footing. `ground[]` is a horizontal polygon. `bamboo`/`tree` use `height/spread/stems/seed`; `house` uses `dimensions:[width,depth,wall_height]`, `rise/wall/roof`; `marker` uses `height/span/color`; `bell` uses `height/swing/ring_on/rate/color/ribbon/wood`. `ring_on` starts on the episode clock and continues through cuts independently of wind. `wind` ranges −1 to +1, bends only the upper plants/ribbons, and never shakes the camera.
3. **Scale.** Adults around 1.55–1.82 m and a default house door around 1.82 m are useful references. A near actor can look large without changing their model scale. Compare actors and doors at the same depth. Do not put a camera inside a generic exterior `house`; use a real supported interior such as [bilik](rumah-bilik.md) or [timber](fondasi-rumah-kayu.md).
4. **Cast and action.** `cast.json` holds height, build, colors, hair, garment and pattern. Starter values include `hair:crop|tie|long`, `garment:skirt|trousers|shorts`, and `pattern:plain|dots`. Use local shot seconds in `acting`; `idle/walk/look/call/point/hold` work with `face:front|rear|left|right`. Profiles are illustrated views, not a full 3D rotation. On illustrated rigs use [world heading and glances](arah-dan-lirikan-karakter.md), not face flips. A blocking `target` alone does not lock a wrist to an object. Give `path` actual starts/stops; gait phase uses traveled distance and eases to idle as speed drops.
5. **Camera/edit.** The first key must start at `t:0`. `eye/look/lens/anchor` control layered projection, not a bitmap crop. Author horizon height for low/high views. For OTS, keep the near shoulder toward the edge and the far actor's eyeline open. Reverse within **the same world**. `hard` and `match` are hard cuts; matching comes from staging. `fade_to_black` and `fade_from_black` are explicit. There is no forced shake, roll, physical lens blur, or automatic title. Author `type:black` only deliberately.
6. **Captions.** `captions:[{start,end,text,speaker,words}]` uses local shot seconds and nonoverlapping cues. If present, `words` must have ascending times and reconstruct the exact text. Set `project.captions` to `burn` (safe lower-center picture + SRT), `sidecar` (SRT only), or `off`. SRT remains clean without speaker labels, effect tags, ElevenLabs tags or word highlighting; do not guess timing to animate every word.
7. **Sound.** Put authorized recordings/effects under `audio/`. `file` must be relative, not a URL, absolute path, or symlink. Use `role:vo|ambience|fx|music`, episode `start`, `trim`, `duration`, gain in dB, and fades as needed. Bind cues after importing recordings. For visible dialogue use [manual visemes](dialog-dan-npc.md); captions do not animate mouths. Export mixes AAC with a limiter, not stems, auto-ducking, or TTS. The demo generates only its original nonvoice ambience/effect fixture; normal production mixes input files.
8. **Revise.** Same-world cuts flag large unexplained actor jumps. Use `continuity_reason` for an intentional ellipsis. QC cannot interpret captions or all prop overlaps; check the decoded render. Inspect `examples/demo.py` alongside a real `main.py demo` output.

### Minimal keyframe

```json
{
  "id": "sari",
  "path": [
    {"t": 0, "at": [0.0, 6.0]},
    {"t": 2.0, "at": [0.1, 7.2], "ease": "smooth"}
  ],
  "acting": [{"t": 0, "act": "walk", "face": "rear"}]
}
```

`smooth` eases the segment **ending** at that key. `linear` is the default; `hold` makes an intentional discrete change. Add new world/rig behavior through the schema, builder, tests, and docs together; do not invent unsupported values. Use [optical zoom](zoom-optik.md) for a wide-to-close lens change without moving the tripod; use regular keyframes to move it.
