# Orbit House — Animated Solar System Studio

Original animated Hindi/English space science-comedy studio featuring 15 locked Solar System characters with Earth as the main hero.

## Quick Setup on Any New Computer

1. **Clone this repository:**
   ```bash
   git clone https://github.com/MnDevilliars/Youtube-Management.git
   cd Youtube-Management
   ```

2. **Create a Python 3.12 virtual environment and install dependencies:**
   - **Linux / macOS:**
     ```bash
     python3.12 -m venv .venv
     source .venv/bin/activate
     pip install -r requirements.txt
     ```
   - **Windows:**
     ```powershell
     py -3.12 -m venv .venv
     .venv\Scripts\activate
     pip install -r requirements.txt
     ```

3. **Download offline fallback voice models & run health check:**
   ```bash
   python studio.py setup
   python studio.py doctor
   ```

4. **Add your own `.env` and `secrets/client_secret.json`** (never commit these files):
   - Copy `.env.example` to `.env` and fill in `GEMINI_API_KEY` (for natural expressive Hindi/English TTS) and `YOUTUBE_API_KEY` (for research).
   - Place Google OAuth desktop app JSON at `secrets/client_secret.json` and run `python studio.py login-youtube`.

See `START-HERE.md` and `AGENTS.md` for full workflow rules.

## Useful Commands
- `python studio.py doctor` — check setup & connections
- `python studio.py castsheet` — render `brand/cast_sheet.png` and all individual character cards in `brand/characters/`
- `python studio.py make <episode_id>` — render long video, Shorts, thumbnail & run QC
