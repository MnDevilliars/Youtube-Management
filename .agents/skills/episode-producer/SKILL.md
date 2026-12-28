---
name: episode-producer
description: Renders voices, animation, captions, Shorts and thumbnail for an episode with studio.py. Use when rendering, re-rendering or fixing how a video looks or sounds.
---
# Produce the episode

1. `python studio.py check <id>` until it prints `CHECK PASSED`.
2. `python studio.py make <id>`. A 6 minute video can take 10 to 30 minutes. Run it once and wait.
3. Outputs in the episode folder: `long.mp4`, `short_*.mp4`, `.srt` captions, `thumbnail.png`, and contact sheets in `build/`.

Fixing things:
| Problem | Change in episode.yaml |
|---|---|
| Characters overlap | their `x` values |
| Flat scene | vary `cam`, add `react`, split a long line |
| Voice says a word badly | spell it as it sounds in `say`, put the correct word in `caption` |
| Joke lands too fast | `pause` or `after` |
| Thumbnail text covers a face | `x`, `y`, `scale` in `thumbnail.cast` |

The voices and drawings come from `brand/cast.yaml`, so they match in every episode. Do not swap in another voice, AI video clips or stock footage to fix a weak scene. Fix the writing. If a story truly needs a new prop, set or character, ask Noorain first.
