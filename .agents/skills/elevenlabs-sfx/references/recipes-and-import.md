# Prompt recipes and local import

## Manual ElevenLabs controls

Open **Playground → Sound Effects**. Start with automatic length when the event and tail are more important than a target file length, or set a duration when needed. The documented generation limit is 30 seconds. Use **Looping** only for a bed you intend to repeat: never for a scream, clue, step, or impact. Try the visible default for **Prompt Influence** first; change it only to solve an observed mismatch. The [Playground guide](https://elevenlabs.io/docs/eleven-creative/playground/sound-effects) describes variations and downloading from History. Pick **48 kHz WAV** for non-looping effects if offered. The [format and prompting reference](https://elevenlabs.io/docs/overview/capabilities/sound-effects) lists WAV for non-looping effects; retain MP3 if that is the only download for a loop. Converting MP3 does not restore fidelity. Model output, exact repeat counts and the controls available on a particular account are not guaranteed.

Before generating, have the operator check current credits, usage limits and permission. Before release, check the [Sound Effects terms](https://elevenlabs.io/creative-terms) and [current plan](https://elevenlabs.io/pricing) for the intended use, including monetization, attribution and distribution of raw assets. Log source, filename and any attribution. Do not assume credit cost, automatic rights, or that a file may be redistributed as a kit asset.

## English copy-and-adapt prompts

Add only scene-specific details. Keep text compact (the [Playground FAQ](https://elevenlabs.io/docs/eleven-creative/playground/sound-effects) lists a 450-character prompt limit). The edit, not the prompt, decides the exact cue time and invented dramatic pauses. Prompting will not guarantee a clean recording.

| Use and useful constraint | Copy-ready prompt |
| --- | --- |
| **Wordless scare scream: dry attack.** Trim to the real attack; make the listener's distance in the edit when needed. | A single sudden wordless gasp turning into one short terrified human scream. Natural strained breath and uneven falloff, dry close perspective, clear attack and quick cutoff. No words, music, doubled voices, echo or distortion. |
| **Echo integrated.** Choose this when one file is enough; no clear second caller. | One short wordless frightened scream heard by a listener at the mouth of an empty timber stairwell. Clear first cry, then two much softer wall returns that lose their high end and fade. No words, other callers, music or background crowd. |
| **Separately controllable tail.** Prefer echo/reverb of the *selected dry take* in local editing so timbre matches. If generated as a separate texture, reject any new intelligible cry or distinct attack. | Tail only: a subdued diffuse echo already dying away in a vacant timber stairwell. Soft reflections fading naturally into room air, no direct scream, fresh attack, distinct call, words, other movement or music. |
| **Bird as a one-shot.** Pick the species and time of day only if they belong to the place. Keep it isolated, not a dawn chorus pasted into suspense. | A lone small bird calling once from the far edge of a tropical bamboo stand at first light, heard from a shaded footpath. Brief airy distant note, soft outdoor falloff. No foreground flutter, chorus, people, speech or music. |
| **Village bed or forest bed.** Looping only here; layer rare distinct calls separately so they do not recur mechanically. | Quiet dusk outside a rural timber house: diffuse air through leaves and sparse steady distant insects, lightly sheltered porch perspective. Soft natural texture, seamless steady bed. No featured calls, footsteps, voices, music or dramatic swell. |
| **Forest bed variant.** Match vegetation and listener position to the shot. | Still understorey at night after light rain, diffuse leaves moving gently above and very faint distant insects. Continuous low-key forest air from the trail, no distinct drip, footsteps, sudden wildlife calls, voices or music. |
| **Hinge/door Foley.** Match leaf motion and material; use a separate latch take for exact contact. | A worn wooden door easing open on one dry iron hinge, heard an arm's length away on a sheltered porch. Uneven timber-and-metal creak that stops as the door stops. No slam, latch snap, footsteps, speech or music. |
| **Footstep Foley.** Align individual steps to visible contact when sync matters. | One soft sandal footfall on slightly damp packed earth beside a village porch, close ground-level perspective. Muted weight, a short earthy scuff, then floor quiet. No additional steps, voices, music or background rain. |
| **Restrained impact.** Put the usable attack on the actual change, not in front of it; keep ringing on a separate row if you need control. | One abrupt compact thud like a heavy wooden panel striking its stop, with a soft creaking body and a short damped decay. Close and tactile, not huge; no anticipatory whoosh, sharp squeal, repeated impacts, voice or music. |

**Psychological silence is not a prompt.** Fade or remove only the bed that masks the next story sound, retain the purposeful clue or room detail, and let the reaction have time before returning to normal ambience. Do not add a rising effect in advance if it gives away the reveal.

## Bind a selected take to a cut

1. Open the current picture cut and `build/plan.json`. Write down the exact shot and frame, and convert to absolute **edit** seconds (assembled frame / FPS), not story clock or shot-local seconds. In local audio editing, measure the desired onset in the source file, including any initial lead-in. Keep the untouched original separately if you need alternate edits.
2. Save the selected file, e.g. `episodes/<id>/audio/porch-door-creak-01.wav`. Paths in `treatment.json` are episode-relative; use `audio/` plus a short stable filename, no URL. Keep narration/dialogue in its existing `vo` workflow; a **wordless** scream used only as an effect is `fx`, not a spoken line. Use `ambience` for beds; extend or loop them locally only after auditioning the seam, then use the edited file.
3. The snippet below is a JSON fragment **to merge**, not a replacement for the treatment's shots or other existing audio rows. Here, frame 168 at 30 fps is 5.600 s. The creak onset is at 0.080 s in this illustrative source; trimming that lead-in places it on the marked frame. `duration` is time played **after** trimming; the source must have enough material and the result fit the episode. `gain` is dB; adjust with picture, never copy the figure as a requirement. Fade the tail only if useful.

```json
{
  "audio": [
    {
      "file": "audio/porch-door-creak-01.wav",
      "role": "fx",
      "start": 5.6,
      "trim": 0.08,
      "duration": 0.92,
      "gain": -9,
      "fade_out": 0.08
    }
  ]
}
```

If pre-attack material is essential to the action, use `start = event time - (source onset - trim)` and verify it does not disclose the beat early. For a **picture-locked stinger**, don't use this earlier-start trick: use the existing [stinger contract](../../../../docs/horror-sound-direction.md), including a mono/stereo PCM16 48 kHz WAV with attack at the trimmed head, no fade-in, and its actual later evidence frame. Check encoding before using a provider WAV as a stinger; sample rate alone does not establish bit depth. Position an offscreen call using the existing directed mix if needed, and check mono playback as well.

```sh
python main.py plan --episode YOUR_EPISODE
python main.py review --episode YOUR_EPISODE
```

When mixing a real authorized take, play the cut before and after the cue at normal phone volume. Check direction, transient, believable tail, intelligibility, and whether the cut still works with the effect muted. If you make an export, use the ordinary approval/export flow and `validate --decode`, then listen to that actual decoded version for surprises; no provider audition or license check is implied by these commands.
