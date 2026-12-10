# Intelligent Storytelling, Screenwriting & Dialogue Workbench

Kampung Senja's optional writer-to-picture module. It helps a writer make decisions and catches contradictions in what was written. It does not generate a story, simulate a test audience, grade originality, or edit the film for you. The actual authoring file is `screenplay.json`; `story.md` remains your human-readable story. Use either this module or the legacy `editorial.json` per episode, never both.

## Agent playbook

1. **Resolve the story, not the format.** Write a specific person, place, trouble, desire, obstacle and cost. Decide what the audience can hope to discover or feel. Fill the brief, make each character's voice and social relationship distinct, and write the ending image before adding scenes. If the premise could be set anywhere with anyone, replace two abstractions with observed, culturally plausible behavior.
2. **Choose the hook for the promise.** Anomaly, emotion, visual absence, conflicting intent, dialogue, sound, a question or a motivated cold open are all valid. Start with a readable reason to look or listen. A small familiar detail made wrong tends to earn stronger curiosity than a generic warning. Often 1–3 seconds is enough for one short-film anchor; do not force a close-up, title card, violence, or a cliffhanger just to hit a number. Answer or deliberately transform the promise.
3. **Choose or combine structures as needed.** A clean setup/conflict/resolution can fit a single short choice; an investigation may need clues plus reinterpretation, and a slow-burn can place denial before confirmation. Three or five acts, Journey/Circle, escalating threat, flashback/reverse/parallel, an unreliable recounting or a circular ending are optional descriptions, not fixed timing or scene-count rules. Treat a twist as an earned change of interpretation. For ambiguity, write what definitely happened, what remains unknown, and two credible readings grounded in existing evidence.
4. **Write causes in story time, cuts in screen time.** Before typography or color, write each beat as “because this, therefore the person chooses …; but …”. Put cues of knowledge, state, location, relationships and object ownership in the ledger where they become true. A flashback can show a cause later in the cut, never later in the causal world. Build scene objective, conflict, emotions, cast and rules deliberately; enter once the situation has tension, leave when the useful information or choice has changed.
5. **Choose the best channel for each beat.** A blocked body, distance, a hand failing to reach, an unchanged seat, a kettle going quiet, a prop reveal or a returned look can do more than a line. Dialogue can carry relationships directly; a companion narrator can keep connecting choices, context and emotional perspective across the film. Put each back in its place when the original sound, reaction or a silence is more immediate. Choose the style and read it from hook to ending; see [narration as a companion](cinematic-narrative-gate.md#narration-as-a-companion). A withheld clue is not an arbitrary delay; use reveal frames and reaction beats to change interpretation. For horror, ordinary actions can make one anomaly felt; let consequences build instead of adding louder repetitions or gratuitous shocks.
6. **Hear the characters before directing them.** Read aloud at the intended age, relationship and register. Use the Indonesian pronoun/vocabulary the person would actually choose, including a regional word only when it belongs. People interrupt, hesitate, leave thoughts unfinished and sometimes do not answer. Do not explain what both characters already know. Avoid imitation of a formal newsreader, over-literary phrasing, or deliberately robotic short sentences.
7. **Block action, then choose a camera.** Use the established location, truth, choices and emotions to decide when to move closer, when to stay away, what is still concealed, and when a reaction matters. Use `direction`, `zoom`, `pov` or camera keys as genuinely supported by the renderer. Provide the real actor/part ID and the proof frame; inspect staging and visual legibility, not only the numeric camera target. Never add movement merely to satisfy the existence of a shot.
8. **Review as an editor.** A checklist in the report prompts you to check story clarity, voice, suspense, credible choices, earned payoff, pace, framing, culture, originality, and production feasibility. Run the production checks, then watch the decoded frames and read the lines aloud. Change the weakest few beats first. Keep one meaningful revision note and confirm it with the revised evidence instead of polishing adjectives or treating warnings as an audience score.

### Original conversational models

Dialogue example: Ibu says, “Yang kiri buat kamu. Masih anget.” What she really wants is for Mira to stay a while; the extra cup and a beat of silence carry it. Mira replies, “Kirain Ibu udah tidur.” She sits rather than explaining that she missed home. Keep the inferred intention in performance notes, not in the subtitles.

Limited narration example: “Kupikir itu pita yang kupasang tadi. Baru pas berhenti aku sadar, yang di tiang masih ada.” An intimate recollection can name knowledge *then* versus *now* without narrating every physical movement. Only use this line if that contrast is shown or otherwise earned. A documentary voice distinguishes observed facts from reconstruction; an unreliable voice declares speculation where appropriate. Never output stage directions as words to be spoken.

## Quick start, from a blank episode

    python3 main.py init --episode cerita_baru
    cp templates/screenplay.example.json episodes/cerita_baru/screenplay.json
    python3 main.py brief --episode cerita_baru --draft

The optional draft is an annotated starting example, not a required plot. Replace the premise, actors, facts, questions and locations. A draft may omit all shot IDs, evidence times and line timings. The draft checks structure and writes organized advice, clean export text and optional human performance notes. It does not claim there is already a film.

Then author the actual `cast.json`, `worlds.json` and `treatment.json`, and bind them from the screenplay:

    python3 main.py brief --episode cerita_baru
    python3 main.py screenplay --episode cerita_baru
    python3 main.py storyboard --episode cerita_baru
    python3 main.py review --episode cerita_baru
    python3 main.py render --episode cerita_baru --proxy
    python3 main.py approve --episode cerita_baru --by "Reviewer name" --note "Watched preview; checked the beats, performance and actual cuts."
    python3 main.py render --episode cerita_baru
    python3 main.py validate --episode cerita_baru --decode

The bound `brief` compiles a real plan and adds relevant reviewer lessons if previously verified and authorized for reuse. `screenplay` can regenerate the detailed workbench reports without changing story files. `storyboard` renders actual episode frames from the same camera, world, pose and any timed mouth cues; required geometry errors block approval. A screenshot is one check; approve only after watching the proxy. Text or timeline changes invalidate the source hash, storyboard, proxy and approval. The verified master is 1080×1920, 9:16; no title scene is inserted. Old episodes without this file retain their own workflow.

## What to author and what it checks

| Section | Authored data → real check |
| --- | --- |
| `brief` | Premise, audience, character goal and stakes, genre, setting, perspective, theme, promise, emotion, duration, hook, structure and ending. The catalog selects relevant advice and alternatives; it does not pick a story for you. For 30, 60, 90s, 3, 5 or 10 min and longer productions, the timing report compares the actual frame count with the stated target. There is no prescribed shot duration. |
| `characters` | Stable IDs, personal history/trait, want/fear/vulnerability, conflict, speech register, changing arc and relationships. Actual cast, shot participants, listener IDs and the knowledge ledger use the same IDs. Abstract wants and quality of acting still require editorial judgment. |
| `scenes` | Physical world, `clock` (story seconds), time of day, cast, objective, conflict and predominant emotion; optional motivation, location detail, entry cut and exit note. `shots` follow the rendered cut exactly, with each staged actor and world verified. Dialogue participants can be offscreen, but need a character card and cast entry if bound. `time_of_day` is authored direction; the kit does not infer the palette from that prose. |
| `beats` | `id`, time offset `at`, earlier physical causes `because`, action, meaningful `change` and primary channel. Choice/cost, reveal/setup/payoff, state change, sound/camera notes, and the visual evidence extend it. Nonlinear edits use real earlier causes even when viewed later; each scene's world offsets strictly increase. |
| `questions` and `facts` | Open one central question and any secondary threads deliberately. Each opens and closes once; connect the end to a cause. `set_up` points at an earlier clue and is required for a transformation/ambiguous or major twist ending. Give ambiguity at least two alternative readings in `bounds`. Facts start known to specified people/audience or start hidden. A beat's `reveal` schedules what the audience discovers; declared spoken claims cannot leak it early. |
| `learn`, `relies_on`, and `states` | Witnessing or a known person telling can give a character a fact; `infer` appears in the report but never makes a guess certain. Track physical/notional state fields (an object held, a changed relationship, an injury, a world rule, a choice) with exact `before`/`after` ordered in story time. A supernatural rule or metaphor remains the writer's job to establish and support with evidence. |
| `evidence` | Existing world/actor/authored prop (including actual part), real shot-relative sample and hold, text for the reviewer, optional visible action or minimum frame footprint. Rounds onto the exported frame timeline checked by the existing storyboard/QC. The engine catches projection/action mismatch, not whether a human understands the symbolism or a tree obscures it. Use decoded playback to check occlusion, color, legibility and camera motive. |
| `cues` | Dialogue or narration with speaker, optional listener, clean line, delivery intent/emotion/intensity/pace/volume, optional pauses/breath/hesitation/emphasis/eyeline/face/gesture/subtext/reaction. Assert facts you want checked, distinguish explicit guesses, schedule real shot-relative text, and set `caption`, `audio_only` or `written_only` accurately. Overlap takes two explicitly paired speakers and a feasible display/audio plan; a named interruption must be close to actual onset. |
| `sound_binding` | For sound-led beats, point to a real local treatment audio row using its index/`role` (`fx`, `ambience`, `music`) and prove timing at the sample frame. A sound note by itself is not rendered. Use a visible/silent channel for silent rehearsals. Music and sound design remain part of the regular local edit. |

Use the actual schema `schemas/screenplay.schema.json` for the accepted fields. Review's audience/character knowledge tracking works from *declared fact IDs*, not natural-language inference or transcript reading. Keep prose saying what the action tries to accomplish, and name the actual persistent state changes that would cause continuity problems; the tool cannot discover undeclared objects, emotional truths, historical facts or accidents by itself.

## Voice: import only

The clean exports in `build/narasi-bersih.txt` and `build/dialog-bersih.txt` contain spoken words only. `build/speaker-export.json` lists the current per-speaker dialogue text; `build/performance.md` has performance directions and timing separately. Send only the words you want read to your own external recorder, e.g. ElevenLabs. The kit has **no TTS, API, provider, automatic recording, automatic phoneme extraction, or upload**. Never mix cues such as “whisper”, “pause” or silence directions into clean text/captions.

Import the recording under the episode's `audio/` directory and place it as `role: "vo"` inside `treatment.audio`. Set cue `playback: {"kind":"external_vo","audio_cue":0}` using the real local track index. The checker verifies the planned line fits the imported placement; a matching optional `viseme_line` must exist in `dialogue.json` for the same actor/shot/words/frames and the same recording. Articulation remains manually timecoded, and the existing local PCM gate only suppresses closed-mouth intervals for actual silence; no asserted phoneme precision. Use `timing_only` for a silent draft or timed mouth rehearsal; don't claim it's audible. An external narration voice can be third-person or documentary; a character's limited first-person/reflective/internal/unreliable voice is checked against what they knew. Retrospective narration declares its telling clock.

For `display: "caption"` author one matching `treatment` caption with the same clean words and start/end after frame quantization. Do not read performance notes as dialogue. Check caption against props/close faces, consider reducing words, or let an image do the work. Sound/music cues are distinct local assets, not things the narrator has to read. Manual pacing and lip-sync still need review with the actual file.

## Independent production examples

    python3 main.py init --episode contoh_horor
    python3 -m examples.screenplay_stories --episode contoh_horor --kind horor --draft
    python3 main.py brief --episode contoh_horor --draft
    python3 -m examples.screenplay_stories --episode contoh_horor --kind horor
    python3 main.py brief --episode contoh_horor

Repeat with a new ID and `--kind drama` for the family drama. *Simpul di Palang* is a 10.53 s visual horror in a dark forest, using a real world marker, authored evidence geometry and a held apparition shot. *Yang Kiri Buat Kamu* is a 13.00 s family drama in a lit bilik house: two cups, two different speakers, the empty seat and a deliberate sit. Both are original silent products. The latter demonstrates natural Indonesian dialogue texts, timed captions and optional manual visemes without recorded voice. No reference media or generated music/voice is shipped.

### Implementation and honest limits

- **1–6, 13–17**: genre/structure/hook libraries, authored theme/choice/change, physical chronology, character identity and state, cause-linked questions/clues and bounded ambiguity. No automatic storytelling, factual verification, aesthetic rank, or guarantee of retention/“scariness”.
- **7–12, 19–20**: clean text vs separate performance/action and provenance, timed lines and pause estimates, screen frames, imported external voice/FX placement, optional existing visemes, caption checks, and duration totals. Runtime counts authored cues; not auto-transcription, acting direction synthesis, or audio understanding.
- **18, 21–24**: actual scene/shot bindings, evidence via real camera/runtime, review and revisions, validated report exports, existing feedback/approval mechanisms, tests, draft template and two end-to-end examples. Manual author notes and culturally specific behavior are not reinterpreted by a model.


For a new story production, start with `init --cinematic` and the
[Cinematic narrative and script gate](cinematic-narrative-gate.md). The gate
adds scene intent, channel choices, reveal/placement checks, an explicit
read-through and external voice exports to this same screenplay source;
do not invent a second set of scenes or lines.
