# Carry the take across cuts and keep props in the same hands

Let the camera stay with someone hearing a sound, cut to the source they suspect, and only then provide evidence. A prop stays with its real owner until transfer or resting contact. These tools work with any story; they are not a recreation of *Mak Sumay*.

## One external sound take

Keep authorized media in the episode's `audio/`. `treatment.audio` uses episode-time `file,role,start,trim,duration,gain,fade_in,fade_out`. Use **one** clip row spanning the edit, not two copies. A sound event starts at a 48kHz sample. The mixer does not restart the take, create speech or simulate physical sound direction. If no speech recording exists, label any audible nonvoice test accurately.

In `treatment.continuity.sounds` describe the source, listener and reveal:

```json
{
  "id": "kode_rel",
  "audio_cue": 0,
  "across": "balik",
  "source": {"kind":"prop","id":"pipa_rel","world":"pos_air"},
  "hearing": [{
    "actor":"lila",
    "as_source":{"kind":"actor","id":"bima"},
    "reaction":{"shot":"tahan","t":1.47}
  }],
  "reveal":{"fact":"plat_bergetar","beat":"sumber_asli"},
  "intent":"Start on the guard’s reaction and leave room before revealing the actual source."
}
```

- `audio_cue` is zero-based; `across` names the shot that **starts** during the active take. The audio including fades must leave program material on both sides. Use explicit `duration`. Preflight checks local input and playable trimmed range. Use real external dialogue/VO or a story effect, not speech generation or upload.
- `source` can be actor, prop or world. A prop needs its world ID. The listener's optional `as_source` can differ. The evidence frame must include the listener while the audio is active and before the reveal; do not contradict their draft knowledge.
- `reveal.fact` comes from the screenplay and is released on the named beat only. Evidence must target the actual source. Check acting, sound direction and object readability yourself. Do not name an unrevealed source in subtitles. The checker can compare IDs, not all implied natural-language spoilers.

[Horror sound direction](horror-sound-direction.md) adds optional fixed stereo balance, purposeful bed dips and a frame-locked reveal effect to the same mixer. The original continuity-based audio path still keeps one take over a cut.

To span a line across shots, add `"end_shot":"balik"` to `screenplay.cues[].timing`: `start` is local to the opening shot and `end` to the closing shot. Set `playback.kind:external_vo` and reference one take. A captioned line repeats the same clean text in each shot at the exact local interval. Use plain held text, not restarted word highlighting. Review computes reading time across the whole span; SRT can use adjacent slices.

Use `placement:"bridged"` to begin with an unseen actual speaker and reveal them later. Use `offscreen` if never seen, `onscreen` if already visible, and `narrator` for narration. A picture cut can show a reaction without changing the real source. A cross-cut cue does not duplicate shot-local viseme rows; use manual shot-local visemes when useful. Neither the subtitle nor directions analyze the recording.

## One world prop and one grip track

Author an `authored` object in `worlds.json` with stable geometry/yaw. In `treatment.continuity.props`, set local `grips` and world-root `at:[x,y,z]` meter keys, not screen coordinates:

```json
{
  "world":"pos_air",
  "prop":"lampu_genggam",
  "grips":[{"id":"pegangan_kiri","at":[-0.093,0.222,0]}],
  "keys":[
    {"shot":"tahan","t":0,"at":[0,0.82,6.29],"rest":{"kind":"box","id":"meja_dok","part":"atas"}},
    {"shot":"tahan","t":1.9,"at":[0,0.82,6.29],"holder":{"actor":"lila","hand":"right","grip":"pegangan_kiri"}},
    {"shot":"balik","t":0.6,"at":[-0.09,0.94,6.26],"holder":{"actor":"lila","hand":"right","grip":"pegangan_kiri"}}
  ]
}
```

1. Start on the world's first frame. Use actual frame times at project FPS. A state change at a cut uses `t=0` in the next shot, not an end-of-shot key in the previous one. Do not repeat a holder merely because the camera changes.
2. `rest` must not slide. Name `{"kind":"ground"}` or a fixed box part on another object. Footprint and support height are checked. A pick-up or release must use identical root positions on both sides of the holder change; move only after contact.
3. `holder` names one actor and anatomical hand, not screen left/right. The illustrated rig needs a world heading, with the grip in reach. Wrist and geometry share a grip position and arm length is kept. Short approach/release easing must not move a prop prematurely.
4. For handoff, use two distinct grips on the **same** object, a stationary root and both hand roles at transfer. Both may briefly touch, but there is one holder. A hand cannot hold two props. The holder needs to be staged in the correct world even when off-frame in an insert.
5. Use a keyed camera or actor target for tracked props. Moving-prop tracking is not integrated with the direction/zoom target solver; ordinary focus/storyboard uses the moved prop location. Watch wide, reverse and insert for visible contacts. This does not simulate full collision, free rotation, individual finger grip, ragdoll or world-to-world transfers.

```sh
python main.py init --episode uji_kontak --cinematic
python -m examples.continuity_rehearsal --episode uji_kontak
python main.py narrative --episode uji_kontak --draft
# Read the proof, make revisions, and record a genuine review; the example author does not approve it.
python main.py plan --episode uji_kontak
python main.py narrative --episode uji_kontak
python main.py review --episode uji_kontak
# Selesaikan sign-off naskah, storyboard dan proxy, lalu approve/render/validate --decode.
```

*Dua Ketukan di Pos Air* uses local metal effects, no narrator or speaking recording. Listen around the 2.20s reverse, inspect source ~5.4s, grip transfer at 7.80s and actual resting support. Negative tests reject audio ending before the cut, false listener knowledge and floating support. Omitting these fields preserves prior behavior and ghost staging.
