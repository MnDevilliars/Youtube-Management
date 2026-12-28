2026-12-28 | SETUP | Step 2 complete (.venv Python 3.12, requirements, models, doctor ok; YouTube keys pending)
2026-12-28 | CAST | Upgraded to 11 textured deep-space Solar System characters (cast_sheet.png + brand/characters/*.png), 6 space sets, space ambience & cosmic SFX
2026-12-28 | CAST | Added Pluto, Crumble (Asteroid), Vega (Comet), Abyss (Black Hole) -> 15 total characters; Earth set as Main Hero with city-lights & glow polish
2026-12-28 | VOICE | Switched channel language to hi; integrated edge-tts (Swara/Madhur) with per-character pitch/rate for all 15 characters + Kokoro fallback; generated brand/voice_samples/
2026-12-28 | VOICE+CAST | Updated genders (10 Male, 4 Female: Saturn/Neptune/Pluto/Comet, 1 Neutral Fax); wired Gemini 2.5 Flash TTS with 15 unique voices into engine/voice.py; updated .env.example & cast_sheet.png
2026-12-28 | VOICE | Gemini 2.5 Flash TTS verified working! Generated 7 expressive Hindi voice samples + reel in brand/voice_samples_gemini/
2026-12-28 | VOICE | Upgraded engine/voice.py to gemini-3.8-flash-tts + Voice Design + speech_metadata.style + pro mixing (no per-line norm, no pitch shift, overlap support, compression+3kHz clarity); verified live with Earth-A (voice_1ecsng5tw2m9)
2026-12-28 | AUDITION | Created all 14 hi-IN Voice Designs (saved in manifest.json) + 9 Gemini 3.8 TTS clips (Earth A, Earth B, Sol A). Hit Free Tier daily limit (10 RPD, retry ~20h29m)
2026-12-28 | TEST | Rendered full animated T001-venus-spin-test/final.mp4 (38.0s, 1920x1080, 24fps, libass Devanagari, temp edge-tts voices, demo=true) + 36-frame verify_sheet.png
2026-12-28 | BIBLE | Locked engaging animation, camera, movement, lip-sync, libass Devanagari & audio editing standards in brand/series_bible.md
2026-12-28 | TEST-V2 | Upgraded engine/draw.py (2.5D head-turn, curved Bezier brows, smooth blinks, lower-lid squints) + rendered T001 final_v2.mp4, verify_sheet_v2.png, compare_v1_v2.png
