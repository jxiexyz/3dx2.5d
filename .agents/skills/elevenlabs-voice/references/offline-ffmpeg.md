# Optional FFmpeg finishing for authorized local speech

Start dry. Fix performance and edit before processing. On individual clips, 80 Hz high-pass can remove rumble; bypass or lower it if the voice loses body. A −30 dB threshold, 4:1 compression and +6 dB makeup are strong starting values, not requirements: raise the threshold or reduce the ratio/makeup if breathing pumps or whispers lose contrast. Test before/after at comparable levels. Add the 4 kHz presence lift (Q 1, +3 dB) only if needed; reduce or bypass if the consonants get sharp. Keep actor dialogue dry by default. Try the 23/41 ms very short echo only on that specific whisper/hantu line and only if it helps. It contains dry signal too: audition as an alternate take, not as a second identical voice layered over the original. Leave room for the tail and recheck sync. Save the raw take untouched.

[FFmpeg compressor, equalizer, echo and loudness filters](https://ffmpeg.org/ffmpeg-filters.html#Audio-Filters) are documented separately. `acompressor` uses amplitude, not dB: threshold `0.0316228` is −30 dB and `makeup=1.995262` is +6 dB. `makeup=6` would add about **15.56 dB**, not 6 dB. Quote the echo expression because `|` otherwise means a shell pipeline.

## Optional per-take prep, without loudness normalization

Prepare copies in a working directory. The sample sets a dry chain and shows an explicit scoped alternative; remove any block you don't need. Use 48 kHz PCM WAV for import. Don't bake level twice into the PCM and the kit's gain unless intended.

```sh
DRY='highpass=f=80,acompressor=threshold=0.0316228:ratio=4:attack=5:release=150:makeup=1.995262,equalizer=f=4000:width_type=q:width=1:g=3'
ECHO='aecho=0.85:0.7:23|41:0.12|0.07'
PRE="$DRY"
# Only for an alternate scoped whisper take:
# PRE="$DRY,$ECHO"
ffmpeg -hide_banner -nostdin -n -i "${TAKE_IN:-take-raw.wav}" -map 0:a:0 \
  -af "$PRE" -ar 48000 -c:a pcm_s24le "${TAKE_OUT:-take-prepped.wav}"
```

Check for overloaded source and excessive output peaks before using the copy. A compressor isn't a limiter. Choose a lower makeup, different gain or bypass instead of clipping to PCM. Local `ffprobe` can verify audio properties; the actor and cut decide whether to keep it.

## Two-pass loudness on an assembled stereo dialogue bus or delivery mix

Use **−16 LUFS integrated, −1.5 dBTP and LRA target 11** as an optional listening/delivery reference, not a compulsory threshold for every project. A dialogue bus is the combined narration and dialogue at their intended relative levels. Do not normalize individual takes or whispers to −16. Preserve headroom for ambience/effects; if both a dialogue bus and master exist, avoid applying loudness normalization twice. On an already processed bus, use the default `anull` pre-chain below. If a single authored pre-chain is still needed on that bus, set `BUS_PRE` before both passes. Do **not** apply voice EQ, compression or echo to the whole story mix indiscriminately. A decoded delivery recheck matters: resampling or AAC can create higher true peaks than the intermediate.

These POSIX shell commands use FFmpeg and Python 3, all offline. Pass 1 prints the actual normalization JSON; pass 2 extracts the five values and uses the *same input and preprocessing*. `linear=true` requests a constant gain, but [loudnorm](https://ffmpeg.org/ffmpeg-filters.html#loudnorm) may fall back to dynamic if peak or LRA constraints can't be met. If you see dynamic mode, decide whether to lower the target, rebalance to create headroom or consciously accept it after listening. All-silent or unmeasurable input is rejected as a measurement, not normalized.

```sh
set -eu
IN="${BUS_IN:-dialogue-bus-stereo.wav}"
OUT="${BUS_OUT:-dialogue-bus-normalized.wav}"
PRE="${BUS_PRE:-anull}"
TARGET='I=-16:TP=-1.5:LRA=11'
LOG=$(mktemp)
trap 'rm -f "$LOG"' EXIT

# Pass 1: measure and display the JSON without writing an audio output.
ffmpeg -hide_banner -nostdin -i "$IN" -map 0:a:0 \
  -af "$PRE,loudnorm=$TARGET:print_format=json" -f null - 2>"$LOG" \
  || { cat "$LOG" >&2; exit 1; }
MEASURED=$(python3 - "$LOG" <<'PY'
import json, math, re, sys
from pathlib import Path
log = Path(sys.argv[1]).read_text(encoding="utf-8")
blocks = re.findall(r'\{[^{}]*"input_i"[^{}]*\}', log, re.S)
if not blocks:
    raise SystemExit("Missing FFmpeg loudnorm measurement.")
row = json.loads(blocks[-1])
print(json.dumps(row, indent=2), file=sys.stderr)
pairs = (("measured_I", "input_i"), ("measured_TP", "input_tp"),
         ("measured_LRA", "input_lra"), ("measured_thresh", "input_thresh"),
         ("offset", "target_offset"))
values = [(option, float(row[field])) for option, field in pairs]
if not all(math.isfinite(value) for _, value in values):
    raise SystemExit("Unmeasurable input; skip loudness normalization.")
print(":".join(f"{option}={value}" for option, value in values))
PY
)

# Pass 2: same preprocessing, with the measured values.
ffmpeg -hide_banner -nostdin -n -i "$IN" -map 0:a:0 \
  -af "$PRE,loudnorm=$TARGET:$MEASURED:linear=true:print_format=summary" \
  -ar 48000 -c:a pcm_s24le "$OUT"

# Check the actual written file (including the final resample).
ffmpeg -hide_banner -nostdin -i "$OUT" -map 0:a:0 \
  -af "loudnorm=$TARGET:print_format=json" -f null -
```

Inspect the last command's `input_i` and `input_tp` for the output you actually made, not its proposed `output_*` values. Keep mono recording stems as stems; these delivery settings assume an assembled stereo bus. Don't bring the same speech back in after importing a bus containing it. An out-of-kit finished mix is a separate deliverable: do not silently overwrite the kit's hash-verified `final/episode.mp4`. Check speech still beats the bed, the intended quiet is still quiet, and the reveal still lands at the right frame. Numeric targets do not prove a natural voice or a comfortable playback level.
