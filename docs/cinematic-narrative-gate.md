# Cinematic narrative production and script gate

The story is an experience, not an illustrated description. Start from what a viewer can witness, what each character is trying to get, and what changes when they act. The same kit works for mystery, practical documentary, quiet drama, comedy, adventure, and others; do not copy one film's folklore, point of view, hook shape, duration, or narration ratio.

For new story-driven productions, use `python main.py init --episode kota_baru --living`. This enables the cinematic, [dramatic causality](kausalitas-cerita.md) and [living-scene](adegan-hidup.md) gates. The `--causal` flag remains available without the additional performance audit. The earlier `--cinematic` flag still selects the cinematic gate without requiring the causality declarations. The older init/demo path and published episodes without the option retain their previous contracts. Adding `narrative.json` or `script-review.json` also enables the new gate; keep the project flag so accidentally omitting a sidecar cannot disable it. There is no skip/force flag.

## Start before designing shots

1. **Choose the audience promise and perspective.** Write a concrete question, conflict, joke, behavior, error, or observation. Give the person a reason to care that is not the narrator telling them to. Need not start with a flashback, a face, a title, a shock, or a question read aloud. Keep story clock distinct from edit order: see [the screenplay workbench](storytelling-workbench.md). Use a cold open, earlier memory, uncertainty, multiple POVs, or progressive reveals when they earn their space; do not make them defaults.
2. **Run the scene before placing a lens.** For every scene, name what the audience should experience, what **each** participant wants, what changes, and what leads us to the next scene. Decide what the audience knows, what the character knows, what s/he wrongly suspects, and what is not known. The scene does not have to disclose every detail. If the scene only paraphrases a paragraph of VO, combine it, remove it, or give it a witnessed action or reaction.
3. **Give the beat to one lead channel.** Who makes a decision? What changes in the room or in another person's face? Can a door click offscreen, a glance, gesture, contradiction or beat of silence do the work better than words? Supporting channels can work with the lead. Choose what a narrator contributes across the sequence, rather than judging its length or using the voice only at the beginning. Keep an intentional silence cue long enough for the reaction and don't let the next line cover it.
4. **Direct the narrator across the whole film when the style calls for a companion.** Voice can actively connect relationships, motive, elapsed time, locations, atmosphere, cultural context, memory, changing conviction or the journey through several beats. Speak as someone involved, not as a running caption. Never make the narrator repeat what the camera just showed or is about to show unless a different inference adds something. Offscreen dialogue often gives the frame to the listener. Keep soundtrack effects in the existing sound plan, not in spoken text or support tags.
5. **Write the scene as conversation, not exposition.** A line is something a person does to another person: offer, stall, keep face, look for permission, avoid a question. Ask what they would not say directly. Read the whole exchange with its pauses; a fragment can be complete in context. Avoid regional caricatures or forced slang. Verify dialect, cultural use, and the accuracy of references with someone who actually knows the context if a production depends on these. The language field describes the writing; it does not select a synthetic voice.

## Narration as a companion

Choose what relationship the audience has with the narrator. Some films need a steady companion who reshapes how the viewer understands each turn; some need one or two selective perspectives; some use no narrator. None is better by counting seconds or words. Write the voice over the **whole arc** before checking each line for redundancy. Even a heavily narrated passage can work when picture, body, location, ambience and voice do different jobs.

- **Opening:** Anchor us in a place, personal habit, a cultural context, or an unsettled relationship. Do not promise the next sound, action or reveal in advance.
- **Development and escalation:** Return when a new concern, consequence, elapsed interval, motive, memory or contradiction changes how we understand what is taking place. Carry a connective thread the viewer couldn't see. Keep the performance active during useful voice rather than waiting for it to finish.
- **Dialogue and silence:** Yield to the actual interaction, physical evidence, named source or a reaction that needs time. This can last several beats or a whole scene. Silence is a choice, not something to fix with an arbitrary line; return if the story now benefits from perspective.
- **Handoff and resolution:** Bridge meaningful gaps in time or place, or let a small reflection reframe the ending. Not an explanation of the last image and not a promise of a twist. A dialogue or image ending can stand on its own.

When you want the editorial report to help look for a recurring voice, add `"approach": "companion"` to the existing `screenplay.json.narration` object alongside its mode and voice. This is not a cue, a render option, or a pass criterion. `"selective"` indicates limited intentional voice; omitting the field keeps old behavior. A film with `"mode": "none"` does not declare a voice approach. Use existing `narrative.lines[].purpose` and `adds` to state the contribution (e.g. sense or atmosphere via experience, local beliefs via context, motivated compression through transition).

