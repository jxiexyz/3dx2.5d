# Keep an apparition partial until its reveal

For a new production use `init --cinematic` or `init --living` and define the ghost through `ghost` or cast as usual. Start with a credible directional sound, reaction or trace. Leave the figure out when these are enough. Do not repeat a shadow by formula, and do not force every story to show a clear creature.

## Stage it in the shot, not the rig design

Use `treatment.json → shots[].actors[].apparition` for any apparition rig, regardless of species. Actor position, facing, path and camera keep their usual contracts.

| Phase | Example | Result |
|---|---|---|
| Absent | `{"stage":"hidden"}` or omit the actor | No visible body, face or rig shadow. Let sound, eyeline or reaction carry it. |
| Brief fragment | `{"stage":"glimpse","start":0.67,"end":1.73,"fragment":"edge_left"}` | A soft-edged portion of the real silhouette inside the shot window, without eyes, a face, texture or detailed folds. |
| Full at cut | `{"stage":"reveal","start":0,"end":2.72,"entry":"cut"}` | Full rig in a deliberately framed climax. Full form does not mean an eye close-up. |
| Full within shot | `{"stage":"reveal","start":0.32,"end":2.70,"entry":"emerge"}` | After negative space the body forms through a .18s local fade. Set evidence on the first fully formed frame, .50s in this 30fps example. |

- Fragments: `edge_left`, `edge_right`, `hem`, or `distant`. The partial forms use coverage, not whole-frame blur. `distant` shows a full outline without details only if projected height stays ≤16% of the portrait frame. A tree, post, curtain, or branches can cover the actor **only when they are actual world objects**; inspect across angles.
- Start/end are shot-local, end-exclusive. Each glimpse is around .24–1.25s including easing, all glimpses together ≤2.75s, with ≥.45s between ranges. Conservative frame rounding and edit merging prevent evasion by cutting a long appearance into pieces.
- A reveal is not an auto-insert or mandatory jump. Each intentionally revealed creature gets one full window, with its own role and beat if there are several. Give a consequence or reaction.

## Bind the reveal to the story gate

Add the following to `narrative.json`:

```json
{
  "apparitions": [
    {
      "actor": "bayang_bambu",
      "climax": "di_batas",
      "reason": "Before the knot becomes meaningful, viewers see only the cloth edge. The figure becomes clear once crossing carries a cost."
    }
  ]
}
```

This supplements, rather than replaces, the narrative file. Omit `climax` and do not stage `reveal` if the form never becomes clear. A ghost never shown does not need an intent row. If one appears, give specific intent; `climax` points to a post-opening beat causally linked to earlier evidence. Its screenplay evidence must target the actor at the first fully clear frame, after fade if used. Earlier evidence can target a reaction, doorway, tie or object rather than pretending the viewer could see its face.

For a fact in `narrative.guards`, put ambiguous fragments in `beat.hints` and justify them in `guard.hints`. Do not make a hint confirm identity; character and viewer knowledge may differ. Reveal through a meaningful angle/place rather than shake, strobe, full blur or an arbitrary jumpscare.

```sh
python main.py plan --episode cerita_baru
python main.py narrative --episode cerita_baru
python main.py storyboard --episode cerita_baru
python main.py render --episode cerita_baru --proxy
# Watch, revise if needed, then approve, render and validate --decode.
```

The report gives frame/time windows. In gated projects, an on-list apparition without a staging label fails preflight; the cinematic renderer does not show an unlabeled ghost. Production stills and export cannot bypass the gate. Older ungated work and `design` may show the full design. Do not retrofit old episodes silently.

After `init --cinematic`, run `python -m examples.ghost_staging_rehearsal --episode ID --form pocong` or `--form rambut_panjang`. The examples do not fabricate approvals or generate voice. Check the sequence from absent to mid-glimpse to clear space to climax at the audience's actual size. QC checks timing, approximate scale and target, not species recognition or artistic occlusion. An authored `prop` is not automatically recognized as a ghost; use the rig or explicitly review the exception.
