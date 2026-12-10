# Direct the sound of a horror scene

Horror sound is a change in what the audience can hear or how they interpret it, not the number of effects. Decide what is normal in this place first: moving air, a pump running, distant rain, a step on wood. Let **something specific** change that sound, or let its absence become noticeable. Use a distant uneven note, filtered texture, or a little sustained pressure only if the scene needs it. An abrupt effect can work at rare, earned moments; the sight or original sound should arrive before the explanation.

## Choose the experience, not a preset sequence

- **Normality and clue.** Start from believable ambience and Foley. Place a loose board or offscreen call in a direction the place supports. Give the real clue ownership of its moment. Don't use an ominous score to identify a source ahead of the story. Use [first experience](voice-first-experience.md) and [continuous external takes](kontinuitas-suara-dan-prop.md).
- **Unease.** Try subtraction, distant movement, sparse supernatural texture, restrained dissonance, or a low rumble if it belongs to the scene. An optional riser can support one irreversible decision; it must not announce every scare. Avoid prolonged piercing tones, gratuitous repeats and pushing the volume. Audition on ordinary devices at a moderate level.
- **Reveal.** A quiet frame, actual contact, or one short stinger can each work. For a timed jump, bind a single effect to the existing first visible evidence frame and trim the asset to its onset. Don't stack loud files or use a stinger at every ghost encounter.
- **Aftermath.** Hold on the reaction; use a short damped ring only if the shock needs a trace, or return to a changed ambience. For literal silence, author a gap in the applicable audio rows. An ambience dip is not silence if speech or Foley continues.
- **Voice.** Imported dialogue and a returning companion narrator can carry horror. Protect clarity, don't sacrifice the clue, and let the action/reaction order stand. Keep any ElevenLabs or other authorized external recordings on the earlier local import route. No speech creation, upload, or recognition is added.

## Existing audio rows plus optional direction

Sound comes from local files under the episode's `audio/` with permission for the intended use. Choose actual field/Foley recordings, fitting effects selected via the [ElevenLabs SFX skill](../.agents/skills/elevenlabs-sfx/SKILL.md), or other sources permitted for the project. Placeholder test tones are not production assets. Each `treatment.audio` row still owns absolute **edit** seconds, trim, duration, fade and gain. The optional object below lives in the same `treatment.json`; `audio` refers to the zero-based row index, not a second source:

```json
"sound_direction": {
  "intent": "Keep the familiar place audible until the character stops to listen.",
  "voice_duck_db": 5,
  "cues": [
    {"id":"dry_reeds","audio":0,"function":"ambience","intent":"Normal air remains familiar."},
    {"id":"board_tick","audio":1,"function":"clue","pan":-0.35,"intent":"Place the separate wood sound off left."},
    {"id":"shape_at_gate","audio":2,"function":"stinger","reveal":"see_gate","intent":"One short hit with the visible change, not in advance."}
  ],
  "dips": [
    {
      "id":"hear_the_gap",
      "from":{"shot":"wood_insert","t":1.2},
      "to":{"shot":"reverse","t":0.6},
      "dB":-18,
      "attack":0.18,
      "release":0.28,
      "intent":"Subdue only the background while the actual object sound leads."
    }
  ]
}
```

- **Function** names your choice: `ambience`, `foley`, `clue`, `unease`, `supernatural_texture`, `riser`, `stinger`, `impact`, `aftershock`, `music`. No hidden preset library plays for these names. `pan` is fixed stereo balance, not 3D sound or movement that automatically follows the lens. Check it against the framing and mono playback.
- **A stinger is special:** choose a later screenplay picture/body/environment beat with genuinely visible evidence. Start its FX row at the exact frame on the assembled edit. Frame 217 at 30 fps is 7.233333… s, or sample 347,200 at 48 kHz. Use an original/authorized local PCM16 48 kHz WAV, mono or stereo, with explicit duration, gain no higher than −6 dB and no mixer fade-in. Shape the attack in the take. Earlier/later scheduling, a duplicate preroll, a measured slow onset (start within 4 ms of the trimmed file), or an attack that overlaps planned speech fails preflight. The existing apparition and first-experience checks still govern what is shown or heard first.
- **Dips** ramp down and back between shot-local frame positions; the end is exclusive. They affect only music/ambience and rows tagged as non-essential pressure/rise/texture/aftershock, not the clue, stinger, Foley or VO. Overlapping dips apply the strongest attenuation, not an accumulating penalty. Bed fades are control-rate; the stinger delay stays sample-based.
- **Voice protection** defaults to a 5 dB dip on eligible beds around actually imported declared speech. Set `voice_duck_db:0` to opt out. A purely captioned line doesn't duck anything. An ordinary non-screenplay project can author a `role:"vo"` clip on the existing timeline. These are authored time windows, not speech detection.
- The directed final mix uses a −6 dBFS limiter without makeup and `validate --decode` checks digital sample peak against −3 dBFS after AAC. This is not a certificate of loudness, hearing safety or headphone level. Use moderated gain and listen on a typical phone. Legacy episodes without sound direction keep their original mixer.

## Bring a chosen effect into the ordinary production flow

Use the [ElevenLabs SFX skill](../.agents/skills/elevenlabs-sfx/SKILL.md) for cues, auditioning and the exact `treatment.audio` import fields. Then run the episode's normal plan and review. The sound report lists bound frames, samples, source onset and dip windows. It does not establish that a take sounds natural or is cleared for release. Use the ordinary proxy, [final picture approval and decode check](review.md), and listen on a phone at a moderate level. Test fixtures are not effects to copy into a film.
