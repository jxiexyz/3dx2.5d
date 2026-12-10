# Three-word subtitles

New episodes default to `project.caption_style: "karaoke_3"`. The picture
shows at most three caption words at once: white for inactive words, yellow
only for the current word, and a dark rim for contrast. The next group
replaces the previous one rather than appending words. A group may wrap to
two safe lines; the total stays at three. Named speaker badges are omitted
in this mode. The red Creepster title and the small line directly below it
are **title overlays**, not these captions.

## Timings

Keep the authored caption as one clean sentence, even if it has more than
three words. The kit groups it automatically. Use real word starts transcribed
against an authorized local take where available:

```json
{
  "start": 0.2,
  "end": 2.6,
  "text": "Di meja masih ada beras.",
  "words": [
    {"text": "Di", "t": 0.38},
    {"text": "meja", "t": 0.63},
    {"text": "masih", "t": 0.99, "end": 1.27},
    {"text": "ada", "t": 1.51},
    {"text": "beras.", "t": 1.94}
  ]
}
```

Both `t` and an optional `end` are **shot-local seconds**. The default
highlight stops at the next onset or cue end; an earlier explicit end keeps
all three words white during a pause. Convert recording-relative timestamps
by accounting for audio trim and absolute clip placement before subtracting
the shot's start. The mouth and audio tracks are separate; subtitles don't
make a mouth move. Leave delivery notes and ElevenLabs tags in the
performance direction, not the visible caption. Words are whitespace-delimited,
with separate punctuation attached to a nearby word. No word segmenter,
speech recognition, voice generation, or external API runs.

If a cue has no word timestamps, yellow advances on **estimated** times
derived from the cue window and text lengths. `review` labels these groups
separately from authored groups. This is not audio or lip-sync verification.
For a screenplay caption bridged through a picture cut, the estimate continues
once on the overall cue time, without restarting on the cut. If exact
cross-cut word timing is needed, author adjacent shot-local cues with the
appropriate respective words and keep one continuous local recording across
the edit.

## Output and compatibility

- `captions: "burn"` draws the actual white/yellow overlay.
- The SRT uses the same capped groups and timing but has no color markup;
  `"sidecar"` writes only this plain text. Use `"off"` to leave captions off.
- Existing projects without `caption_style` retain their old classic layout.
  Set `"classic"` explicitly to keep that layout on a new episode or
  `"karaoke_3"` to adopt it on an older episode and rebuild review receipts.
- Long unbroken words that cannot fit at a readable size are rejected in
  this mode. Keep lines short and check the decoded result at phone size.

Rehearse locally, using nonvoice rain and scoop effects:

```sh
python main.py init --episode tiga_kata
python -m examples.caption_karaoke --episode tiga_kata
python main.py plan --episode tiga_kata
python main.py review --episode tiga_kata
python main.py render --episode tiga_kata --proxy
```
