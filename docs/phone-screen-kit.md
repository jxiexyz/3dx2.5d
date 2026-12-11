# Phone Screen Story Kit

Build the **content of the screen as part of the story**. Start by choosing what
information is new to the viewer and where the user would naturally find it.
A family thread, weather icon or hand-drawn route are examples, not required
apps. Use a short title and a readable few words; do not give every glance a
full screen or use a tab animation without a story reason.

This is an illustrated, local prop. Its screen attaches to the ordinary
projected phone grip. It does not open URLs, run an app, send orders or
messages, accept actual touches, use external images, light the room, or add
new occlusion/3D physics. A painted tap is footage, not interactivity.

## Choose the simplest useful representation

Keep the existing `screen: {"title":"23.50","body":["Cek lampu."]}` if you
only need a title and one or two lines. On a legacy phone, optional
`shots[].pov.hands[].screen_timeline` accepts timecoded `title`, `body`,
bounded `brightness` and a short full-card `scroll`. It still has the
stock phone chrome. Neither the display nor motion changes in old episodes
that have no new data.

For custom layout, put a data-only screen library on the matching
`worlds.json → handheld[]` phone:

```json
{
  "id": "phone",
  "kind": "phone",
  "color": "#303D3C",
  "screen": {
    "version": 1,
    "initial": "inbox",
    "pages": {
      "inbox": {
        "background": "#23312D",
        "layers": [
          {"kind":"icon","box":[0.08,0.11,0.16,0.18],"name":"chat","color":"#B6D6C3"},
          {"kind":"text","box":[0.20,0.11,0.95,0.20],"text":"Grup Keluarga",
           "size":0.10,"color":"#F2F1E3"},
          {"kind":"rect","box":[0.08,0.30,0.92,0.56],"fill":"#476559","radius":0.18},
          {"kind":"text","box":[0.13,0.35,0.87,0.47],"text":"Tunggu di warung.",
           "size":0.085,"max_lines":2,"color":"#F2F1E3"}
        ]
      }
    }
  }
}
```

Author up to eight named pages. Layers paint from back to front inside the
rounded glass. Coordinates are normalized; a `box` is
`[left, top, right, bottom]`; icon names are `alert`, `chat`, `check`,
`clock`, `cloud`, `moon`, `pin`, `rain`, `arrow`. A `rect` uses
`fill`, optional `stroke` and a `radius` relative to its small edge.
A `path` takes up to 16 points, a color, and a width relative to canvas
width. Use it for a road, underline or sparing graphic. `text.size` is a
fraction of the canvas width, with optional left/center/right alignment and
`max_lines`. A long line may be fitted or ellipsized; inspect it at phone
size. Prefer stock icon names to font-dependent emoji.

A `viewport` has an `id`, `box`, optional `fill`, optional initial
`scroll_y`, and its own ordered `layers` (no nested viewports). Child
coordinates are relative to the viewport rectangle; allow Y up to 4.0
for actual content below the visible edge. Example: a chat viewport from
Y 0.25 to 0.81, with four message cards laid out from local Y 0.04 through
1.44. Leave the chat header and footer in separate outer layers. The scroll
offset stays within the authored content extent and the viewport crops children
before it composites on glass. Maximum 48 layers total per page.

## Time the changes to the held real phone

The existing grip owns the phone pose, layout, short cue clock and per-hand
reach. Set `screen_timeline` on the shot hand, not on the fixed world prop.
The same verified rules still check gaze, shot duration and place. For a
custom layout use one or more of:

```json
[
  {"at":1.16,"viewport_scroll":{"id":"messages","to":0.43,"duration":0.66}},
  {"at":2.5,"page":"map","tap":{"target":[0.47,0.72],"approach":0.36,"release":0.32}},
  {"at":3.3,"brightness":0.79}
]
```

Those are alternatives a story can combine, not a mandatory sequence. Page
selection is a cut (for example pressing a tab), and it resets scroll to
that page's starting value. `viewport_scroll` animates a visible inner pane
on the current page; the camera, glass and fixed layers do not move. A
touch is optional, on the reachable lower side of the glass, and must
start and end inside the authored hold. Screen state is deterministic in
**shot seconds**. It begins at `initial` on each shot; declare the correct
new initial page or key it at frame zero if a cut requires continuity.
Place unrelated captions clear of the phone. The review lists cues and
their start frames; proof frames must show whether a viewer can read them.

## Extend, then check actual pictures

Compose primitives first. For a totally new outline, add one bounded icon
branch to `kampung/phone_layout.py`, add its name to
`schemas/worlds.schema.json`, and add a rendered-frame test. No episode can
execute Python or bring its own script. Use a new version only if existing
page data would change meaning.

```sh
python main.py init --episode chat_proof --renderer threejs
python -m examples.three_phone_layouts --episode chat_proof --variant chat
python main.py plan --episode chat_proof
python main.py review --episode chat_proof
python main.py contact-sheet --episode chat_proof
python main.py contact-sheet --episode chat_proof --verify
```

Repeat with `--variant weather` for a different page design and a thumb
transition to a map. Add time samples before, during and after a cue to
review motion and text; a static contact sheet alone does not certify motion,
audio, interaction, or creative quality. Test old POV phone-to-object and
walking flashlight when changing shared grip or camera code.
