# Directing small water effects

Show what holds the water, follow one path, and show where it lands. A separate
shine pass should not read as a floating object. In *Tutup Kaleng*, the tabletop
trace reaches several scattered grains before a roof-seam insert motivates Nisa
to shut the tin. The pendant then falls to the closed lid. These are distinct
effects in the same room, not rotating props.

## Wet surfaces

Add an opt-in `runoff` to an `authored` world object. Give it a real source part
on the receiving geometry (the wet entry point on the board in this example).
The ordered route contains `t`, `at` and `width`; the coordinates and width are
meters in the host object's local frame. Each key says when the wet front
reaches that point on the surface. The earlier path stays wet; only the front
grows, without rotating. A negative first time can show that the wood was
already wet before the edit began. Place the host just above a valid surface
and behind loose objects in the painter order. Keep the width in scale with
the set; don't run the authored path off a board, across a gap, or through
another prop: this is an authored trail, not flood, splash or collision simulation.

Use `parts[].offset_keys` only when a grain or other small part actually moves.
They contain ordered `t`, `at` translation and optional `ease`, sampled on the
shared episode clock. Start at zero, hold still until contact, then move a short
way on the surface. Rotate a hinged prop around its actual joint instead of
applying a pivot to water or to every loose object. Use scale and finish that
read as the material: rice is small, matte, and irregular; a thin film darkens
wood while allowing the underlying color to show. Fixed-grip continuity tracks
do not support independently animated parts.

## Drips

An authored object may define `drip` with local `source: [x,y,z]`,
`surface` (local Y), episode time `release`, optional `build` duration and
optional metric `radius`. Set the source on visible underside geometry. The
water stretches while attached, falls vertically under gravity (X/Z stay
fixed), then leaves a small damp mark and brief raised droplets. The effect is
stylized translucency, not refraction or a fluid simulator. Author the actual
contact height and a clear line of fall; the receiving lid must be in the
correct position at impact. Put any Foley at the impact time, not at release.
Review the result in the whole shot at phone size, including a few decoded
frames near contact.

## Rehearse

```sh
python main.py init --episode rice --living
python -m examples.tutup_kaleng --episode rice
python main.py plan --episode rice
python main.py narrative --episode rice --action check
```

This builds the original silent-acting rehearsal with the revised five-shot
11.5-second blocking and locally generated non-voice Foley. The example contains
no pre-made approvals or video. Complete the current [narrative read-through and
approval](cinematic-narrative-gate.md), then use the ordinary [picture review and export workflow](review.md).
