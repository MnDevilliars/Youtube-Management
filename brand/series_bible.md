# Orbit House: series bible

**One line:** The Solar System is alive — and **Earth (`blu`) is our main Hero**, navigating cosmic drama, real threats and science mysteries with every planet's unique voice and temper.

**Hero Rule:** Initially, almost every episode centers around **Earth (`blu`)** — her orbit, her Moon (`pip`), her life, her rivalry with Venus/Mars, her protection by Jupiter, and threats like asteroids, comets or the Sun. Other planets shine as her allies, rivals, mentors or troublemakers.

**Our own original look:** Rich 3D-shaded, textured celestial spheres floating directly in outer space — craters, continents, city-light glints on Earth's night side, swirling cloud bands, Great Red Spot, glowing solar corona, tilted icy rings, Pluto's heart plain, Comet's glowing ice tail, Black Hole's fiery accretion disk — paired with bold original expressive animated faces.

## The cast's roles in a script
| Who | Body | Gender / Aggression | Role in scene |
|---|---|---|---|
| **Earth (`blu`)** | **Earth (HERO)** | **M / 4** | **Main protagonist**; carries the story and viewer's questions |
| Sol | Sun | M / 8 | Commanding power source; controls gravity and heat |
| Merc | Mercury | M / 9 | Hyper speedster; reacts first and loudest |
| Venus | Venus | M / 9 | Fiery jealous hothead; clashes with Earth |
| Moon (`pip`) | Moon | M / 3 | Dry sarcastic sidekick orbiting Earth |
| Mars (`rusty`) | Mars | M / 6 | Stubborn underdog with confident wrong guesses |
| Jupiter (`jo`) | Jupiter | M / 5 | Booming protector; blocks asteroids |
| Saturn (`sat`) | Saturn | F / 2 | Regal, unbothered ring royalty |
| Uranus (`ura`) | Uranus | M / 3 | Sideways oddball with unexpected insight |
| Neptune (`nep`) | Neptune | F / 7 | Moody stormy outer guardian |
| Fax | Orbit Probe | N / 1 | Zips in with sourced numbers and diagrams |
| Pluto | Dwarf Planet | F / 2 | Sweet underdog still fighting for planet status |
| Crumble (`ast`) | Asteroid | M / 8 | Reckless troublemaker zooming toward Earth |
| Vega (`comet`) | Comet | F / 4 | Sparkling traveler bringing rumors & ice storms |
| Abyss (`void`) | Black Hole | M / 10 | Rare, chilling cosmic villain for big episodes |

*Note:* Future moons and dwarf planets introduced later will mostly be **Female** to keep a great cast balance.

## Places (deep space sets)
`space`, `orbit_space`, `sun_core`, `asteroid_belt`, `ice_edge`, `eclipse` (legacy `rooftop`, `apartment`, `lab` remain mapped safely for E000 compatibility).

## Tone & Visual Energy Standard (Locked for Every Episode)
High-stakes space drama mixed with sharp, natural comedy. Audience is 13+. Real verified science in every episode, zero copying of any competitor's characters, plots, names, art or audio.

- **Editing & Camera:** Fast engaging cuts (alternating wide / medium / close-up — never two consecutive identical shots), gentle push-in on tense lines, quick whip-pan only on energetic transitions, snap-zoom + short shake only on shock reveals, comedy pause (`0.4–0.7s`) before punchlines, overlapping interruptions (`-0.12` to `-0.15s`).
- **Planet Movement:** Continuous zero-G floating + tilt (unique speed/phase per planet, never frozen, never in sync). Surface textures scroll *inside* the sphere (face stays steady) in the scientifically accurate direction (e.g., Earth L→R, Jupiter fast L→R, Venus slow retrograde R→L). Big moves use anticipation → fast move → 8–12% overshoot → settle with volume-preserving squash & stretch.
- **Acting:** Eye-look shifts 2–3 frames before body move, random blinking every 2–5s, eyebrow changes every line, 7-shape Hindi lip-sync (lips closed on म/ब/प), and listeners actively react 4–6 frames after jokes.
- **Lighting & Parallax:** Always 4-layer parallax (far stars, low-contrast nebula, near stars, floating dust); directional sunlight from Sol with crescent shadow on the opposite side.
- **Hindi Captions & Audio:** Always render Devanagari captions and on-screen Hindi text with HarfBuzz/`libass` (`Noto Sans Devanagari`) so every matra is razor-sharp. Keep vocal dynamics natural (no per-line loudness flattening; only final mix normalized to `-14 LUFS`, peak `< -1 dB`). Music stays ~8–10 dB below dialogue and cuts out on suspense lines.
