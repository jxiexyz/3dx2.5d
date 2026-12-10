# Opening: introduce the place, then the characters already in motion

Keep an opening that works. Show the village, garden, room, or other setting appropriate to the story. A narrator may introduce local atmosphere or customs while the camera is still on the place; an authored title can appear over that image. Use a gentle lateral move or a well-composed locked view. Do not extend the opening just to fit a logo, title, or extra narration.

When the VO shifts from place to people, cut to them **already walking**. For example, “Sore itu, Deni dan Laras baru pulang dari kota” explains that Deni and Laras are returning from the city, a detail not supplied by the picture. Do not wait for the line to end before moving their feet. Keep bags, route, entry positions and ambience continuous on the same clock.

## Author the handoff

`python main.py init --episode new_story --living` enables the gate for new productions; `--causal`, `--cinematic` and earlier projects remain compatible. To opt in an existing project, add `narrative.opening`. Set `project.json: "opening_gate": true` if it must not be omitted.

```json
{
  "mode": "place_first",
  "shot": "suasana",
  "reason": "Introduce the village through its lamp and porch before meeting the returning characters.",
  "place_vo": ["kenalkan_kampung"],
  "entry": {
    "shot": "pematang",
    "cue": "intro_kota",
    "actors": ["deni", "laras"],
    "activity": "walking"
  }
}
```

- `shot` names a real `establish` or `wide` first view, not a near character mislabeled wide. Small distant figures may provide scale without taking focus. Camera movement is optional.
- `place_vo` lists distinct performed location-introduction cues on the establishing shot. They do not fail the motion audit merely because the people are not visible. It is not permission to suppress or announce the original action/effect: [first experience](voice-first-experience.md) still applies.
- `entry.cue` is the **character-introduction cue**, not location VO or every narration line. It should begin close to the actual cut, within about .65 seconds; the example aligns them exactly. Remove `cue` for a purely visual entrance. An opening without characters may omit `entry`; otherwise declare the handoff rather than expecting prose inference.
- `activity:"walking"` checks actual walk pose, early displacement, movement at the cue and projection into frame. `activity:"ongoing"` uses measured [living-scene](adegan-hidup.md) performance that is already underway at the cut/cue, such as hands working. Camera motion or idle until the end of the line does not qualify.
- Optional `treatment.shots[].title_overlay:{text,start,end[,color,style]}` renders a short one- or two-line title above the separate lower caption area. `style:"horror"` uses bundled [Creepster](../kampung/assets/fonts/README.md); default `plain` retains serif. This is not a title card, SRT line, or recording direction. A title added externally can stay there.
- For a deliberate early action or subjective view, use `mode:"cold_open"` or `mode:"motivated_pov"`, with `reason` and an `evidence` beat on the first visible picture. POV needs the real POV camera. Check that the audience is oriented when necessary.

```sh
python main.py init --episode pembuka_baru --living
python -m examples.opening_home --episode pembuka_baru
python main.py narrative --episode pembuka_baru --draft
# Read through place VO and character VO as separate cues; write script-review.json.
python main.py narrative --episode pembuka_baru --draft --action approve --by "Actual editor" --note "What was checked"
python main.py plan --episode pembuka_baru
python main.py narrative --episode pembuka_baru
python main.py storyboard --episode pembuka_baru
python main.py render --episode pembuka_baru --proxy
```

The report shows title, place cue, cut, character cue and early actor travel. Watch the rendered picture: can visitors read the location and title, are feet already moving at the cut, and do hands and bags stay attached? Projection is not full pixel occlusion or a judgment of VO content. The example uses real ambience and captions for performance timing, not an actual human VO track. Import external recordings when available. There is no speech generation or ElevenLabs call.
