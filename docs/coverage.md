# Cover the story, not the stage

A coverage decision answers: **what changes, what should the viewer watch, and why should the edit change?** An establishing shot explains the space. A full shot can show real mechanics, for example crossing a threshold. A medium holds an exchange or gesture. A close frame might make a subtle thought readable, and a grounded insert can prove a detail. An OTS/reverse depends on the geography; a POV depends on whose attention matters. Hold one frame through a meaningful change rather than cutting automatically to whoever speaks.

Use the existing camera keys, [direction and POV](cinematic-direction.md), or [optical zoom](zoom-optik.md). Do not change world pose to cheat the axis or trace an arbitrary formula. The `coverage` record describes and verifies the intended picture; it never selects the shot for you or moves the camera:

```json
{
  "purpose": "reaction",
  "watch": {"kind": "actor", "id": "cucu"},
  "reason": "Stay with the broom-holder receiving the warning instead of displaying the speaker.",
  "axis": {"pair": ["nini", "cucu"], "mode": "maintain"},
  "eyeline": "nini"
}
```

Add this as `shots[].coverage`. `purpose` is `place`, `action`, `exchange`, `reaction`, `detail`, `subjective`, or `hold`. Watch a staged `actor`, a `prop` (optional authored `part`), or the current `world` for a place. Use `subjective` only when a real POV camera is configured. `eyeline` is optional and samples the illustrated rig's actual head yaw toward another staged actor; leave it off for deliberate evasiveness or eyes alone. A person does not have to speak to be watched; another staged person can be out of frame.

For connected dialogue coverage set the same two axis anchors wherever the relationship matters, even when the lens only sees one of them. Keep `maintain` for shots on the same side. An unannotated insert does **not** reset screen direction. To restart the axis use a truly on-axis `neutral` setup that helps orient the audience, or a justified `cross` in a continuous shot that physically travels from the previous side to the other. The sampled line is planar and local to two actors; it does not certify what an audience understands. Begin a new geography when crossing to a different world. Verify eye direction and partner placement in playback.

For a single actual line spanning picture cuts, bind an external take once with `timing.end_shot` and one existing `playback.audio_cue`, as in [cross-cut sound](kontinuitas-suara-dan-prop.md). Use `narrative.lines[].placement: "over_cut"` when a speaker's face is available during one span and the same performed line continues over a listener or detail (or vice versa). Reserve the existing `bridged` declaration for an unseen-source reveal. The screenplay still owns exact line placement and captions. Caption the same words for each covered span; do not create a second line or restart playback. The coverage report lists the audible speaker and watched subject separately and marks cues already in or continuing over the cut. Rehearse silently with captioned lines when recordings are absent; use real imported audio for a voiced cross-cut. First-experience and reveal rules still apply.

`python main.py review --episode ID` reports sampled framing, provided screenplay evidence, current dialogue, and a suggested alternative based on the authored story purpose. Three consecutive measured frontal full-body setups or four regular alternating speaker-onset cuts raise review prompts, not bans. A purposeful hold or wide can be right. Invalid authored targets or a false axis declaration block picture approval, not preview. The audit estimates safe head/prop framing and selected wall intersections; it cannot infer expression, emotional intent, occlusion by every object, or whether a cut is artful. Play the decoded 9:16 cut before approving it.
