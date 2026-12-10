# Roads that continue instead of stopping in the picture

The native road is real geometry. Its final authored coordinate used to
be its physical end. A cut that looks fine facing one direction can show
that edge in reverse. Give the audience a plausible continuation through
the world: a curve behind a row of houses, a section beyond the camera,
or a descending trail behind actual terrain. Do not use blur, a random
black overlay or a fog wall to hide a road mesh.

## Author intent and the actual extension

On a Three.js route in `worlds[].paths`, use native `paving` or
`"worn": true` and add optional `endings` on either or both ends:

```json
{
  "id": "jalur_bata",
  "points": [[0, 0], [0, 6], [0.4, 12]],
  "width": 1.55, "rise": 0.034,
  "paving": {"brick": [0.24, 0.12], "joint": 0.012},
  "endings": {
    "start": {
      "kind": "continue",
      "via": [[0, -3], [-0.5, -6], [-3.1, -9.1]],
      "why": "Continue into the side lane beyond the reverse frame."
    },
    "end": {
      "kind": "continue",
      "via": [[0.6, 17.4], [2.21, 20.4], [5.12, 22.4]],
      "why": "The same paving curves past the far houses."
    }
  }
}
```

Write every `via` in order **outward** from the selected original end;
the system reverses the start list for the shared centre line. The normal
renderer builds one joined ribbon, actual bricks or worn tread, planted
verge exclusions and grounded foot support across it. Any existing curb
continues with that ribbon. There is no automatic turn that invents new
world geography. Normal bounds, smooth angle/length, dry ground and
structure exclusions still apply after expansion.

Use `{"kind":"dead_end","why":"The walk really ends at the residents' gate."}`
for an intentional endpoint. The kit does not add a locked door or any
other story object automatically. Untagged legacy or Hybrid paths behave
as before, with no new warnings.

## Meet another existing route

Use `{"kind":"join","route":"jalan_utara","why":"The garden footway meets the north lane."}`
on one end for a true full-width meeting. Both cut corners must meet the
same existing edge (about 2 cm tolerance) and dry support height must
match to within approximately 3 cm. Place the final marks so their
end face meets the side or end face of the target; the planner rejects
gaps, raised slabs, marked self-joins and overlapping pavement. For example,
a straight 1.6 m road centered at X=0 has its west side at X=-0.8;
extend a perpendicular approach to X=-0.8, not through the road center.
Keep crossing furniture, potholes or ramps separately authored. This is
a joined surface, not an automatic network, ditch bridge, traffic
simulation, sidewalk lowering or curb-cut solver. Use an existing authored
bridge when a ditch or channel actually needs crossing.

## Look in both directions

The normal `review` command samples the ends across each opted scene,
including reverse angles. If a continued route still visibly stops
within the picture, it warns `ROUTE_CONTINUATION_VISIBLE` with the first
sampled time. It uses world projection plus recognised solid house or
terrain boundaries where available; it is not a full pixel occlusion
oracle. A narrow line of paving can still be exposed beside roots, or
the road may run absurdly under a prop. Look at actual decoded video and
show at least one useful way to get to the next place.

```sh
python main.py init --episode jalan_terus
python -m examples.three_road_story --episode jalan_terus
python main.py plan --episode jalan_terus
python main.py review --episode jalan_terus
python main.py render --episode jalan_terus --proxy
```

Repeat in another episode with `--cap` for the earlier literal ends with
the same lenses, lighting, settlement and actors. The last insert in both
examples is a small garden T-junction, not a cut to a disconnected strip.
