# Dramatic causality: scenes grow from choices

KitKampung does not write the plot. Before blocking shots, ask what normally happens here, what each person wants, what changes today, and what their response changes in turn. Start from the characters' lives, not a line the author needs to squeeze in.

## Before and after

**Coffee and nails.** A weak version jumps from “Punten, katanya ada kopi dari kota?” to “Ada kopi mah, tapi potong kuku dulu.” In the motivated version, Ujang asks about coffee and notices Deni rubbing a sore wrist after digging. “Nyeri, Den?” Deni asks for a massage, then winces at Ujang's nails: “Aduh, kukumu, Jang.” Ujang reaches for clippers already on the table; Deni looks outside: “Isukan wae. Geus peuting.” The action earns the new subject. Let the camera show what Ujang chooses to do with the clippers.

**Crackers and a broom.** Do not make the grandchild sweep without cause and let VO explain it. Show crumbs falling from a cracker. Grandma notices the floor: “Itu remahnya berceceran.” The grandchild looks and reaches for the broom. Grandma stops them: “Eh, jangan sekarang.”

> **Grandchild:** “Ih, kan tadi Nenek bilang kotor.”
> **Grandma:** “Isukan wae. Geus peuting, pamali.”
> **Grandchild:** “Pamali kunaon?”

Grandma stops folding. Hold before the answer or cut. The question follows from two conflicting instructions. If the child disobeys, give them a specific reason and a consequence that changes the next scene. The sample's dialect and beliefs are local choices, not universal rules.

**Outside horror.** Mira intends to stop briefly. Two cups are visible. Her mother, offscreen, offers one still warm. Mira says “Kirain Ibu udah tidur” and sits. The offer and choice speak for themselves. A nonlinear edit can show someone stop, then reveal the marker they made earlier; the cause comes first **in story time**, not necessarily screen time. Silent stories may use no dialogue threads. Do not force a formula or quota.

## Authoring and review

Use `python main.py init --episode new_story --causal`. This enables the cinematic gate and `project.json: "script_causality": true`. A required causality declaration cannot be omitted silently. Older episodes and `--cinematic` remain valid. Existing projects can add `narrative.causality` and opt in with the project flag.

- In `screenplay.json`, `because` names immediate earlier causes in story time. Use `choice` for consequential decisions, not each gesture. `change` should say what became different rather than repeat the action. Keep each character's wants in `narrative.scenes[].wants`.
- Use `narrative.causality.drivers` for all `choice` rows and other key changes, at least one per episode: `beat,actor,routine,why_now,presentation,result`. Result is `information|relationship|risk|choice|material|emotion`. A choice needs an actor; a discovery or circumstance may not. Optional `consequences_in` points to later beats listing this driver in `because`. An immediate effect can be the same beat's `change`.
- For `witnessed`, `trigger:{beat,channel[,cue]}` must reach the viewer before the response needs it. `picture` uses evidence, `sound` uses timed non-VO FX, `dialogue` names a real cue, and `silence` reserves an evidence window without scheduled VO/dialogue. `established` is for a starting action or routine with no authored earlier cause. If `withheld`, the cause still happens first; explain the later screen discovery in `orientation`. `timeline_bridge` still applies when time jumps backward. Optional `at_cue` uses the acting character's speech start instead of the action's proof frame.
- `topics:[{cue,thread}]` covers actual character dialogue, not narrator or written-only cues. Adjacent different threads **within one scene** need `topic_bridges:[{from,to,source,reason}]`. Bridge through real action, sound, dialogue or silence. For an interruption, document `source.interrupt`; the source line must begin before the response, but need not finish. Existing playback/crosstalk rules apply.
- In `script-review.json.causal_readthrough.drivers` use `{beat,status,routine,first,why_now,consequence}`. What would still happen if the main plot vanished? Where does the audience get the real trigger? Why does this person act now? When does the result become visible? For `topic_bridges` use `{cue,status,notes}` after reading the lines and staging between them. `revise` blocks approval. Repeating registered facts both people already know is flagged, not universally forbidden; a joke, pressure tactic or reminder can work.

```sh
python main.py init --episode uji_mira --causal
python -m examples.causal_rehearsal --episode uji_mira --kind room
python main.py narrative --episode uji_mira --draft
# Turn build/script-review-template.json into an honest script-review.json.
python main.py narrative --episode uji_mira --draft --action approve --by "Actual editor" --note "What was checked"
python main.py plan --episode uji_mira
python main.py narrative --episode uji_mira
python main.py storyboard --episode uji_mira
python main.py render --episode uji_mira --proxy
```

`room` is naturalistic drama without a narrator. `trail` uses English memory VO, a withheld cause and a silent choice. `jump` is `room` without the bridge and fails. Examples author sources, not approval. The draft compares references and expected order; the bound check uses actual frames and cue windows. `plan` is allowed while revising, but not preview/storyboard/output without the script gate. The kit does not infer semantic topic shifts, read acting from pixels, judge delivery or decide whether motivation feels human. Review these yourself. Preserve [first experience](voice-first-experience.md); new context is valid VO, filling a causality gap or restating action is not. Import external speech only.
