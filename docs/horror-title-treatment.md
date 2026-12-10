# Prominent horror title and optional tagline

Place an optional title on an establishing picture rather than inserting a title card. Author the title and tagline in the language of your film:

```json
{
  "text": "Jalan Pulang",
  "start": 0.14,
  "end": 2.24,
  "style": "horror",
  "size": "large",
  "subtitle": "Sebelum Magrib"
}
```

Put this object at `treatment.shots[].title_overlay`. Choose a quiet patch around the upper-middle of the frame so the title does not hide a clue. The large Creepster layout defaults to saturated red (#ef3639) with a dark outline. An explicit `color` still overrides it. Keep the title to one or two short lines. Size is `classic` unless explicitly set; the old horror title and plain serif overlay otherwise render the same.

The optional `subtitle` is a small, warm off-white title tagline directly below the actual title letters. Use a few words, not voice-over or a second title. It wraps to at most two safe-width lines and fades with the title. It is not a speech caption: `shots[].captions`, word timings, speaker labels, SRT, and VO exports are unchanged. The release preview contains original local ambience, not a recorded voice.

Check a frame at peak visibility at 360px phone width, check that both lines disappear at the same cut, and confirm that spoken captions remain separated. See [place-to-character openings](pembuka-tempat-dan-tokoh.md) for timing and [the bundled font license](../kampung/assets/fonts/README.md) for Creepster.
