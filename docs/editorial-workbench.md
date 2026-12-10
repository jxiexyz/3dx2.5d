# Editorial workbench and visual evidence

This workflow is optional and compatible with older episodes. New stories need not resemble the demo.

1. Start with `main.py init --episode NAME`. Write `story.md` in natural story language: wants, stakes, the question that hooks, and an event/image that answers it. Use episode-local cast, world and treatment.
2. In `editorial.json` write `goal,stakes,question,ending_image` and specific tags. Beats specify `intent`, `change` and earlier causes in `because`. A payoff's `answers` must name a hook connected through real causes. This checks declared structure, not quality.
3. Bind each beat's `evidence` to a shot, local time, hold, target kind and ID. Use world, actor or prop; an actor may need its actual active pose, and an authored prop may target a part. `min_size` is the projected longest side relative to frame height. Set it for the clue the audience must read. Too small, outside safe frame, or inactive action are blockers; caption proximity stays a warning for the editor.
4. `line.mode:silent` needs no words/time. For `narration` or `dialogue`, quote words authored in `story.md` and align local start/end to evidence. This is authored timing, not recording analysis or speech generation. Imported VO is optional; captions are separate in treatment.
5. Run brief, plan, review, storyboard and proxy. The board gives true PNG evidence plus target, timing, projected location/size, issues and hashes. Watch frames and playback. `brief` flags missing work but does not write prose, create dialogue or score art.
6. Revise source framing, position, timing or shape. Source edits invalidate old plan, storyboard, proxy and approval. Editorial approval requires evidence and proxy from the same revision with the actual reviewer's name. Export and decode locally; this is not publication or a recreation of a reference film.

    python main.py brief --episode nama_baru
    python main.py plan --episode nama_baru
    python main.py review --episode nama_baru
    python main.py storyboard --episode nama_baru
    python main.py render --episode nama_baru --proxy
    python main.py approve --episode nama_baru --by "Reviewer" --note "Place, action, and clue are readable in the proxy."
    python main.py render --episode nama_baru
    python main.py validate --episode nama_baru --decode

## Evidence and lessons

    {
      "shot": "layang",
      "time": 1.41,
      "hold": 0.34,
      "target": {"kind": "prop", "id": "rambu", "part": "layang"},
      "must_read": "The paper outline, tail and string connection are readable.",
      "min_size": 0.08
    }

Set `focus` and `focus_part` if general framing review should examine the same part. The check measures projected geometry; it cannot infer sincerity, danger, cue meaning or perfect occlusion. Watch the result before claiming human readability.

    python main.py learn --episode nama_baru --beat kertas --reviewer "Reviewer" --category framing --issue EVIDENCE_TOO_SMALL --problem "The payoff clue is too small." --correction "Keep the wide and add a closer evidence insert." --reuse
    # Revise sources, plan, review and generate new storyboard; use the returned note ID.
    python main.py learn --episode nama_baru --resolve ID_NOTE --reviewer "Reviewer" --verification "The shape and string are visible in the new frame."

An initial note needs actual episode, beat, shot, target, time and frame hash. If citing an automated issue, it must exist there. `observed` is not reusable; `verified` requires a changed source, new evidence of the same target passing checks, and a real reviewer note. This is not owner approval or automated training. Another episode can see a limited verified, permitted, fresh note with one shared relevant tag and compatible target kind. Generic tags should not force reuse. Lessons are suggestions, never automatic edits. Feedback is episode-local at `episodes/NAME/feedback.json` and not part of the kit package. Stale, unrelated, unverified, unpermitted, current-episode or broken proof is ignored; never invent audience feedback.

## Build a connected prop or accessory

- In `worlds.json`, `kind:authored` uses meter `at:[x,z]`, local `anchor:[x,y,z]`, `yaw`, and optional scale/lift. Give each colored part an ID and make a `box` from lower/upper corners, a `polygon` from coplanar points or a `line` with stroke. Verify from multiple cameras, not an image overlay.
- Optional `pivot`, `axis` (y ground rotation, z local x/y plane), and episode-time `turn` keys (degrees/ease) move the real part and its evidence anchor. Intra-object depth works; intersecting 2.5D objects can still need staging.
- Cast `parts` can be polygon/ellipse accessories on head/torso/hip/near_hand/far_hand with optional views. Offsets are height fractions relative to the projected pose; +y is down. This can depict an accessory or a carried item, not a new face rig, nonhuman anatomy, free 3D rotation or automatic pickup.
- Inspect the named object, scale and limb support; see [motion](movement-library.md) for real poses.

`examples/editorial_story.py` authors a fresh blank episode. `draft` makes the kite payoff too small; review and record it. `fix` changes only the insert camera. Verify the note, then run `followup` on a separate fresh episode to see eligible reuse in its brief. Do not copy its plot, cast, props or blocking into production.
