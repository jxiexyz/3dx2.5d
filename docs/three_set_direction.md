# Small sets that look inhabited

This production guide applies to interiors and exteriors in Hybrid
(`"renderer": "threejs"`). It extends the existing story/setting, timber,
bilik, weather, world-asset and cinematography systems. It does not auto-fill
a living room, infer economic status, prescribe a camera angle or add motion
without an authored source.

For markets, workshops or other work zones, [design real functions and check circulation](lived_set_activity.md) before choosing props and camera placement.

## Compose a real place before pointing the camera

1. Draw the rough floor plan or outdoor routes. Choose one recognizable
   activity, a real entrance, and side/reverse marks with the same geometry.
   Establish depth with one purposeful feature near camera, the attention
   beat in the middle and a fixed reference behind it. Let the foreground
   naturally occlude a little only when it will not hide the story. The wall,
   threshold, room floor, ceiling and apertures are the real shell. Do not
   remove two walls to fake a closed interior.
2. Choose two or three purposeful things from the place and people, not a
   wealth label. For a small sewing room: a bench near the exit, table near
   window light, folded fabrics where they are stored. In a kitchen, a work
   surface and a vessel can be enough. On a village path or city frontage,
   the worn walk, fence/drain, asphalt or terrace edge provide stronger
   pointers than repeated decoration. Match fields, embankments or foliage
   to the ecology and story, not the same random tree layer.
3. Pick a readable real light source. Day can borrow light through a physical
   open window; a named night practical already supports a timber mount.
   Avoid an anonymous yellow glow or a flat wash. Show an intentional source
   when helpful and check both angles preserve it. A solid inner wall must
   stay opaque.
4. Add an ambient action only if it belongs: leaves outside the window can
   move in the authored wind, cloth can respond to a hand, a door can swing
   from its own hinge. An occupied place can also be intentionally quiet.
   Do not use jitter, moving grain or a prop orbit as a shortcut. Place
   outdoor planting far enough from walls that real branches do not pass
   through the shell.

## Room-local construction

In a world with a real `timber_house` or `bilik_house`, an authored prop can
opt into floor-relative local placement. Its ordinary `at` becomes
`[across, depth]` in the building's own plan, in metres. Local front is
negative depth; `lift` adds height **above the finished floor**, and local
`yaw` follows house rotation. Parts retain their local widths and look in
reverse. An assembly can include an actual usable surface and a nearby
appropriate prop. Use `purpose` as an English note; it does not create art.

```json
{
  "id": "meja_jahit", "kind": "authored", "at": [0.95, 0.5], "yaw": 7,
  "room_anchor": {
    "building": "pondok_jahit",
    "purpose": "The work surface is near the window where the resident can see the needle."
  },
  "parts": [
    {"id": "top", "kind": "box", "color": "#946844", "points": [[-0.52,0.67,-0.27],[0.52,0.73,0.27]]},
    {"id": "support", "kind": "box", "color": "#75543c", "points": [[-0.35,0,-0.18],[0.35,0.67,0.18]]}
  ]
}
```

The check rejects unavailable hosts, parts intersecting the shell, and
buried/bad floor or ceiling placement. Keep a short central front doorway
landing free: the first 0.84 m inside the door. It is **not** a general
actor/prop collision engine; maintain the rest of the walking and handling
clearance yourself and watch the footage. Use this for fixed scenery.
Carryable props use the separately documented world-space contact tracks,
not both systems on the same item. Animated subparts can use existing part
keys; registered component placements can also use the same `room_anchor`.
Review intermediate frames, not only their sampled bounds.

## Open-window light

Add this optional list on the **world**, alongside `objects`. The authored
side and center must match a real open window on the named building. The
tint projects along a downward world ray through the actual width/sill/
height, clipped to that room. A shuttered window cannot accidentally cast
the new light; leave it unbound until you author an open state.

```json
"window_lights": [
  {
    "id": "sinar_kebun", "building": "pondok_jahit", "side": "right",
    "center": 0.56, "elevation": 35, "skew": 8, "intensity": 0.75,
    "softness": 0.164, "color": "#cfdcca"
  }
]
```

Choose moderate `intensity`, suitable `elevation`, `skew` sideways from
the opening's normal and a soft edge in metres. The result affects visible
painted room surfaces, not a fullscreen overlay or a glowing window texture.
Use `intensity: 0` for a matched light-off test. This is direct projected
tint, not global illumination, airborne beams, dynamic shadow casting from
plants/furniture, or calculated skin lighting. The moving leaves in the room
example are outdoor Three.js geometry seen through the opening, not a leaf
shadow effect or a picture pasted on the wall.

## Check angles, not fixed layer labels

Optional `set_view` lives on a shot. Use near/deep **object IDs** and an
attention **object or visible actor ID**; set the intended `sample` in 0–1
shot time (default .5). On a reverse another object may be nearest.
The real review command measures camera-space metres and the projected anchor.

```json
"set_view": {
  "near": "bangku_dekat", "attention": "sita", "deep": "bambu_jendela",
  "why": "Bench locates the entry, then Sita and the window are readable."
}
```

A reversed order or off-frame attention is a **review warning**, not an
artistic grade or new approval requirement. The test measures anchors, not
full prop masks, semantic plausibility or occlusion. A balcony view or
isolated insert can omit it and still be good filmmaking. New fields
are opt-in, and previous projects need no migration.

```sh
python main.py init --episode room_native
python -m examples.three_room_story --episode room_native
python main.py plan --episode room_native
python main.py review --episode room_native
python main.py render --episode room_native --proxy
```

Repeat in a separate episode with `--bare` for the identical rooms, camera
and timing without styled props/light. Use `--material bilik` for the same
local placement on a woven shell rather than timber boards. Pair the room
with a different exterior recipe, such as the planted lane or sealed road
in [the ground kit](three_ground.md). Review actual video: moving window
view, floorboards, door exit, partial occlusion and whether the worktable
has a place in the story. Record real review, then native render and
`validate --decode`. The examples are silent. No external services.
