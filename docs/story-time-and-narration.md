# Story time, edit time, and returning narration

**Fifteen minutes means fifteen minutes from the first frame to the last.** Those frames can cover an afternoon or several trips through a day. The screenplay scene `clock` and each beat's `at` are **story** seconds. Shot durations, evidence frames, music, ambience, effects, caption times, and imported recordings live on the **edit** clock. Do not add four hours to the treatment, duplicate travel, or use a speech cue as a substitute for something that happens.

Decide what actually mattered in the time you are considering skipping. If the consequence is more interesting than the wait, leave on a choice or an incomplete action; come back where its consequence or the situation is different. Keep a recognizable point of reference. Stay in real time for a moment that needs to play whole. A puzzle of flashbacks still uses the existing `scenes[].timeline_bridge` for backward orientation. Do not force a time jump, insert a title card, or write “Later…” into every story.

## Declare a substantial forward edit

In `narrative.json`:

```json
"ellipses": [
  {
    "from": "dekat_rumah",
    "to": "malam_tiba",
    "elapsed_seconds": 14400,
    "carry": "malam_tiba",
    "signal": "lighting",
    "voice_cue": "pilih_tinggal",
    "reason": "Skip settling in; return to the same porch after it becomes a place to stay."
  }
]
```

- **From/to** are the outgoing scene's last beat and the adjacent incoming scene's first beat in **screen order**. The incoming beat must bind a proof frame in the first pictured shot, not a black card. **Elapsed seconds** is the difference between those authored story markers (14,400 is four hours). The bound report gives the exact cut frame, edit interval between evidence frames, and time unshown. That interval includes the time seen around the cut; it is not a promise that the minute changed precisely on a particular frame.
- **Carry** names an incoming consequence causally linked back through existing screenplay `because` IDs. Keep possessions, doors, story state and geography coherent. The existing continuity checks still run. A same-world gap over 0.85 m for the same returning actor must be grounded in the receiving shot's `continuity_reason`, not waived merely because time has passed. Check how/why an actor got there; the kit does not simulate the skipped time.
- **Lighting** compares the adjacent shots' *effective* renderer palettes, including night mode, not scene labels. Show a surface, horizon or practical lamp whose change actually reads. **Place** requires the two shots to use distinct rendered world definitions with meaningful geometry configuration, not two IDs for the same scene. Clothing and changed states can be authored as supporting evidence and manually reviewed; they are not automatic ellipsis signals. Select an actual substantive visual change, do not try to meet a number with a hidden background.
- **Voice cue** is optional. A new line near the landing image can bring time/place, memory or reflection. A cue on the outgoing scene can start before and carry over the cut only as one real local imported take with the existing `timing.end_shot` contract. A reflection well after landing is fine and should be left unattached to the cut. A verified, empty wide landing can carry brief new narrator context without inserting a performer. Ordinary static/narrator-waiting action and first-experience overlap are still checked.
- Authors can skip minutes with a match or hard cut, palette and ambient change, then use a motivated line or no line at all. An undeclared forward gap of at least one minute beyond the visible edit gets a read-through reminder, not a new legacy blocker. Returning to the ongoing timeline after a marked flashback is not itself a new time skip. The structured declaration is enforced during draft and picture preflight. A declared location/lighting signal is configuration evidence, not proof of what is legible in pixels. Check the actual picture cut.

## Narrator is not opening-only

For a chosen [companion narrator](cinematic-narrative-gate.md#narration-as-a-companion), shape the perspective from opening through the developing choices, transitions and ending. A useful sequence is not limited to the initial introduction or a single time jump. Review later motives, memories, dialogue handoffs, reactions and changes in place. A short line can tell us what a character couldn't bring themself to say, share a detail from another time, or change how we understand the scene. Give it `context`, `memory`, `experience`, `interiority`, `reflection`, `transition`, or `unseen_information` and record what it **adds**. Read the `narration_edit` report for the later cues and their real placement. Don't add a quota or fill purposeful silence simply because there is a gap.

- **Adds something:** picture holds on the same porch, now night. Cue: “Empat jam kemudian. Biasanya aku udah cari alasan buat balik ke kota.” The time relationship is specific; the habit adds a private contrast no porch can show.
- **Does not add anything:** “Sekarang halaman gelap dan pelita masih menyala.” The image has that.
- **Ruins a moment:** announce a sound, watched action, or approaching character before the audience experiences it; or say the same thing again afterward. Use [first experience](voice-first-experience.md) and keep the clue and reaction audible. Later placement does not make a recap useful.

Place local ambience, real Foley, captions, and any external take in **edit seconds**. In a 900-second film an ambience at 891 s belongs to the last nine seconds; it does not go at story-clock 14,400. Import external recordings separately. No human speech or alignment is generated. Scheduled VO with `timing_only` can demonstrate the text and edit only; it does not verify delivery or gain against a recording.

## Exercise the actual workflow

```sh
python main.py init --episode pelita_waktu --living
python -m examples.time_bridge --episode pelita_waktu
python main.py narrative --episode pelita_waktu --draft
python main.py plan --episode pelita_waktu
python main.py narrative --episode pelita_waktu
python main.py review --episode pelita_waktu
```

Read the script and record the actual draft review before using the normal storyboard/proxy/approval/render flow. This is a 17.9-second rehearsal with subtitle timing and locally authored ambience. There is no speaking voice. From a separate new episode, use `--bad clock|light|carry|recap` to see a failure, or `--bad silent` for a valid version whose cut does not need VO. There is no mandatory disclosure frequency, no audio generation, and no runtime inference of natural dialogue or spoiler paraphrases.
