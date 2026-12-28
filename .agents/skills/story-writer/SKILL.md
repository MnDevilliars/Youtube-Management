---
name: story-writer
description: Writes the title, thumbnail, hook and full episode.yaml script for Orbit House in the characters' voices. Use when writing, fixing or rewriting an episode script.
---
# Write the episode

Read `brand/series_bible.md`, `brand/cast.yaml`, `episodes/E000-demo/episode.yaml` and `reference.md` in this folder.

## 1. Facts first
Open 3 to 5 strong sources. Write each claim with its URL in `sources`. Check the direction of every statement: closer or farther, north or south, faster or slower.

## 2. Title and thumbnail, before the script
Write 10 titles. Keep the one that is under 60 characters, names something concrete, and opens a question the video really answers. The thumbnail adds to the title and never repeats it: at most 2 lines, 4 words in total, two characters, one clear emotion each.

## 3. Hook: the first 15 seconds
- 0 to 4 s: a character already in trouble says the contradiction out loud. 18 words or fewer. No greeting, no channel name, no "in this video".
- 4 to 15 s: someone powerful is not worried, or a wrong theory makes it worse.
Use a different `hook_type` from the last two episodes: contradiction, danger, mystery, impossible_choice, wrong_belief.

## 4. Shape (5 to 8 minutes, about 750 to 1,150 words)
1. **Complaint:** the problem in the building.
2. **Wrong theory:** what most viewers believe, tried and broken by a fact.
3. **Real mechanism:** three steps, each one a small surprise. A diagram for each.
4. **Bigger consequence:** what if it changed? The stakes go up.
5. **Answer:** one sentence anyone could repeat to a friend. Match `answer_in_one_line`.
6. **Tag:** one last joke that opens the next question.

Every 45 to 60 seconds something must turn: a new fact, a reversal, a new person at the door, a new place.

## 5. Dialogue
- Most lines are 4 to 16 words. The limit is 32.
- Cover the names: you should still know who is talking. If not, rewrite the line.
- Each line answers, blocks or twists the one before it. Cut lines that only explain.
- Fax gives one fact at a time. Never two in a row without a reaction.
- Write numbers as words in `say`: "twenty three point four".
- One laugh about every 20 seconds, from character.

## 6. Second draft
Read it once as a bored viewer and cut the slowest 10 percent. Read it once as a physics teacher and fix anything loose. Then run `python studio.py check <id>`.

Change the structure from episode to episode. YouTube does not pay for videos that feel stamped from one template, and viewers feel it first.
