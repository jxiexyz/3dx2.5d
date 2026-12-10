# Character mouths and reusable NPCs

Dialogue animation is opt-in. Older films without `dialogue.json` retain their original expressions. All human recordings are external. No TTS, upload, transcription or automatic phoneme analysis is provided.

For spoken script prep, Eleven v4 controls and optional local voice finishing, see [the ElevenLabs voice skill](../.agents/skills/elevenlabs-voice/SKILL.md). It is separate from the effects skill.

## Real recording timing; manually authored visemes

1. Write the actual words and record externally. Put the authorized file in the episode's `audio/`.
2. Put the same take in `treatment.audio` with `role:"vo"` and absolute episode `start`. Use `trim` if the wanted audio does not start at sample zero; add gain/fades in this mix track.
3. In `dialogue.json`, bind **one speaker in one shot** with local start/end and the real cast ID. `audio_cue` is the zero-based index in all episode audio rows, including nonvoice rows. For shot-local mouth action across an edit, use multiple rows referencing the same imported clip, not duplicate audio files.
4. Listen and mark the main shapes. `visemes[].t` is relative to the **line**, not the shot or audio file. Do not attempt a key for every letter. Hold useful shapes and close in pauses; inspect native footage.

```json
{
  "schema_version": 1,
  "lines": [{
    "id": "sari_menyapa",
    "shot": "teras_dekat",
    "speaker": "sari",
    "text": "Bu, aku pulang.",
    "start": 0.42,
    "end": 1.86,
    "source": "external_vo",
    "audio_cue": 0,
    "visemes": [
      {"t": 0, "shape": "closed"},
      {"t": 0.08, "shape": "round"},
      {"t": 0.35, "shape": "rest"},
      {"t": 0.56, "shape": "open"},
      {"t": 0.83, "shape": "closed"},
      {"t": 0.93, "shape": "round"},
      {"t": 1.13, "shape": "wide"},
      {"t": 1.32, "shape": "rest"}
    ]
  }]
}
```

Rendered shapes: `rest`, `closed`, `small`, `open`, `wide`, `round`, and `teeth` (subtle upper teeth for close staging). Shape changes ease over roughly 26–61ms without moving the head or torso. Optional `strength` scales opening. Keys start at zero, advance at least 32ms, and fit inside the line. The mouth follows the illustrated face at its actual angle; rear, tiny, sleeping and listening faces do not speak.

A local FFmpeg/RMS silence gate reads the **same** take. Default is −46 dBFS on the source before mix, customizable via `silence_db` from −65 to −24. It closes quiet shapes and does not detect words. Audition a whisper instead of guessing longer keys. Leakage or noise can open the gate; use a separate dry VO recording. Review flags mostly silent footage and small/rear/off-frame speakers and counts samples. Render success is not a lip-sync or occlusion certificate.

- `source:"timing_only"`: no `audio_cue`; label the result a silent VO rehearsal. Captions do not generate mouth shapes.
- `visibility:"offscreen"`: a real speaker absent from the angle, with `visemes:[]`. The mix stays present without changing the visible actor's mouth.
- Overlap is not the default. Explicitly set both lines' `allow_crosstalk:true`, with different actors and separate voice cues. One actor cannot have two simultaneous lines.
- Listen through edits and pauses. Eyeline, obstructions and appropriate conversational delivery need an editor.

For timed text rather than mouth motion, use [three-word subtitles](subtitles.md). They do not recognize or generate speech.

## Episode-local NPCs

In `npc.json`, specify role, metric body scale, face, hair, skin, costume/pattern and a few relevant distinction cues. There is no required roster. The tool does not infer gender, morality, age, jobs or status from names, hair or skin.

```json
{
  "schema_version": 1,
  "people": [{
    "id": "sani",
    "name": "Sani",
    "role": "Menunggu pelanggan terakhir di warung.",
    "stage": "dewasa",
    "height": 1.66,
    "build": "sedang",
    "complexion": "sawo_hangat",
    "outfit": "jaga_warung",
    "hair": "scarf",
    "hair_tint": "arang",
    "face_shape": "oval",
    "garment": "trousers",
    "pattern": "plain",
    "colors": {"shirt": "#7c8c81", "scarf_color": "#676879"}
  }]
}
```

Use `schemas/npc.schema.json` and `configs/npc-presets.json`. The stable stage IDs `remaja`, `dewasa` and `sepuh` mean teen, adult and older adult, with lightweight scale/detail variation rather than baby/child anatomy. Optional `build_value` overrides build. Clothing, skin, shoes and hair can explicitly set color. Use `cast.json → parts` for supported accents; see [character design](character-design.md). `short_part`, `short_wave`, `square` jaw and `straight` brows are independently selectable for anyone. New clothing/body silhouettes outside the rig options may require new art/code.

```sh
python main.py npc --episode cerita --blueprint npc.json
# Review build/npc/roster.jpg and build/npc/turnarounds/ before adding performers.
python main.py npc --episode cerita --blueprint npc.json --apply
python main.py design --episode cerita --character sani
```

The default writes `build/npc/cast-fragment.json`, a same-scale roster, turnarounds and role notes. `--apply` adds new IDs only and refuses duplicates; it does not replace anyone. An imported row is normal cast data: use it by ID in treatment, stage foot marks and world heading, then inspect pose/interaction/finishing in a real shot. Draft sheets do not change the project; applying cast changes or editing `dialogue.json` invalidates prior plan/review.

```sh
python main.py init --episode pelita_dialog
python -m examples.dialogue_story --episode pelita_dialog
python main.py npc --episode pelita_dialog --apply
python main.py plan --episode pelita_dialog
python main.py review --episode pelita_dialog
python main.py stills --episode pelita_dialog
python main.py render --episode pelita_dialog --proxy
python main.py approve --episode pelita_dialog --by "Actual reviewer" --note "Latihan timing senyap; cek mulut dan reaksi kedua tokoh."
python main.py render --episode pelita_dialog
python main.py validate --episode pelita_dialog --decode
```

The runnable sample has Raka opening dialogue, Bu Ranti responding, and Iwan as a roster NPC. It renders 9:16 without a spoken recording; the visual shape timing, pauses, and speaker changes can still be inspected.
