---
name: growth-review
description: Weekly analysis of our channel's results and what to change next. Use for channel analysis, why a video did well or badly, or the scheduled weekly review.
---
# Weekly review

1. `python studio.py stats`, then read `data/stats.json` and `data/history.json`.
2. Click rate and the retention graph are not in this data. If Noorain gives a YouTube Studio screenshot, use it. If not, say what you could not see.
3. Compare each video only with our own median for its type. Fewer than 5 videos of a type means there is no pattern yet. Say so.
4. Diagnose:

| What the numbers show | Likely cause | Next step |
|---|---|---|
| few views, good avg_percent | topic or packaging | new title and thumbnail for that video |
| many views, low avg_percent | hook or slow middle | tighten the next script, not the old video |
| both low | topic | rest that kind of topic |
| times_median 2 or more | winner | a follow-up question within two weeks |

5. Do not touch the title or thumbnail of a video that is doing well.
6. Write `data/learnings.md`: at most 10 rules, newest evidence first, each with its number. Remove rules the data no longer supports.
7. Tell Noorain in Hinglish: subscribers, long-video watch hours, best and worst video with the reason, one thing to change, and progress toward 1,000 subscribers and 8,000 hours.
