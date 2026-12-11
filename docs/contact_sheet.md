# Native contact sheets without a video

```sh
python main.py plan --episode my_film
python main.py review --episode my_film
python main.py contact-sheet --episode my_film
python main.py contact-sheet --episode my_film --proof
python main.py contact-sheet --episode my_film --proof --verify
```

Every planned shot contributes its native midpoint frame, using the discrete
timeline you would render. `--proof` also includes authored screenplay or
legacy editorial beat evidence, and any opted-in `activity_view` or `set_view`
frame from that shot, optional timed `activity_view.moments` for before/contact/after, plus the selected [inhabited village proof](village_reveal.md)
when the current production introduces one. The actual still is the nearest legal frame of the
same shot; the receipt also carries the original requested time and target.
When marks land on the same shot frame, one panel carries all of them. A shot
with no proof marks still receives coverage. The command honors the project's
existing narrative gate; it does not add a review or modify an approval.

The source picture is drawn directly at **1080×1920**, not upscaled. Each page
contains up to six portrait thumbnails. It labels shot ID, episode seconds,
zero-based frame, frame in the shot, world, and a short purpose. For long
text or multiple marks consult `sheet.json`. Proof text is board metadata,
not wording or subtitles added into a film. One page holds one to six images,
so contrast separate local episodes without merging their source or approvals.

- Output: `episodes/<id>/build/contact-sheet/<source-prefix>-<mode>/page-001.jpg`
  (with more pages if necessary) and `sheet.json`.
- The receipt records the active source fingerprint, renderer, FPS, measured
  capture size, selection, still RGB digests, and emitted JPEG digests.
  Native original frame bytes are not kept automatically; use the existing
  `stills --native` or `storyboard --native` to inspect standalone frames.
- Repeating the command for the same revision and mode verifies and reuses the
  existing artifact rather than overwriting it. `--verify` performs the check
  without rendering. Use the same `--proof` option as during generation.
  If a page or receipt is altered, the tool refuses to silently overwrite it:
  keep or move that sheet directory and create a fresh one. If episode files
  changed, rebuild `plan` first; old revision snapshots remain on disk.
- Contact sheets are **still evidence only**. They do not validate motion, lip
  sync, an AV mix, audience readability of very small features, or artistic merit.
  Use the existing storyboard/proxy/named-approval steps before rendering a
  completed film. This command produces no MP4, voice, publication or approval.

Use the sheet to point to an issue: “Shot 3, frame 78: waiting bench crowds the
door.” Fix the authored source and compare the same shot and camera at the next
revision. Do not crop out the problem in the board; fix the scene or choose the
motivated new framing in source.
