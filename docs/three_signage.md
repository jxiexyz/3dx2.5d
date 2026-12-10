# Lettering on real scene surfaces

Use environmental text when a place, object, instruction or clue calls for it:
the name of a warung, a painted menu, a notice on a shed, or a suspended market
banner. Start by choosing what supports the lettering and who sees it. This is ink
on measured Three.js scenery, not a title, subtitle, facing billboard or floating
HUD. No new effect applies to unconfigured worlds, captions, or legacy renders.

## Author a surface, then the ink

1. In a `renderer: "threejs"` project, build or reuse the actual wall, the wooden
   board or the cloth. Include a credible attachment, enough scale for the viewer,
   and a reason for placement. A component instance uses its normal measurements,
   support, yaw, scale and per-part motion. [Build a component](extend_world.md)
   if the world does not already have the intended board or panel.
2. In that world in `worlds.json`, write `signage` records (maximum 16, unique
   IDs). Set `text`, `ink` (hex), and exactly one physical `target`:

```json
[
  {
    "id": "shop_name",
    "text": "WARUNG BU IMA",
    "ink": "#f5e4ae",
    "size": 0.64,
    "tracking": 0.038,
    "target": {
      "object": "plang",
      "part": "plaque",
      "face": "front",
      "uv": [0.035, 0.065, 0.965, 0.935]
    }
  },
  {
    "id": "painted_menu",
    "text": "KOPI • ES TEH",
    "ink": "#442a24",
    "opacity": 0.81,
    "target": {
      "object": "warung",
      "wall": "front",
      "face": "outside",
      "rect": [-2.48, 1.12, -0.75, 1.60]
    }
  },
  {
    "id": "market_notice",
    "text": "JUMAT\nPASAR SORE",
    "ink": "#f9e6c1",
    "target": {
      "object": "umbul_jumat",
      "part": "cloth",
      "face": "front",
      "uv": [0.045, 0.055, 0.955, 0.905]
    }
  }
]
```

### Surfaces and how coordinates read

- **Board, notice or fitted cloth:** `object` is the existing authored object or
  component **placement** ID, not the catalog definition. `part` is the real
  face-owning part. Box faces are local `front` (−Z), `back` (+Z),
  `left` (−X), `right` (+X). A planar rectangular polygon can use `front` or
  `back`: order its four source vertices upper-left → upper-right →
  lower-right → lower-left as seen from its writing side. `uv` is
  `[left, top, right, bottom]` on the selected face as seen from that side.
  Leave a minimum 1% per edge. Corners follow exactly the part's world transform.
- **Painted room or house wall:** `object` is an existing `timber_house` or
  `bilik_house` enclosure ID; `wall` is its local `front/right/back/left`.
  `rect` is `[left, bottom, right, top]` in metres: signed local horizontal
  wall coordinate and height **above** the finished floor. Choose
  `face: "outside"` or `"inside"`. It reads correctly on either selected side
  and cannot cross a corner, a door, a window or its trim. A painted sign is not
  a rectangular panel over an opening.
- **Back of a sign:** plain unless you author a separate record for the back. Its
  own words then read normally from that side; the front is not mirrored.
- **Moving sign:** reuse a real component/part's authored yaw/turn or offset
  keys. Add the suspension to the model, pivot where it hangs and give seams or
  crossbars the same motion if they move together. Ink follows the same part.
  This works for a rigid textile panel on a swivel, not curling fabric or
  physics simulation. Tracked world-prop transforms also share the signage
  binding; a character's illustrated wardrobe or crowd-atlas graphic is not a
  supported sign receiver.

### Type, color and review

- Plain text, up to 120 characters and one to three lines. Use `\n` for
  intentional breaks or `wrap: true` to permit a soft break at word boundaries.
  Repeated spaces collapse. `align` is `left`, `center` (default) or `right`.
  `size` (0.18–0.80, default 0.52) is the preferred glyph-height fraction of the
  lettering region; long text may fit smaller within a minimum. `tracking`
  (0–0.18, default 0.035) is extra spacing in em. If the text cannot fit, shorten
  it or change the measured shape, not the camera just to squeeze it in.
- Use a matte ink with legible light/dark separation; `opacity` (0.28–1,
  default 0.94) lets the base material read through thin paint. World night
  palette, fog, mounted practicals and wall flashlight receivers can affect ink
  in the same view. Lettering has no separate glow, remote fetch, markup or
  script. Open Sans Bold is a [bundled licensed face](../kampung/assets/fonts/README.md).
  Printable supported left-to-right glyphs include normal Latin Indonesian and
  accents; a missing glyph, control character or unsupported direction fails
  preflight rather than rendering a misleading box or trying a system fallback.
- Preview the actual phone-size shots. Verify where the story needs the viewer to
  read, not just that a texture exists. If essential lettering is only a handful
  of pixels tall or is at a grazing angle, give it a closer shot, a clearer face,
  lower text count or a steadier hold. Confirm a foreground post/wall blocks ink
  with its material, and check the back. Preflight checks dimensions, bounds,
  attachment, text and intersections on the same surface; it does not promise
  the contrast, occlusion or reading time is right for your edit.
- Not supported: arbitrary/nonplanar meshes, stencil projection across corners,
  font uploads, motion from words, dynamic changing displays, LED/neon,
  RTL/complex-script layout, cloth simulation, or legacy Pillow environmental
  typography. Choose a planar region or extend and test the renderer rather
  than adding invented schema knobs.

## Reproduce the example

```bash
python main.py init --episode plang_demo
python -m examples.three_signage_story --episode plang_demo
python main.py components --episode plang_demo
python main.py plan --episode plang_demo
python main.py review --episode plang_demo
python main.py stills --episode plang_demo
# Apply the normal named-review approval for the final render.
python main.py render --episode plang_demo
python main.py validate --episode plang_demo --decode
```

The example uses text on a separate timber board, paint on the wall and a cloth
panel that turns on a swivel, across front, oblique and reverse cameras on one
lane. Text is in world space throughout; no subtitles, narration or effects are
needed to demonstrate the geometry.
