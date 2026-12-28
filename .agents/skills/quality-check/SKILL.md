---
name: quality-check
description: Reviews a rendered episode honestly and records scores so it can pass the quality gate. Use after rendering and before any upload.
---
# Quality check

1. `python studio.py qc <id>`. Fix every technical `FIX:` line first.
2. Open and look at `build/long_sheet.png`, each `build/short_*_sheet.png` and `thumbnail.png`. Shrink the thumbnail in your mind to a phone: is it still readable?
3. Reread the script against every source. Open the links again.
4. Score 1 to 10:

| Field | 8 means |
|---|---|
| hook | a stranger knows the problem and wants the answer within 15 seconds |
| clarity | a 14 year old could repeat the answer |
| humour | at least one real laugh a minute, from character |
| character_voice | every line could only belong to its speaker |
| visuals | no overlaps, no hidden faces, something new at least every 10 seconds |
| facts_verified | every claim matches an opened source, diagrams included |
| original | nothing in it leans on another channel's work, and it does not feel like our last episode |

5. If anything is below 8, fix it and render again. Do not raise a score to pass the gate.
6. Write `review.yaml` in the episode folder, using the video code that `qc` printed:

```yaml
video: "<12 characters>"
hook: 8
clarity: 9
humour: 8
character_voice: 8
visuals: 8
facts_verified: 9
original: 9
weakest_part: "one honest sentence"
```
7. Run `python studio.py qc <id>` again. It must print `QC PASSED`.
