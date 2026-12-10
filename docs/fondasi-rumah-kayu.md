# Timber houses, graded yards, and motivated entrances

Start with modest glow, clear silhouettes and a place that has a use. A single porch, entrance mark, light and one or two useful objects can carry an approach. Do not hide confusing geography with texture or furniture. This is opt-in: existing facades, stilt houses and bilik do not automatically become timber houses.

## Build a set

1. In `worlds.json` use `kind:"timber_house"`. `at` and `yaw` locate a coherent set with front at local **−Z**. `dimensions:[width,depth,wall_height]`, `elevation`, `porch`, and `stairs:{width,run,steps}` use meters. Size the door for the cast, not the camera crop.
2. `timber` sets `door` (open/closed), `door_width`, `door_height`, `windows` (side/center/width/sill/height/state), `wall_direction` (vertical/horizontal), `floor_direction` (along/across), `board_width`, `board_strength`, and `trim`. Broad colors `wall` and `roof` stay on the object. Threshold, boards, beams, posts, side faces, apertures and local shadows use shared coordinates. A `shuttered` side window remains opaque to trees.
3. Optional `yard:{building,sections,earth,trail}`: each section measures `distance` outward from the **stair base**, `half_width` of tread, `crown` of path, `verge` at the left shoulder and `wing` width of shoulder. The right shoulder is slightly gentler. Optional `offset` bends the centerline. The first section starts at zero distance/offset/height and the last blends back at zero heights. Use 3–8 sections; longitudinal height change is limited to .22m/m and widths must not jump. Feet, rooted plants and supported objects use the rendered surface. Do not overlay crossing `paths`, `fields` or `ground`.
4. A jar, bench for removing shoes, or functional rail is better than bulk decoration. Keep path, stair mouth and door clear. Room/porch `dressing` remains optional. The kit does not infer geography, wealth or story props from the word “house.”

```json
{
  "id": "rumah_kayu", "kind": "timber_house", "at": [0, 13], "yaw": -12,
  "dimensions": [4.6, 3.8, 2.45], "elevation": 0.58, "porch": 1.05,
  "stairs": {"width": 1.34, "run": 1.28, "steps": 4},
  "wall": "#9d7356", "roof": "#494447",
  "timber": {"door": "open", "door_width": 1.14, "door_height": 2.10,
    "wall_direction": "horizontal", "floor_direction": "along",
    "board_width": 0.24, "board_strength": 0.56, "trim": "#71503d",
    "windows": [
      {"side": "right", "center": 0.25, "width": 0.98, "sill": 0.89,
       "height": 0.86, "state": "open"}
    ]}
}
```

## Mount the light

For `practical`, use `mount:{building,side,center,height,face}` with `face:"inside"|"outside"`. `center` is along the wall; `height` is above the plank floor. Keep legacy `at` (house center) and `height` for the schema; the mount alone controls the mounted model, bracket, glow and target. Compose a real line of sight through the door. The backplate must not overlap beam, corner or opening. `intensity` and `radius` limit warm light to the appropriate side and floor. Daylight can show the fixture without glow. Open apertures can wash a small part of the plank floor, not materialize a lamp after a cut.

## Show the entrance before cutting

- Open wide enough to establish the lamp, route and door. Use `contact:"terrain"` through stairs/boards, entering along the tread rather than through a stage side.
- Cut after viewers see enough motion and orientation. Match prior end/start world coordinates and heading in the reverse; do not substitute another lamp to fit framing. An honest ellipsis can skip time when the cut shows it.
- For a continuous entrance use `"entrances":[{"actor":"danu","building":"rumah_ulin","shot":"jalan_pulang","next":"pelita_ambang","arrival":"porch","practical":"pelita_serambi"}]` in treatment. Use `arrival:"room"` if the actor must pass the door before the cut.
- `plan` checks adjacent same-set shots, match across cut, a ground approach, at least two body/feet samples in-frame along travel and arrival, and a supplied mounted practical visible from the first frame. Playback still decides whether foreground, crop or another actor hides it.

```sh
python main.py init --episode beranda_coba
python -m examples.timber_story --episode beranda_coba
python main.py plan --episode beranda_coba
python main.py review --episode beranda_coba
python main.py storyboard --episode beranda_coba
python main.py render --episode beranda_coba --proxy
# Review the shot, not only the CLI status. The example reviewer is not the owner’s approval.
python main.py approve --episode beranda_coba --by "reviewer aktual" --note "Cek video proxy: jalan, ambang, dan lampu terbaca."
python main.py render --episode beranda_coba
python main.py validate --episode beranda_coba --decode
```

For a separate test, use `examples.timber_story --day`: rotated house, vertical wallboards, crosswise flooring, different height/stair count and yard sections. `--baseline` compares legacy stilt with matching camera/actors. No title, VO, AI scenery or upload is used.

This is layered CPU illustration, not ray tracing or CAD. Contact shadow and aperture wash are simple forms, not global illumination. See the [soil/hinge module](tanah-dan-pintu.md) for moving leaves, approaches and earth. Multiroom corridors, structural cutaways, a full Z-buffer, and lights mounted to moving props are not part of this wall-mount system. Inspect near overlaps, stairs and facing.
