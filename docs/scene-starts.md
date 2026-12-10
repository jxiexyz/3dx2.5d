# Start each scene in a living state

Before asking where to put the lens, ask what these people were already doing a moment before recording began. A worker may be midway through a stroke, a family already occupied, or a listener waiting for a consequential sound. Do not pose everyone on marks, add an idle tail, then wait for the camera, dialogue or VO. The same principle applies to the second scene and every later scene, not just the opening.

The normal new `init --living` workflow enables `project.scene_start_gate`. Every screenplay scene needs a matching `narrative.scenes[].start` declaration. Existing episodes with no flag retain their previous contract and get only a suggestion; a declaration is validated even there. To adopt it for an old living episode set the flag; it does not remove the separate opening rule or its optional title/place narration.

- **active**: name a `work_track` from `narrative.living.tracks`. It must already change its own visible body/head/hand lane on the first visible shot. A preexisting task, action that carries through from the previous scene, or uninterrupted pursuit works. Merely holding an unchanged prop or moving the camera does not.
- **encounter**: use the same work track, a distinct `approach_track` on the entrant's body, an actual dialogue cue ID in `address`, and optionally a separate `response_track`. This variant shows both characters through the first shot's clock. Start the entrant beyond the crop or behind a real wall, walk to a readable distance, address the other person, then let their reaction start. The worker should not stop more than a short natural stroke before the address. `max_distance` changes the distance limit when justified. An earlier trigger heard before this shot, or an encounter intentionally built across separate rooms and cuts, may be staged as an active or other start using the existing causal/living/coverage tools instead.
- **place**, **stillness**, **ensemble**, **subjective**: state a specific reason. Intended emptiness, spare silence/anticipation, shared activity, and a real POV are valid. Ensemble has actual staged people and subjective needs an actual POV. Do not add meaningless fidgets or a late entrant just to satisfy an editor.

```json
{
  "mode": "encounter",
  "reason": "The boy is halfway through sweeping before Nini enters; the address, not the camera, interrupts the task.",
  "work_track": "sweep",
  "approach_track": "nini_walk",
  "address": "nini_warning",
  "response_track": "boy_looks"
}
```

Use the same [living timeline](adegan-hidup.md) and [picture coverage](coverage.md); there is no separate animation engine. Run draft review, bind the picture, then review or preview the clip. `scene_starts` in the narrative receipt names actual frames and sampled distances. A valid report does not understand naturalness, render all occlusion into a visibility result, confirm that a person heard a recording, or prove a cultural interpretation. With `timing_only`, line timing is a caption rehearsal. Use an actual imported take before judging voiced delivery.
