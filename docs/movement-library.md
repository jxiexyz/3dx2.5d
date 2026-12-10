# Everyday character movement

These presets move **actual visible joints** in addition to idle/walk/look/call/point/hold. An `acting` event starts on the local shot clock. Optional `seconds` sets transition length, and the resulting pose holds until the next event. `face:front|rear|left|right` supplies a view hint; left and right are profiles. Furniture and joints share the same projection, not separate hand/foot sprites moved afterward.

| Action | Sequence |
|---|---|
| Sit | `ready → sit_down → seated → stand_up → ready` on one chair/bench. An already seated shot may start at `seated`. Hips lower and move back, weight transfers, feet remain supported. |
| Sleep and rise | `bed_sit → lie_down → sleep → wake → get_up → ready` on one bed. `bed_sit` is edge sitting. Starting at `sleep` is valid after a cut. `wake` raises the body on the bed; `get_up` places the feet before standing. Subtle chest breathing does not slide hips/feet. |
| Crouch | `ready → crouch_down → crouched → crouch_up → ready` without a target. Hips lower, knees bend, shoes stay planted. |
| Low reach | `ready → reach_low → reach_hold → straighten → ready` without a target. This reaches low; it does not attach a prop. |
| Startle | `startle` jolts the torso/elbows/hands and settles without a jump. Leave room to react. |

## Give the actor a real support surface

In `worlds.json`, set `kind:bench|chair|bed`. `dimensions` are `[length_along_furniture,depth_front_to_back,surface_height]` in meters. `at` is the center on the floor. `yaw` rotates in degrees; at yaw 0 the long axis is x and the front points toward lower z. Optional colors are `material` for wood and `cloth` for a bed. `head_end:negative|positive` chooses the pillow end, default negative.

For a bench at `[-1.36,9.4]`, dimensions `[1.62,.46,.45]` and yaw 0, **the footing is in front, not at its center**: z = 9.4 − (.46/2 + .155) = **9.015 m**. The extra bed-edge allowance is .165 m. For nonzero yaw, offset along the front direction v = (sin(yaw), −cos(yaw)) on x/z. `plan` reports the required mark when it fails.

    {
      "id": "sari",
      "path": [{"t": 0, "at": [-1.36, 9.015]}],
      "acting": [
        {"t": 0, "act": "ready", "face": "left", "target": "bangku"},
        {"t": 0.6, "act": "sit_down", "face": "left", "target": "bangku", "seconds": 0.85},
        {"t": 1.6, "act": "seated", "face": "left", "target": "bangku"},
        {"t": 2.9, "act": "stand_up", "face": "left", "target": "bangku", "seconds": 0.9}
      ]
    }

- Untargeted `ready` uses the floor. Targeted `ready` keeps the support mark/direction before and after transition. Do not abruptly switch supports while feet are locked; stage an intervening step.
- Finish transitions before adding an event or cutting. Walk to the mark first; support applies during the pose interval. `plan` rejects a wrong furniture type, invalid pose endpoints, excessive seat height or a short bed, and a sliding mark.
- Review flags inconsistent pose/support across a same-world cut. Only use `continuity_reason` for intentional elapsed time. Check silhouettes, shoes, pillows, mattress edges, hands and occlusion. Side/three-quarter sleep staging usually reads better than end-on; ensure a chair back does not hide the contact.
- This is 2.5D illustration, not a universal collision/furniture solver. Intersecting objects may still need separate staging. There is no automatic prop grip, blanket wrapping, free rolling in bed, jumping, or generated VO.
- Old poses remain unchanged. Select these per actor and shot. The motion demo is silent so motion can be judged independently.

    python main.py motion-demo --episode jeda
    python main.py plan --episode jeda
    python main.py review --episode jeda
    python main.py stills --episode jeda
    python main.py render --episode jeda --proxy

After watching, follow `approve → render → validate --decode` in the README. `examples/movement.py` contains the full source example. *Lonceng di Pematang* is unchanged.
