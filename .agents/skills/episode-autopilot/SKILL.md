---
name: episode-autopilot
description: Makes one complete Orbit House episode from topic to upload. Use when asked to make a video, run the weekly episode, run autopilot, or for the scheduled weekly run.
---
# One episode, start to finish

1. `python studio.py doctor`. If a needed item shows `--`, tell Noorain which step of START-HERE.md fixes it. Missing keys stop research or upload, not writing.
2. If `episodes/` holds an unfinished episode, finish that one first.
3. Topic: follow `trend-research`. Pick one topic and record why in `why_this_topic`.
4. Script: `python studio.py new "<slug>"`, then follow `story-writer`.
5. Video: follow `episode-producer`.
6. Quality: follow `quality-check` until it prints `QC PASSED`.
7. Upload: follow `publisher`.
8. Report as AGENTS.md says.

Make one long video and up to two Shorts per run. Never start a second episode in the same run.
