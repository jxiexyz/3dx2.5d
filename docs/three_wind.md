# Dry debris in a strong gust

Use a gust to change what the audience can see or hear, not as constant screen
texture. Start with a dry patch, a readable direction, and something anchored
that establishes the force: a tree crown bends while its trunk remains rooted.
A few leaves decide the scale; a loose paper slip is optional and should have a
reason to be there. Keep the lens steady and do not add a shake.

This is opt-in for `project.renderer: "threejs"`. It extends the same
`worlds.json` weather profile used by the tree/grass, on the episode clock. The
existing world without a `debris` field behaves as before. The legacy renderer
rejects this particular feature instead of silently skipping it.

## Make a gust

1. Pick an outdoor dry origin and a run across the ground. Place it near enough
   to read on a phone, with a different-tinted but not glowing midground. Leave
   room to land on the far side. An indoor shot may see it through a window from
   the safe side.
2. Write a weather strength rise and decay. `direction` is where the wind
   **goes**, not where it comes from: 0° = +Z, 90° = +X. The existing rooted
   native tree gust uses the same strength, heading, seed phase and traveling
   pulse. Actual drift is delayed by friction and drag, and leaf sizes respond
   differently. A weak breeze may not pick up anything.
3. Opt in per world as below. `window` is episode seconds, not shot-local
   time. It must last .6–60 s and intersect picture in that world. It starts
   possible motion; at the end the solver eases the remaining gust off, then
   retains the settled pieces, not a reset. Pieces are on the ground before it.
   Write the main `weather.keys` to die down at this point too so the trees and
   debris look consistent. With time jumps, keep the same world only if the
   still-settled pieces or the next gust make sense in the new time.
4. Review the same second in both camera angles. Make sure leaves have
   somewhere to travel, nothing starts behind the viewer by accident, and the
   shade/ground stay readable. Cut after a meaningful moment (landing or a
   character reacting) rather than chopping up the traversal.

Example excerpt inside a world (locations in meters):

```json
{
  "weather": {
    "profile": "wind",
    "direction": 90,
    "seed": 162,
    "keys": [
      {"t": 0, "strength": 0.13},
      {"t": 0.65, "strength": 0.13},
      {"t": 1.75, "strength": 1, "ease": "smooth"},
      {"t": 3.5, "strength": 1},
      {"t": 4.65, "strength": 0.14, "ease": "smooth"}
    ],
    "debris": {
      "seed": 485,
      "window": [0, 4.72],
      "sources": [
        {"kind": "leaves", "bounds": [[-2.06, 2.85], [-0.43, 4.83]],
         "count": 20, "size": 0.183, "color": "#794828"},
        {"kind": "paper", "at": [-0.83, 3.61], "size": 0.29, "color": "#cab28c"}
      ]
    }
  }
}
```

- Up to four sources and 48 pieces total. Each leaf rectangle takes 1–34
  pieces (12 default), a nominal diameter of 0.055–0.23 m (0.139 m default)
  and optional natural tint. Paper is one explicit loose sheet at an X/Z
  point, 0.15–0.34 m (0.25 m default). Do not substitute it for a held letter,
  book, furniture or a character costume.
- Pieces are folded/faceted geometry with real scale, occlusion and fog.
  Fixed-step authored wind, contact, gravity, tumble and settling are
  deterministic across render order and cuts. No random overlay, motion tied
  to camera, spawned white particles, or wrap/reappearance.
- Shelters are conservative footprints (including the porch); dry pieces do
  not blow through walls/doors or onto water/paddy beds. Roof bounds, trees,
  strong steps and world boundaries can stop travel. The solver does not model
  cloth, blades on the tree detaching, submersion, impact against every
  arbitrary prop/actor, or wind blowing through an open room. Stage scenery
  and dry landing space accordingly. Storm is supported with its usual rain
  and lightning requirements; choose this dry effect only when the origin
  makes sense (e.g. a quick pre-rain gust). No thunder or rustle is generated.

## Render the example

```sh
python main.py init --episode native_gust
python -m examples.three_wind_story --episode native_gust
python main.py plan --episode native_gust
python main.py review --episode native_gust
python main.py render --proxy --episode native_gust
```

The roughly seven-second shot is locked: calm ground, a crosswind gust,
then ground again. `--branches-only` in another fresh episode preserves the
exact weather and camera, removing only the loose pieces. Compare at the
same timestamps. Add authored external Foley only if wanted, and check that
an accent does not cover a story cue.