In `narration_edit`, look at actual cue positions/playback, their opening/development/resolution role, and any `companion_prompts`. The report can point to a named authored turning beat without narration when that role is not yet present in a companion story. It skips protected, dialogue-led and explicitly quiet beats; any cited evidence frame is an editorial locator, not safe insertion time. If you chose to leave the beat without voice, keep it that way. Counters and stage labels are descriptive, not scores. No minimum appearances, quota, heuristic insertion, speech recognition, or extra approval step. Older scripts and narrator-led scenes are not penalized for the form they chose. Check the existing first-experience, the separate living-track and silence checks, and the actual playback as before.

## Actual data contract

The existing `screenplay.json` owns scene/beat/cue IDs, chronology, relationships, who learns a fact and how, reveal order, setups and payoffs, spoken words, delivery, frame and caption bindings. Add one `narrative.json` at the episode root. `schemas/narrative.schema.json` is the exact field set.

- **Each scene:** `id, experience, wants:[{actor,goal}], turn:{before,after}, handoff, perspective:{mode,reason[,actor]}`. Modes include observational, limited, subjective, omniscient and ensemble. Limited and subjective need an actor in the scene; the next scene may choose another. Use `withholds` for facts not yet released by the end of the scene. If the next edit is earlier in the story clock, `timeline_bridge` needs an authored orientation (sound, image, transition, or line that actually explains the change). For the last scene the handoff can be an aftertaste, decision, or final image.
- **Each beat:** `id, lead, reason, rhythm`. Lead maps to the screenplay channel: `visual → image`, `action/reaction → body`, `dialogue/offscreen_dialogue → dialogue`, and `environment/sound/silence/narration` as written. Indicate `picture_facts` that are truly disclosed by the shot, and `hints` that suggest rather than settle a registered fact. Every released fact must have picture evidence or a performed line that asserts it. For sound-led beats use the existing `sound_binding` to a real locally imported non-voice cue. The picture may show a response instead of the source.
- **Each performed cue:** `id, placement, purpose, adds`. Placement is `onscreen`, `offscreen`, or `narrator`. Narrator purpose is context, memory, experience, interiority, reflection, transition, or unseen information; choose a dialogue purpose for other speakers. If a line shares a fact with the neighboring picture, explain the separate inference in `repeat_reason`. Exact repetitions are still blocked. A pronouncing guide `{word,guide}` must refer to written words in that cue and does not become part of the recorded text. For silence, hold a real image and don't schedule another performed cue through it.
- **Each performing voice:** `speaker, identity, register[,context]`. Use the existing cue `delivery` for emotional intent, pace, volume, intensity, emphasis, hesitation, breath, pauses/interruptions and response, without changing the words. For voice only from outside frame, don't rig a mouth. For imported speaking actors use existing cue, recording and optional manual viseme bindings. Narration may be absent entirely.
- **Optional spoiler guard:** `{fact, target:{kind:"actor"|"prop",id}, when:"hold_to_reveal"|"early", reason, hints:[{beat,reason}]}`. Make an early reveal a deliberate choice and say what replaces mystery as the viewer's dramatic question. For a withheld target, don't stage the actor, make the prop a focus, or assign visual evidence to it before the actual release frame. An early partial clue needs a declared `hints` beat, not an accidental early reveal. Presence/IDs and scheduled frames are checkable; the kit cannot tell whether a viewer recognizes a shadow or sees a tiny background prop.

**Forward ellipses and later narration.** [Story time and narration](story-time-and-narration.md) uses existing scene and beat clocks to declare time skipped on a cut, bind a readable change and carry a consequence. Give later narrator cues genuinely new information or inner perspective instead of re-announcing the story. A long real-time scene or quiet stretch remains a choice.

**Opening handoff.** The [place → people contract](pembuka-tempat-dan-tokoh.md) keeps optional location narration and a title over the world, then checks that the character introduction lands on real performance. An authored cold open or POV may deliberately use a different order.

## Two editing moments, two authorities

**Script before animation.**

```sh
python main.py narrative --episode kota_baru --draft
# Read build/narrative.json: scene plan, knowledge ledger, line read-through,
# VO redundancy and "basis". Revise sources and rerun; use the generated
# build/script-review-template.json to author script-review.json, not to auto-pass.
python main.py narrative --episode kota_baru --draft --action approve --by "Actual reviewer" --note "What was checked and why the draft is ready."
```

