# New objects that people can actually handle or ride

Author geometry separately from behavior. Put a new lamp, basket, small toolkit, bike-shaped vehicle or workshop mechanism in [the measured component catalog](extend_world.md); use meaningful local part/socket names and real dimensions, not a stock prop ID. Then choose the mechanics the shot needs. Do not add a route or hand motion to decoration.

| Need | Runtime path |
|---|---|
| Touch or operate a fixed lever, drawer or handle | Existing timed `gestures[].socket` reaches the measured part. Author that part's own movement, e.g. a lever rotation. Contact does not itself operate a mechanism. |
| Pick up a new rigid object, move with it and set it down | `continuity.props[].driver: hand` below. The actual object root follows the solved wrist; authors mark supports, not a second carry path. |
| Hand off between two people or script the object's exact trajectory/origin | Existing `continuity.props` keyed mode; each current holder uses the same wrist solver. |
| Bag fixed to a back or a hand throughout an episode | Existing [carry mounts](civilian_wardrobe.md). |
| Board a new two-wheeled design and ride seated | `rides` below. Supply your own measured seat, grips, footrests and functioning location/route on the ground. |

## Hold, carry, release

1. Create the object in `components.json`; put a socket on the part the character would hold. Place the component using `worlds[].instances`. Use a small rigid component with a stable orientation and a meaningful base.
2. In `treatment.json` add a `continuity.props[]` row. Set `world`, `prop` (the instance's world ID), `driver: "hand"` and `grips: [{"id":"handle","socket":"top_grip"}]`. The socket name is from the component, not an animation name.
3. Keys are shot IDs plus rendered shot-local seconds: first key on the first frame of that world with `rest`; a second key with `holder: {"actor":"raka","hand":"right","grip":"handle"}` at the same physical origin when the hand reaches the handle; an optional third key for set-down at the new support. Each `at` is the object's XYZ origin in **world meters**, not the wrist. Rest is `{"kind":"ground"}` or `{"kind":"box","id":"bench","part":"top"}`. Read the height of the actual ground or table, including its placement/path elevation. The performer needs an explicit world heading and must be staged for the whole carry.
4. The wrist reaches before pickup, stays joined to the identified point, and releases after landing. The rigid object's yaw/scale stay the same; the carry does not invent object rotations. `carry_height` optionally varies the hold relative to the chest in fractions of actor height (default −.15, range −.30 to +.09). Keep the hold low for a short object, or give taller objects enough clearance over their named support. `carry_blend` controls the pickup/release interpolation (seconds, default .36, range .24–.60). Show the actual grip and final support from a useful angle, not just a close caption about the prop.
5. `plan` checks pickup/release and valid reach, conflicting hands, safe carry continuity, and penetration of those named box tops. Reposition the actor/support if it fails. This is not arbitrary scene collision detection, two-hand finger articulation, physics/drop simulation, or transport through a cut to a different world. The older explicit keyed mode is still available for handoffs.

## Mount and ride the component you built

Use the Hybrid renderer and an illustrated actor. The shape is up to you; realistic proportions and part measurements are your responsibility. The runtime binds these names to actual geometry:

- Align the unscaled local component with **+Z forward**, +X to the rider's right, and base Y≈0. Assign names to five physically positioned sockets on real parts: saddle top, left/right handle grips and left/right footrests. Add at least two separate ground-contact points beneath the wheels. These can use any names; assign them to the roles below.
- Place the unlifted rigid vehicle in `worlds[].instances`. A treatment row identifies it by `world`, `object` and `actor`. `board: [start_s,end_s]` uses **episode seconds**, lasts .60–1.80s, and fits in one picture. Block the actor standing alongside the saddle about .27–.73m sideways, facing the direction of travel, with `contact: "terrain"` and a planted mark during the mount. Do not move the vehicle while boarding. The far foot rises first, the other foot loads, and the actor sits into the measured saddle with arms and legs retargeted; the rider owns both wrists and feet.
- `mounts: {"seat":"saddle","hand_left":"bar_l","hand_right":"bar_r","foot_left":"peg_l","foot_right":"peg_r"}` maps roles to your names. `ground: ["rear_touch","front_touch"]` names the ground sockets. Optional `lean` customizes the bounded torso lean relative to the actor's height. Leave room for the real actor's proportions/limb lengths, or move the sockets.
- `route` is a list of episode-time keys, e.g. `[{"t":0,"at":[0,6],"heading":0},{"t":2,"at":[0,6],"heading":0},{"t":4,"at":[0,9],"heading":0,"ease":"smooth"}]`. The first key matches the placed instance's world X/Z and yaw (yaw is −heading). Keep the vehicle stopped until the mount completes. Use continuous forward travel (≤12m/s) and paint a road/ground to match. Make bends with aligned route/heading keys where the road shape supports them. This is not two-wheel dynamics or active steering; avoid stairs, steep crests and roads whose wheel marks won't both be supported.
- Optional `wheels: [{"parts":["tire_front","front_hub"],"pivot":[0,0.28,0.66],"radius_m":0.28}]`: group the wheel's actual measured component parts around its local X axle. Rotation follows distance traveled divided by the **scaled** radius; it doesn't run when parked. This animates wheel geometry, not suspension, steering, pedaling or traction.
- Use ordinary keyed cameras. Keep the actor in those shots after boarding, use idle/look/hold rather than hand gestures or another body pose, and check the same vehicle and mount through reverse. Compatible ordinary cross-cuts within the same authored world do not reset the route. The current card has a seated fixed-footrest rider from board to the end of its shown route; not a dismount, ambulation-within-car, handle-control/steering animation, passenger/business logic, or a generic physics system. Tall/odd bodies and speculative vehicles that fail a reach/support check need measured layout changes or a new renderer adapter, never fake hold positions. Inspect geometry occlusion and silhouette; the validator does not know all obstacles or judge collision/comfort through the whole mount.

## Reproduce proofs with the usual CLI

```sh
python main.py init --episode lentera --renderer threejs
python -m examples.three_open_interactions --episode lentera --variant carry
python main.py components --episode lentera
python main.py plan --episode lentera
python main.py review --episode lentera
python main.py contact-sheet --episode lentera
python main.py contact-sheet --episode lentera --verify
```

Start a different episode for `--variant motor` (utility motorcycle) or `--variant scooter` (small fictional electric scooter). The examples use [typed local materials](object_materials.md); keep physical contact readable against the chosen set without changing the geometry. The three examples are original code-authored parts and are deliberately neutral, not reusable plot templates; another episode can build any new component within the supported geometry/contact constraints. For finished filmmaking use the standard story/editorial/approval/render workflow; this contract adds production data, not a new engine or approval. At phone size inspect the frame immediately before touch, the contact frame, a held view and the release; inspect the planted starting foot, midpoint, supported seat/pegs and a reverse angle on the route. A still sheet is not playback or physical-simulation QA.
