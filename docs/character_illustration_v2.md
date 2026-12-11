# Organic illustrated actors (opt-in)

Use this for a new production that needs adult-proportioned organic line art,
soft cel planes, and one coherent drawing through camera yaw. The actor stays
editable Python illustration, not a raster image or a 3D body/head. No renderer
defaults or previously authored cast are changed.

## Start with one character and one held shot

- Start a normal episode with `python main.py init --episode new_story --renderer threejs`.
  Use `--living` for a production that will follow the full editorial gates.
- In the local `cast.json` row keep `rig: illustrated`, `height` in metres, and
  author identity, skin, shirt, trousers/skirt/shorts, shoes, face shape, hair and
  any layer allowed by the cast schema. Opt into this drawing:
  `"illustration":{"version":"organic_v2","frame":"balanced","head_size":1.0}`.
  Choose slender, balanced, broad or soft silhouettes; `build` and
  `portrait_age` are separate. A haircut, color or occupation does not imply
  the person's body type. Use real-world references and stage-specific
  proportions instead of changing an actor's scene scale to fix a crop.
- The same optional `illustration` record can be used in a local NPC blueprint.
  `python main.py npc --episode new_story --blueprint npc.json` first proposes
  cast records and sheets; `--apply` appends, never replaces identities. Youth
  and older examples vary features and scale: this is not automatic infant
  anatomy, arbitrary clothing deformation or a learned actor generator.
- Add blocking in `treatment.json` with a measured actor `path`, `heading`
  (world degrees, +z = 0), `contact: terrain` and the existing `acting` events.
  Use `head_keys` for bounded neck yaw and `expression_keys` for eyelid/brow
  tension, mouth at rest and pupil direction. Start it at shot time zero and
  space keys at least .12s apart. E.g.
  `[{"t":0,"mood":"neutral"},{"t":0.72,"mood":"concerned","strength":0.6,"gaze":0.25}]`.
  Allowed moods: neutral, concerned, relieved, alert, sorrow, focused.
  `gaze` is normalized within the eyes; it is not an autonomous gaze solver.
  An actor should have a clear physical target or reaction. Do not make all
  actors emote, gesture or blink together.
- Add lip timing through the existing local `dialogue.json` shape cues or
  imported/authorized recording workflow. Facial expression and mouth tracks
  coexist, but an authored viseme owns the actual mouth opening. It is neutral
  off-cue, in a rear view, or when the face is too small to read. There is no
  TTS, external inference, automatic phoneme alignment or provider call.
- Use the real lens/height from the world and check the five angle families in
  native stills. Profile and rear-quarter come from live yaw geometry and
  independently placed features, not mirrored frontal art or two visible alpha
  silhouettes. Left/right ear, iris, nose, hair silhouette and collar have
  separate coordinates as the view changes. High/low views use real metric
  projection of the joints; the head contour is still a stylized drawing, so
  avoid claiming face-sculpted pitch, nose shadows at extreme elevations, or
  a full 3D reflection.

## Shared physical poses and cut continuity

The existing pose and animation solver still drives the metric shoulders, hips,
head, elbows, knees, ankles and wrists. V2's cubic contours consume those joints;
contours deform at the bends with joint-local folds and asymmetric light/shadow
planes rather than circular joints. The boot's support contour follows the
world heading. Predominantly planted travel uses the current route/terrain
solver; nominal leg/arm bone lengths and grip tolerance are not relaxed.

For a known continuous shot, don't cut to hide broken movement. When a cut is
motivated, give the same actor a shared author-supplied `performance` label on
the adjacent shots, in one world, with explicit identical initial world heading
and contact/step settings. End location must match the next start to 2 mm and
the same action/pose target, head yaw and facial state must carry into the next
edit. Write the normal shot-local paths/cues: the compiler reads the combined
route/acting/head/expression tracks for the underlying rig phase only. Contact
tracks, explicit Foley/dialogue timing, and camera remain on their own real
shot clocks. This is for continuous travel or a settled hold on hard cuts,
not time jumps, world changes, half-complete transitions or arbitrary first
poses. Deliberate ellipses stay separate. Since each shot's production data and
timing remain authoritative, changing either shot requires fresh plan/review;
a contact sheet does not approve motion.

The new opt-in human `run` requires organic_v2, terrain contact, a planned path
with room to decelerate, and an optional measured .36–.59 m step interval. It is
a direct forward run, not a generic speed-up of walk: shorter planted stance,
air interval, longer swing lift, torso lean and counter-swing. Author a continuous
route and blend down at an ending mark. It is not support for reverse running,
combat, sprint simulation, generic automatic crowd locomotion or held contact
through arbitrary high-speed movements. Hard path corners still need staged
turns; no universal collision or self-intersection solver is promised.

## Actual compatibility matrix

| Existing action family | Tested name(s) | Retarget/verification status |
|---|---|---|
| Idle and terrain travel | idle, walk | Same route and held foot marks; V2 breath and weight transfer support. Native motion reference. |
| Eyeline, arms and yaw | look, call, point, hold, turn | Retained slots, neck limits, point/hold/contact and pose phase. Actor-layer regression all five. |
| Seat | sit_down, seated, stand_up | Same named seat support and foot mark; illustrated geometry rebuilt over joints. Native motion reference. |
| Ground | ready, crouch_down, crouched, crouch_up, reach_low, reach_hold, straighten, startle | Existing transition/state checks. Stance and reach traces tested; selected visible video/stills. |
| Bed | bed_sit, lie_down, sleep, wake, get_up | Shared mattress metric pose; tested painted outputs and selected detailed stills. Handle complex props/blankets manually. |
| Paranormal | haunt (apparition) | Separate rig/runtime; not a human motion migration. |
| Added | run | Opt-in native Human V2; plant/flight, support and rendered proof. |

## Produce and inspect a reproducible proof

```bash
python main.py init --episode actor_study --renderer threejs
python -m examples.character_studio --episode actor_study
python main.py plan --episode actor_study
python main.py review --episode actor_study
python main.py contact-sheet --episode actor_study
python main.py contact-sheet --episode actor_study --verify
```

The example is a silent acted village vignette followed by separate camera/pose
studies. It deliberately uses the same existing native world pipeline, in this
case real 3D berms, neighboring houses and vegetation; action timing, hue and
screen size remain authored rather than generated. During manual review watch
the whole physical transition: first/last step, wrists, body weight before they
sit, shoe heel, stop, lens, rear hair and material/skin in day and night. Review
normal moving sightlines and real prop overlap at native frame size and phone
size. Use the existing preview/approval/export workflow for actual releases.

Not full parity in all combinations: long skirts and headwear are not cloth
simulations; hair has restrained deterministic follow-through but no general
collision; wardrobe and gear remain subject to the existing support and grip
limits. Receipt does not certify lips against speech, biological ages, every
costume-angle combination, a 3D character shadow map or artistic acceptance.
