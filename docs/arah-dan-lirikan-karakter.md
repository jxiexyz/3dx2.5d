# Body heading, glances, and turns

The illustrated rig uses **one body heading** for shoulders, hips, hands and feet. Walking follows the world path. After a stop, heading and footing persist; a raised foot finishes the step. A reverse camera reveals another side of the same body; it does not turn that body.

- `face` is the initial screen hint for an actor with no world heading: `front`, `right`, `rear`, or `left`. Do not change it mid-shot on an illustrated rig. `plan` rejects the old head-flip technique.
- Optional `heading` is the initial **world** angle: 0° = +z, +90° = +x, ±180° = −z, −90° = −x. Keep it across angles unless the actor turned. Use a completed turn's final heading as the next starting value.
- An event's `glance` is a smooth neck offset from −32° to +32° without moving the feet or shoulders. Use about 10–25° for a quick look. Seeing directly behind their back needs a whole-body turn. For independent glance keys see [living scenes](adegan-hidup.md).
- Stop on level footing before `act:turn` with `turn_to` and `turn_seconds`. The rig takes the shortest angular path, shifts weight, and repositions the other foot. Near-180° turns split into short steps; both feet never lift in the same frame. Do not turn on treads, platform lips, or while seated or lying down. Use the proper stand/get-up motion first.
- Stop before a near reversal of travel. Do not put a raw U-turn in the path with `walk` still active. Change path/pose on meaningful timing. Use `continuity_reason` for intentional omitted time.
- A bench or bed defines the support plane. Seated glances do not slide feet or hips; sleep and wake keep head and chest aligned. Pointing stays connected to the shoulder. These controls are not universal prop IK.
- Large heading changes at same-place cuts are flagged. Watch eyes, shoulders and both feet before sign-off. This is 2.5D with view families, not a full rotating model. Cameras, sets and audio are not changed automatically.

## Example: stop and respond to something behind the actor

    {
      "id": "lira",
      "heading": 0,
      "path": [{"t": 0, "at": [0, 3]}],
      "acting": [
        {"t": 0, "act": "idle", "face": "rear"},
        {"t": 0.55, "act": "look", "face": "rear", "glance": -20},
        {"t": 1.15, "act": "turn", "face": "rear", "turn_to": -155, "turn_seconds": 1.3}
      ]
    }

Allow time to finish the turn. `face` remains `rear` as the initial hint; the ending view follows world heading and camera position. In *Pelita*, check the actual outdoor turn and Lira's smaller glance and shoulder/hip turn toward Uma inside.

Use `design` for general facing/poses. For a turn, inspect before the glance, the peak, the weight transfer and the second landing. Try a reverse with identical world heading. Do not cover wrong footing or facing with a cut. The suite covers near-180° turns, reverses, profile, walking, stairs, sitting and reclining.
