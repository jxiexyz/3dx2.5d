# Let the audience experience it first

Protect the first time the audience sees an action, hears an effect, or hears an actual character. A companion narrator can actively guide us through the film. Narration is a storytelling channel, not a transcript of sights and sounds; letting the original moment arrive first is not an instruction to use less voice overall. This rule applies to folklore, drama, and documentary in any language.

- **Anticipatory narration can work:** it supplies history, personal habit, or an unresolved question without naming what will happen. Let the audience encounter the answer.
- **Premature disclosure fails:** “Lalu si Deni bersiul” before the whistle, “tiba-tiba ada yang menjawab dari semak-semak” before that answer, or “tiba-tiba ada yang manggil dari luar” before an actual voice. Cut the line and play the real thing.
- **Redundant narration still fails after the reveal.** Moving a spoiler to the back of the same event only creates a recap. Let behavior and silence do the work. A later VO about an unseen memory, belief, or interior decision is different and can work.
- **Return to the narrator when later beats need that perspective.** Absence of spoilers is not a ban on later voice. A memory, inner choice, historical context, relationship or specific time relationship can add what picture and sound cannot. Visit [the companion read-through](cinematic-narrative-gate.md#narration-as-a-companion) to shape where the voice accompanies, yields, and returns. Check [story time and narration](story-time-and-narration.md) for a verified time-bridge example.
- **Don't speak over the important cue or the reaction.** Leave the hush intentional; no automatic narration quota or ban on words like “tiba-tiba”.

## Example edit in natural Indonesian

1. **VO:** “Waktu kecil, jalan ini hampir setiap sore aku lewati.” This is a memory; no promise of the next sound.
2. Deni walks on a rice paddy embankment and whistles. **Play that whistle.**
3. A whistle answers from the bushes. Deni stops. **Deni:** “Saha?”
4. The bushes shift slowly. **An unseen voice:** “Deni...” Don't tell the audience who it was, or announce that it is coming.
5. Deni looks toward the voice. Hold the reaction and give it a short interval without speech.
6. **VO:** “Di kampung kami, ada satu pantangan yang dulu selalu kuanggap cuma akal-akalan orang tua.” The VO adds a cultural memory without revealing the source, recapping the reply, or narrating the turn of his head.

## Declare the source; don't guess meaning from the words

Use the existing `init --cinematic` screenplay and `narrative.json` gate. In the beat ledger, add `picture_facts` for what an image actually proves. When a sound-led beat binds a dedicated **FX** in `screenplay.json` using `sound_binding`, add `sound_facts` for what that effect actually proves. A whistle can make the existence of a reply certain without establishing the identity of the person who replied. Never put an inferred identity in `sound_facts`.

For a moment that must come through cleanly, add `first_experiences` to **narrative.json**:

```json
"first_experiences": [
  {
    "beat": "balasan",
    "source": "sound",
    "facts": ["jawab_semak"],
    "literal": ["menjawab dari semak-semak"],
    "quiet_before": 0.12,
    "hold_after": 0.24
  },
  {
    "beat": "nama_dipanggil",
    "source": "dialogue",
    "cue": "panggil_deni",
    "facts": ["dipanggil_samar"]
  }
]
```

- **Source**: `picture` uses its already bound proof frame and hold; `sound` uses that beat's existing dedicated FX clip; `dialogue` names the performed character cue and uses the actual scheduled frames, including cross-cut windows. Use one short, dedicated effect clip rather than a long ambience/song to mark a first sound. Include the important reaction in `hold_after` where the edit needs it. Defaults add 0.12 s before and 0.24 s after the source.
- **Facts**: use IDs released on that beat and communicated by the specified source. If the narrator claims or speculates about the same protected fact, the gate rejects it before the source and as repetition afterward. A `repeat_reason` cannot waive this. Related but genuinely different context should have distinct fact IDs.
- **Literal**: optional exact multiword sequences from this moment, compared within adjacent story beats in screen order. Use only a phrase unmistakably about that specific event. This catches the literal examples even if a cue omits its fact ID. There is no generic keyword ban, transcription, phoneme tracking, or automatic judgment of paraphrases; accurately mark event facts and read the script.
- Automatically, new picture facts get content protection, dedicated sound-led FX get timing priority, and fact-revealing dialogue plus leading offscreen/bridged lines get priority. Explicitly declare a visual clue to protect its **time** as well. A unique narrator perspective can otherwise accompany incidental imagery.

Read the actual order before approving, with a cue sheet or an existing preview. For every performed narrator line in an explicit first-experience production, include `narrator_priority` in its `script-review.json` read-through row: `beats_checked` lists real protected beat IDs, `first` describes what the audience gets from original sound/image/dialogue first, and `adds` says what strictly new information the VO contributes. Review early foreshadowing, incidental reaction descriptions, unregistered paraphrases, and the actual exported sound. If the info isn't new, set that review row to `revise` and rewrite or remove the narration. A signature is evidence of a named review, not proof that software understands the prose.

For added score or effects, [horror sound direction](horror-sound-direction.md) can duck competing beds without changing local speech or the clue itself. Do not confuse sound contrast with a license to announce the shock.

The draft checks declared content/order before animation; the bound gate checks actual frame windows on the edited timeline. No new voice engine. Import externally recorded lines (e.g. ElevenLabs) as before. Accurate cue spans matter: the gate doesn't determine what words an unbound WAV contains, hear who is speaking, or infer distress/identity from a picture.

## Playable source example

```sh
python main.py init --episode dua_bunyi --cinematic
python -m examples.voice_first_story --episode dua_bunyi
python main.py narrative --episode dua_bunyi --draft
python main.py plan --episode dua_bunyi
python main.py narrative --episode dua_bunyi
```

The example is a captioned rehearsal with two audible nonvoice effects, **not** an actual human voice track. Use a distinct new episode with `--bad whistle`, `--bad reply`, `--bad call`, `--bad recap`, or `--bad overlap` to see the real diagnostics. Do not manufacture a review or call a silent caption an audible human performance.
