---
name: trend-research
description: Finds the next topic from competitor numbers, rising videos and our own results. Use when choosing a topic, checking trends, or studying competitors.
---
# Choose the next topic

1. Run `python studio.py research` if `data/research.md` is older than 3 days. Run `python studio.py stats` if the channel has videos.
2. Read `data/research.md`, `data/stats.json` and `data/learnings.md` (if present).
3. Look for **topics** that did 2x or more above that channel's own normal. A big channel's ordinary video is not a signal.
4. For the best five, write down: the question underneath, the feeling (danger, wonder, "I had this wrong"), and why it travelled.
5. List 8 candidate episodes of our own. Score each 1 to 5:

| Test | 5 means |
|---|---|
| Demand | two or more independent outliers on this question |
| Wrong belief | most adults would answer it wrongly |
| Building fit | works as a house complaint for our cast |
| Picture | one frame explains the conflict |
| Truth | NASA, ESA, NOAA, a university or a paper settles it |
| Fresh | not covered by us, and a new angle on others |

6. Drop anything below 4 on Truth or Building fit. Take the highest total. A tie goes to the topic with a date coming up (eclipse, solstice, launch, meteor shower).
7. Save the table in `data/topics.md` with the date. Keep the runners-up for later weeks.

What to take from others: the question, the length that holds, the kind of contrast in the thumbnail. What to leave: their words, characters, jokes, plot and design. If an idea only works because of their version, drop it.
