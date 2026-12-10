# A continuous camera take for one meaningful beat

For a steady advancing eye and an opaque, occlusion-aware flashlight, see the [walking POV extension](walking_flashlight.md).

Use an unbroken view when the audience should **discover** something without an
edit: read a held phone and look up to a real object; start on a detail, pull
back into a lane and let a line redirect attention; hold on a listener and
follow their glance. This is optional. Keep a simple composed frame or a
motivated cut when it tells the beat better. Do not move for every sentence
or unhide an event before the audience should experience it.

## Author marks and one camera path

In `treatment.json`, set `take.stages` on a single shot. Match the camera keys
one for one and explain each stage's purpose (`detail`, `reveal`, `redirect`,
`track`, `hold`) and intent. One shot remains one continuous clip, even with
several marks. The renderer shapes eye, aim yaw/pitch, lens and screen position
with bounded continuous-velocity curves. The values meet at the marked times;
there are no edit inserts or camera noise. Repeat the same pose/lens and
target placement at separated times for a real hold; do not use
`camera[].ease: "hold"`. In this mode the spline owns transitions; ordinary
non-take camera keys and existing `zoom`, `pov` and `direction` behavior is
unchanged.

- Use a constant eye and change the lens for an **optical zoom**. Translate the
  eye to reveal the real gap between foreground and background (**dolly** with
  parallax), optionally change the lens too. Lens values are the kit's
  projection units, not millimeters or crop percentages.
- A stage may use its normal world `look` point or name `target`:
  `{"kind":"prop","id":"pelita_teras"}` or an authored `part`;
  likewise an illustrated `actor` with `anchor:"head"` or `"chest"`.
  `screen:[x,y]` places that aim point in the portrait at the mark. Targets
  are sampled at marks, **not** attached every frame; add more deliberate
  marks for a moving subject. The tool does not automatically stage the film.
- Don't combine a take with `direction`, `zoom` or a black shot. Take plus
  `pov` is supported: the physical eye is always the staged observer, so
  author translation on their path and keep the seed camera's eye constant.
  With a held item, pin the observer's world `heading`. Existing hands keep
  their initial orientation relative to the translating eye, not the newly
  aimed screen; use the regular `show` and `reveal` interval to lower the
  complete grip. This is illustrated hand staging and canvas projection,
  not whole-arm 3D IK or a physical prop handoff. No automatic phone shape,
  phone-only shortcut, or generated dialogue.
- Check the held object is read before the turn, lowered before it exits,
  and the next target was not visible too early. For a held POV that starts
  a film, state why the observer is implied or anonymous, or orient them
  in an adjacent shot when required by the existing screenplay opening gate.
  The camera recipe does not waive that gate.

## Bind a redirect to an authored event

Attach a `cue` to the receiving `redirect` stage. The previous camera key
marks when that move starts; it must be on or after the trigger within 0.65 s.
Check the actual curve and leave a readable settle or treatment-appropriate
reaction hold. Choose one clock source:

- `{"kind":"beat","at":2.125}` for an explicit beat, e.g. enough time has passed
  to read 23.50 on a phone. This is not a measurement of speech or reading.
- `{"kind":"caption_word","caption":0,"word":0}` for an explicitly timed
  caption token, e.g. “Di” in “Di rumah ini”. Zero-based indices.
  Estimated karaoke doesn't count as an exact cue.
- `{"kind":"line","id":"place_intro","offset":0.24}` for an offset within the
  existing bound screenplay cue or locally timed `dialogue.json` line.
  Measure the offset in the approved imported take if a particular spoken
  word matters. The kit does not listen, dub, transcribe, or infer word times.
- `{"kind":"gaze","actor":"raka","action":1}` for the actor's actual timed
  `look`. Use the same named `target` on that action and on the camera stage,
  and author the visible glance or `head_keys` toward it. A target tag alone
  fails; the review samples head motion and direction, not audience empathy.

`hide_before:true` on a cued redirect safety-checks the named target's
**projected center** outside picture before its disclosure frame. It is not an
occlusion/pop-in switch or proof that every edge is concealed; do not use it
for a feature deliberately blocked in-picture by physical scenery. Inspect
the decoded film, and keep the existing ghost and first-experience gates for
protected reveals. A `target` should remain visible at its stage; allow an
intentional edge crop via `allow_crop` or choose a specific smaller part.
Check that the path stays off the ground/known walls and does not skim
arbitrary furniture. Geometric checks do not inspect every occluder or
determine whether a turn is artistically motivated.

## Runnable examples

```sh
python main.py init --episode phone_take
python -m examples.three_take_story --episode phone_take
python main.py plan --episode phone_take
python main.py review --episode phone_take
python main.py render --proxy --episode phone_take

python main.py init --episode ribbon_take
python -m examples.three_take_story --episode ribbon_take --variant exterior
python main.py plan --episode ribbon_take
python main.py review --episode ribbon_take
python main.py render --proxy --episode ribbon_take
```

The night proof looks from a held phone to a real mounted lantern. The daytime
proof changes eye position by more than four meters to reveal the lane, then
reframes its house on “Di rumah ini”. That line is a timecoded subtitle,
not audible VO. The structured review records stage points, focal position
and cue timing under `takes`. For a final release, follow ordinary approval,
render and full-decode validation.
