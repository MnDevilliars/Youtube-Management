---
name: publisher
description: Uploads a finished episode that passed QC to YouTube, and Shorts to Instagram and Facebook when switched on. Use only after QC PASSED.
---
# Publish

1. `python studio.py publish <id> --dry-run`, then `python studio.py publish <id>`.
2. Shorts go on later days: `python studio.py publish <id> --file short_a`. The code enforces the gap and the weekly limit. If it refuses, note the date it becomes possible. Do not work around it.
3. In `review` mode the video is private. Send Noorain the link and say: open a terminal and run `python studio.py approve <id>`.
4. In `auto` mode it goes public at once, so read the title, description and thumbnail once more before you run it.
5. If a Meta post fails, report the message. Do not upload the YouTube video again.

Moving from `review` to `auto` is Noorain's decision, in `config/channel.yaml`.
