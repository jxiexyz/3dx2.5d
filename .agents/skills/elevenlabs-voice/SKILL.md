---
name: elevenlabs-voice
description: Direct natural Indonesian horror narration and character dialogue for KitKampung. Prepare external ElevenLabs v4 performance copies, select and sync authorized local takes, and use optional offline FFmpeg voice finishing. Not for sound effects, voice cloning, or running a provider.
---

# Direct Indonesian narration and dialogue

Use this skill for spoken words. For a wordless scream, bird, room bed or Foley, use the separate [ElevenLabs SFX skill](../elevenlabs-sfx/SKILL.md).

1. **Spot the voice against the cut.** Name the speaker, listener, intent, cue ID, who knows what, and the exact edit interval. If narration is a companion, let it return when a memory, unseen motive, elapsed time or changing belief helps the viewer. Leave real sounds and discoveries first; do not recap them or erase the reaction. Let a dialogue-led moment or purposeful silence stand on its own.
2. **Make two copies, not two scripts.** Keep canonical words clean in `screenplay.json`, dialogue and captions. Use `python main.py narrative --episode YOUR_EPISODE --action export` after authoring/binding the screenplay. Follow `build/voice-external/current.json` for the current per-speaker clean files and separate `performance-notes.md`. In an external audition copy only, apply brief bracketed tags and punctuation where delivery actually changes. Don't turn directions, speaker labels or SFX into spoken words and don't write audio tags back into the kit. See [performance recipes and local binding](references/performance-and-import.md).
3. **Hand the copy to the operator.** A skill request does not authorize generation, a charge, voice cloning, sign-in, an API call, sharing or uploading media. Use only a voice and recording the production is allowed to use. Keep a take for each speaker, consistent voice and mic perspective, and preserve raw audio privately. Without authorized recordings, label any preview as untaken or subtitle-only.
4. **Choose and time the actual recording.** Prefer compliant, naturally read takes over repairing bad ones with processing. Compare accent, character, pauses, whispers, words and pitch against the scene; keep meaningful silence. Edit and measure the delivered file, then import `role:"vo"`, link screenplay cue IDs and add cast mouth keys only where visible. Use [offline voice finishing](references/offline-ffmpeg.md) only as needed; preserve a dry version.
5. **Play the cut.** Verify audible words, first reveal, breath/pauses, edit bridges, mouth timing, listener reactions, phone intelligibility and mix peak. Regenerate the plan and review after any source change. Do not substitute technical checks for pronunciation, actor performance or artistic approval.

Return clean line IDs and text, a separate operator-ready performance copy, actual take paths and measured offsets when available, and the checked/pending states. Do not claim playback or provider audition when only the schema and files were checked.
