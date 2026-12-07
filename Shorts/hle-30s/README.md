# HLE in 30 seconds

A 30-second 9:16 short showing how AI models climbed Humanity's Last Exam
(HLE) between January and November 2025.

## Files

| file | what it is |
|---|---|
| `index.html` | The short itself. Self-contained canvas animation, 1080x1920, exactly 30.0s. Open it in a browser and hit record. |
| `data.js` | The numbers, with the date, lab, tool-use flag and source for every bar. Edit this, reload, and the short re-renders. |
| `script.md` | Shot list, voiceover lines and the YouTube description. |

## Playback / recording

- `space` pause, `r` replay, `h` hide the help hint.
- `index.html?t=18.5&pause` jumps to a moment and holds it (handy for thumbnails).
- Replay is frame-deterministic: second *N* always renders identically.

### If you have ffmpeg

Record with OBS (1080x1920, 60fps, browser window only), then:

```sh
ffmpeg -i "recording.mkv" -ss 0.4 -t 30 -vf "scale=1080:1920:flags=lanczos,fps=60" \
       -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k \
       "hle-30s.mp4"
```

The sandbox this was built in has no ffmpeg and no headless browser, so the
repository stores the animation source rather than an encoded `.mp4`.

## Data caveats

Scores are the numbers each lab published, rounded to 0.1:

- HLE paper / launch: GPT-4o 2.7, o1 9.1, DeepSeek-R1 8.5.
- Google DeepMind: Gemini 2.5 Pro 18.8, Gemini 2.5 Deep Think 34.1,
  Gemini 3 Pro 37.5 (45.8 with search).
- OpenAI: o3 20.3, GPT-5 25.0, GPT-5 Pro 42.0.
- Moonshot: Kimi K2 Thinking 44.9 (with tools, self-reported).

Bars marked `TOOLS` are search/code-assisted runs; the unmarked ones are
no-tool numbers. Labs sometimes revise these after launch, so treat the exact
decimals as "as reported", not as a single controlled leaderboard.