Author `script-review.json` against the reported SHA-256 `basis`, with `schema_version:1`, your actual `reviewer`, and one structured decision for each criterion under `criteria`. The keys and prompts are in the report: hook, coherence, dialogue, character, VO, emotion, tension, reveal, visual, transitions, payoff, ending, culture. Each decision is `{status:"pass"|"revise"|"not_applicable",basis:[ID,...],notes:"What I checked"}`. Only dialogue/VO are not applicable when that channel is absent. Read dialogue and narrator cues in actual speaking order; write one `readthrough` entry per performed cue `{cue,status,notes}`. No one gets a pass after a declared revision until source and review agree. Do not copy a generic approval or say the owner approved if they didn't. The CLI validates evidence IDs and coverage, **not** the reviewer's artistic conclusion.

The repair loop is part of the work, not an automatic rewrite. Use reported `revision` fields to change actual scenes/beats/words or their placement, repeat the read-through, and sign the new fingerprint. For the one mechanically safe change currently supported, `narrative --action repair` previews a caption's horizontal whitespace correction when words and authored interval are already identical; `--apply` applies only those changes. It never paraphrases a character or automatically certifies revised writing. Changes to the source or the review invalidate the corresponding older approval.

**Decisions and topic transitions.** For pivotal actions and choices, the [causality contract](kausalitas-cerita.md) reuses the screenplay’s direct causes, then checks audience presentation, genuine sources, and performed topic shifts. The reviewer checks what was routine, why this person acts now, and what changes.

**First experience before narration.** Use [the first-experience contract](voice-first-experience.md) to bind original image, effect, or dialogue and reserve its timing before VO. Check disclosed facts and actual cue overlap, not just whether a line exactly repeats stage directions. The bound gate also distinguishes an allowed new context line from a later recap.

**Picture before release.** Add actual treatment/shot and cue bindings. `plan`, non-rendering `review`, and `narrative` check the current sources. `stills`, `storyboard`, `contact-sheet`, `render --proxy`, `approve`, final `render`, and `validate` enforce the opt-in script gate and the bound picture/voice checks. The existing technical storyboard/preview/approval/hash/validation steps are still required. Camera edits do not necessarily change draft signoff, but can fail bound checks or invalidate the final picture approval. This is a production CLI contract, not protection from manually changing source code or falsifying ownership of local review files.

```sh
python main.py plan --episode kota_baru
python main.py narrative --episode kota_baru
python main.py review --episode kota_baru
python main.py storyboard --episode kota_baru
python main.py render --episode kota_baru --proxy
# Actually watch and revise. Then approve, render, and validate --decode.
```

## External voice preparation

`python main.py narrative --episode kota_baru --action export` writes `build/voice-external/current.json`, with one clean text file per performer and a separate `performance-notes.md`. Draft export can use `--draft`. Give an external performer/ElevenLabs only the clean words and optional appropriate separate direction. This command does not generate audio, call a provider, upload files, adjust someone else's permissions, or claim exact phoneme timing. Put your actual recordings in the episode's `audio/` and bind them through the existing treatment/screenplay fields. Caption `timing_only` is a disclosed silent rehearsal, not voice. An audio-only cue needs a real bound external recording before picture preview.

## Exercises and boundaries

`python -m examples.narrative_rehearsals --episode NAME --kind room|trail|weak` prepares sources after init; it never fabricates a sign-off. `room`: relationship-driven Indonesian drama, offscreen Ibu/onscreen Mira, no narrator. `trail`: English-language brief narration adds a private tactile memory, earlier-beat flashback and deliberately withheld figure; the reveal and final choice rely on the image. `weak`: a narrator repeats what viewers see; the gate catches the duplication and leaves the source for an actual targeted revision.

**Companion rehearsal:** Start a new `init --cinematic` episode and run `python -m examples.voice_companion --episode NAME`. Read through the opening memory, the private motive during action, the unannounced reply and call, a held reaction, and the late change in perspective. `--opening-only` on a separate new episode produces a valid comparison with editorial prompts, not a failure. The example has original nonvoice ambience and whistle-like Foley, **no spoken dialogue or narrator voice**. Use the ordinary script/picture approval flow before rendering.

Reports describe schedules, not speech recognition; they do not grade cultural authenticity, pronunciation, suspense, originality, the "correct" proportion of voice or the creative quality of a film. Exact text and fact comparisons cannot catch every paraphrase, unstated clue, or visible prop in the background. A reviewer checks the script, then the cut. A measured genre film may choose long quiet holds; a narrated memoir may choose extended VO. Both must give those choices real work.


For cast with an apparition rig, the bound gate also checks [concealment, brief glimpse and climax staging](hantu-samar-dan-reveal.md).


For a recording that spans picture cuts or a clue that must stay in the same hand after a reverse, use the
[cut sound and prop continuity contract](kontinuitas-suara-dan-prop.md). Authored true source, a listener’s
assumption and the audience disclosure are separate records.
