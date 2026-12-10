---
name: elevenlabs-sfx
description: Design, prompt, select, and import ElevenLabs Sound Effects for KitKampung scenes, including wordless horror screams and echoes, bird calls, ambience, Foley, and scare impacts. Use for effect cue plans or matching downloaded takes to picture, not dialogue, narration, or Text to Speech.
---

# ElevenLabs sound effects for KitKampung

Turn a picture beat into a specific sound brief and an editable local cue. Read [prompt recipes and import](references/recipes-and-import.md) for copy-paste prompts, controls, and a checked `treatment.json` example.

1. **Spot the cut.** Watch the current cut with its original sound and mark the shot, frame/FPS or exact edit time, purpose, source, listener position, the important onset, and room for decay. Decide which sound the audience should notice first. Use silence or a quieter bed rather than another effect if that makes the scene stronger. A single offscreen bird, a genuine hinge creak or a scream behind a wall should not sound equally close.
2. **Write the effect, not the story.** Give one copy-ready English prompt per independently editable stem. Name the source/action/material, place, distance or obstruction, texture, number of events if important, and the attack and decay. Exclude competing music or intelligible speech. Isolate a dry scream if the echo or perspective needs separate control. Do not paste the full script or reference media into a provider.
3. **Hand off the prompts unless authorized to generate.** The human operator can use ElevenLabs **Playground → Sound Effects**, not Text to Speech or a voice clone. A request for this skill or for prompts alone does not authorize sign-in, submission, credit use, purchases, sharing, or an API call. Without separate authorization, return the cue plan and prompts; don't auto-run a provider or swap in invented synth effects as if accepted.
4. **Pick a take against picture.** Compare the available variations in-context at normal phone volume; reject plastic tone, altered species/room, pre-echo, clipping, unwanted syllables, or a bed with an audible loop seam. Dose loudness with contrast, not huge peaks. Preserve speech and real clues. Regenerate only if a specific fix is needed and the operator has authorized it; don't chase endless variants.
5. **Import only the selected, permitted file.** Save it under the relevant episode's `audio/`. Use `treatment.audio` to place the measured source onset on the chosen edit frame; keep external spoken tracks separate. Use [existing horror direction](../../../docs/horror-sound-direction.md) only when needed for bed dips, declared clue/foreground balance or a sample-aligned picture stinger. Check both sides of cuts and the finished phone-size mix; technical checks do not replace listening.

Return the cue sheet (source, perspective, trigger frame or time, prompt, picked file/trim, and rights still to verify), or the edited episode files when eligible audio is supplied. Distinguish planned, imported, technically checked and actually auditioned.
