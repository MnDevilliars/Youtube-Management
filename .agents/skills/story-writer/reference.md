# episode.yaml reference

The stage is 1920 wide. `x` is where a character's feet stand (about 200 to 1720). Keep neighbours at least 200 apart, and 330 for Jo. Madam Sol and Jo are tall, so keep them off the centre when others speak.

```yaml
scenes:
  - id: hook                       # unique
    bg: rooftop                    # rooftop | apartment | lab | space
    cast: {blu: {x: 480}, sol: {x: 1370, mood: smug}}
    beats:
      - who: blu
        say: "My plants are freezing!"
        caption: ""                # optional, only if the caption must differ (Hinglish captions)
        mood: panic                # calm happy smug panic angry sad confused shout
        do: hands_up               # none point shrug wave hips hands_up facepalm
        cam: medium                # wide medium close (leave out for automatic)
        sfx: gasp                  # pop ding whoosh boing thud gasp sad
        react: {pip: smug}         # how the others look
        pause: 0.3                 # silence before the line
        after: 0.5                 # silence after the line
      - {cam: wide, hold: 1.0}     # a beat with no line
```

## Diagrams: `show` (stays on screen while that line plays)
```yaml
show: {type: fact, big: "23.4°", text: "Earth's tilt"}
show: {type: compare, title: "Gravity", items: [{label: Moon, value: 1.62, text: "0.17 g"}, {label: Earth, value: 9.81, text: "1 g", color: "#5CB85C"}]}
show: {type: steps, title: "Why it freezes", items: ["Less sunlight", "Shorter days", "Ground cools"]}
show: {type: orbit, title: "Earth to Sun", near: "91.4M miles", near_label: January, far: "94.5M miles", far_label: July}
show: {type: tilt, title: January, top: "North: winter", bottom: "South: summer", north: away}   # away | toward
```
`orbit` is drawn for January on the left and July on the right. Use it only for that. Titles stay under 22 characters.

## Shorts
```yaml
shorts:
  - {name: a, scenes: [hook], title: "Closer to the Sun = COLDER?"}
```
A Short is one or more whole scenes, 20 to 59 seconds, and must make sense alone. Plan at least one scene for this.

## Hindi
Set `language: hi` in the episode. Write `say` in Devanagari and `caption` in Hinglish. The Hindi voices are plainer than the English ones, so keep lines short.
