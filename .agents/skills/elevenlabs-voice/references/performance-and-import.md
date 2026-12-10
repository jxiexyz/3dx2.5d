# Natural performance and local import

## Eleven v4 setup (for the authorized operator)

In ElevenLabs, use **Playground → Text to Speech → Eleven v4** when visible; this path is not Sound Effects. Cast a suitable, already authorized voice, not a clone of a real person. A conversational Indonesian speaker near the character's age and region matters more than sliders. Keep a consistent voice per role and record or generate each speaker separately. For a connected thought, rehearse across neighboring lines for context, then keep only the final agreed words.

| Requested starting point | What to do |
| --- | --- |
| Model `eleven_v4`; Indonesian `id` | Choose Indonesian if the interface exposes a language selector, otherwise feed natural Indonesian and audition. The [model list](https://elevenlabs.io/docs/overview/models/) lists Indonesian. In the documented [Create speech request](https://elevenlabs.io/docs/api-reference/text-to-speech/convert), `language_code` is an optional, endpoint/model-specific setting (unsupported codes may be ignored), not a KitKampung field or universal control. There is no API call in this recipe. |
| Stability `0.50`, Similarity `0.80` | Starting auditions for the matching visible controls (50% / 80%), not kit defaults or guarantees. Back off similarity if it makes the take less natural. Keep the selected voice consistent across lines. |
| Style `0.15`, Speed `0.85`, speaker boost on | Requested reference preferences, **not v4 settings to force**. The [Eleven v4 guide](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/eleven-v4) lists Stability and Similarity as standard and says Style and Speed are unavailable. The [generic voice settings schema](https://elevenlabs.io/docs/api-reference/voices/settings/get) includes speaker boost but that does not establish it as a supported v4 control. Do not suggest changing models just to expose those values; direct the delivery and place pauses in the edit. Clone Strength is a different control for eligible Professional Voice Clones, not a replacement for speaker boost. Do not create a clone for this workflow. |

The [official audio-tag guide](https://elevenlabs.io/docs/help-center/product/core-capabilities/text-to-speech/how-do-audio-tags-work-with-eleven-v3-and-v4) documents bracketed tags for v4 and v3, including `[whispers]`. Try `[softly]` or `[quietly]` at specific moments where a voice should drop; pronounce the rest normally. Tags depend on the voice and may be ignored or sound exaggerated. Start with short, speakable clauses and a period; use `...` where there is a genuine incomplete thought or held breath, not as an exact timer. v4 does not support SSML; measure the real result. Audition village names and code-switching with a local speaker where possible, and never assume a generic Indonesian voice gets Sundanese right.

## Read-aloud examples (fictional)

Descriptions are for the operator; only text in the last column is pasteable as an audition. Do not hand off a performance note as part of the spoken script. Open neutrally when that feels natural; let a softer tag recur only in meaningful shifts, not in every sentence.

| Beat / delivery | Clean spoken text | External audition copy |
| --- | --- | --- |
| `antar_nasi` · young narrator, ordinary conversational Indo. Opening adds a personal memory, not a description of the porch shot. | Waktu aku tinggal di Kalirejo, Ibu selalu nyisain nasi kalau aku pulang telat. | Waktu aku tinggal di Kalirejo, Ibu selalu nyisain nasi kalau aku pulang telat. |
| `teras_laras` · character, to her brother. Genuine question, not presenter voice. Leave room for his eye movement. | Kang, kok kuncinya di luar? | Kang... kok kuncinya di luar? |
| `teras_deni` · character, quick dry reply, locally fitting address only. | Teu apal. Coba ketok dulu. | Teu apal. Coba ketok dulu. |
| `kunci_ibu` · returning narrator, uneasy interior motive after the key is seen. Adds information, doesn't name a danger. | Aku pengin manggil Ibu. Tapi kalau bukan Ibu, dia jadi tahu aku di sini. | [softly] Aku pengin manggil Ibu... Tapi kalau bukan Ibu, dia jadi tahu aku di sini. |
| `suara_di_pintu` · let the actual knock be heard first. The unseen character's line is the cue; hold the listening reaction. | Jangan ditutup. | [whispers] Jangan ditutup. |
| `esoknya` · later reflection after intentional quiet. | Besok paginya, aku beli kunci baru. Bukan buat pintu depan. Buat kamar Ibu. | [quietly] Besok paginya, aku beli kunci baru. Bukan buat pintu depan... buat kamar Ibu. |

If a Kalirejo voice rehearsal mentions a pocong explicitly, use it as an audition **outside the cut** or place new perspective **after** the visible reveal when it still adds something. Naming it a moment early or simply retelling the image after the fact both fail the point of [first experience](../../../../docs/voice-first-experience.md). A threatening spoken line is dialogue even when whispered; a wordless cry, echo texture or door sound belongs on a separate effects track as appropriate. Use the dry identity as continuity; reserve a short local echo for a particular source/room only if it reads without an explanation.

## Local KitKampung binding

Prefer lossless WAV for the raw take where the account offers it; use a local 48 kHz PCM WAV for editing/import, keeping the authorized original. Converting a lossy source does not recover what was lost. Keep raw names with role/cue/take, e.g. `bu-ranti-ranti-jawab-02.wav`. Do not share raw voices or licensed output without the applicable permissions.

Measure the actual words, room and tail. If the desired onset is 0.24 s in the processed take, source `trim:0.24` puts that onset on absolute edit `start`. To preserve an intentional 0.04 s breath before it, keep `trim:0.20` and put the row 0.04 s earlier; only do this where it doesn't hide a clue. Remeasure after processing. Durations play **after the trim**. Use the picture edit clock, not the story clock. Keep one audio row across a scene’s camera cut.

Example: in a 30 fps cut where shot `jawab` starts at 3.10 s, the first word starts at 3.60 s (absolute frame 108). The line begins at shot-local 0.50 s, and the source is trimmed to its first wanted sound at 0.24 s. In a cut where exact picture alignment matters, choose the actual frame and derive both times from it.

Merge this into `treatment.json`; paths are under the episode's `audio/`, never absolute paths or URLs. Index 0 means the first audio row across **all** roles, not the first `vo` row if other tracks precede it.

```json
{
  "audio": [
    {
      "file": "audio/bu-ranti-ranti-jawab-02.wav",
      "role": "vo",
      "start": 3.60,
      "trim": 0.24,
      "duration": 2.0,
      "gain": -6
    }
  ]
}
```

For a visible mouth, use the actual cast ID and authored shapes in `dialogue.json`. Match clean words and interval to the screenplay cue. These are example line-local mouth keys to adjust against the selected speech, not a phoneme transcription.

```json
{
  "schema_version": 1,
  "lines": [
    {
      "id": "ranti_jawab",
      "shot": "jawab",
      "speaker": "bu_ranti",
      "text": "Iya. Biar jalanmu kelihatan.",
      "start": 0.50,
      "end": 2.49,
      "source": "external_vo",
      "audio_cue": 0,
      "visemes": [
        {"t": 0, "shape": "wide"},
        {"t": 0.23, "shape": "rest"},
        {"t": 0.50, "shape": "open"},
        {"t": 0.88, "shape": "small"},
        {"t": 1.20, "shape": "wide"},
        {"t": 1.75, "shape": "rest"}
      ]
    }
  ]
}
```

In the authored matching `screenplay.cues[]` row, set `"playback":{"kind":"external_vo","audio_cue":0,"viseme_line":"ranti_jawab"}`. For narrator/ghost voice offscreen, keep the matching normal `narrator` or `offscreen` placement, omit `viseme_line`, and don't animate the visible listener. Use the clean subtitle copy; only supply [word timing](../../../../docs/subtitles.md) if measured. [Dialogue mouth keys](../../../../docs/dialog-dan-npc.md) and [cross-cut takes](../../../../docs/kontinuitas-suara-dan-prop.md) have the actual limits. The kit reads a silence envelope, not phonemes. Check a true whisper may be below the silence gate; adjust per-line `silence_db` after listening, not from subtitles.

```sh
python main.py narrative --episode YOUR_EPISODE --action export
python main.py plan --episode YOUR_EPISODE
python main.py narrative --episode YOUR_EPISODE
python main.py review --episode YOUR_EPISODE
```

Complete the ordinary genuine sign-off, proxy, approval and export before `validate --decode`. Listen to the rendered cut on a phone, including the quiet line, SFX cue and cut to a listener. If testing only non-speech fixtures, report binding and timing checks, not voice quality.
