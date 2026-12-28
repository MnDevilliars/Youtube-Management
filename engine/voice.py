"""Voices (Gemini TTS for expressive human Hindi/English + Edge Neural/Kokoro fallbacks), timeline, SFX and space ambience."""
import asyncio, base64, hashlib, json, os, subprocess, urllib.request
import numpy as np, soundfile as sf
from .common import MODELS, cast, channel, die, env, ffmpeg

SR = 48000
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin")
_k = None


def fetch_models():
    for f in FILES:
        p = MODELS / f
        if not p.exists():
            print(f"downloading {f} (one time)...")
            tmp = p.with_suffix(".part")
            urllib.request.urlretrieve(BASE + f, tmp)
            tmp.rename(p)


def engine():
    global _k
    if _k is None:
        from kokoro_onnx import Kokoro
        fetch_models()
        _k = Kokoro(str(MODELS / FILES[0]), str(MODELS / FILES[1]))
    return _k


def style(spec):
    """'am_puck' or a blend such as 'am_puck*0.6+am_fenrir*0.4'."""
    k = engine()
    out = 0
    for part in spec.split("+"):
        name, _, w = part.strip().partition("*")
        out = out + k.get_voice_style(name) * float(w or 1)
    return out


def _speak_edge(text, voice_name, rate, pitch, out_wav):
    import edge_tts
    mp3 = out_wav.with_suffix(".mp3")

    async def _run():
        comm = edge_tts.Communicate(text=text, voice=voice_name, rate=rate, pitch=pitch)
        await comm.save(str(mp3))

    asyncio.run(_run())
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", str(mp3), "-ar", str(SR), "-ac", "1", str(out_wav)], check=True)
    try:
        mp3.unlink()
    except OSError:
        pass
    a, _ = sf.read(out_wav, dtype="float32")
    loud = np.where(np.abs(a) > 0.008)[0]
    if len(loud):
        a = a[max(0, loud[0] - 960): loud[-1] + 2400]
    rms = np.sqrt(np.mean(a ** 2)) + 1e-9
    a = np.clip(a * (0.12 / rms), -0.95, 0.95)
    sf.write(out_wav, a.astype(np.float32), SR)


def _speak_gemini(text, voice_name, style_prompt, mood, out_wav):
    """Expressive human TTS via Google AI Studio (Gemini 2.5 Flash Preview TTS). Uses GEMINI_API_KEY from .env."""
    import requests
    key = env("GEMINI_API_KEY", required=False)
    if not key:
        raise RuntimeError("GEMINI_API_KEY not set")
    mood_hint = f" Current emotion/mood: {mood}." if mood else ""
    prompt = f"{style_prompt}{mood_hint} Say ONLY the following line with natural human expression, breathing, and emotion:\n{text}"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-tts:generateContent?key={key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {"voiceName": voice_name}
                }
            },
        },
    }
    resp = requests.post(url, json=payload, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    b64 = data["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
    pcm = np.frombuffer(base64.b64decode(b64), dtype=np.int16).astype(np.float32) / 32768.0
    # Gemini TTS returns 24 kHz mono PCM -> resample cleanly to 48 kHz
    n = int(len(pcm) * SR / 24000)
    a = np.interp(np.linspace(0, len(pcm) - 1, n), np.arange(len(pcm)), pcm)
    loud = np.where(np.abs(a) > 0.008)[0]
    if len(loud):
        a = a[max(0, loud[0] - 960): loud[-1] + 2400]
    rms = np.sqrt(np.mean(a ** 2)) + 1e-9
    a = np.clip(a * (0.12 / rms), -0.95, 0.95)
    sf.write(out_wav, a.astype(np.float32), SR)


def speak(text, who, lang, cache, mood=None):
    """One line -> mono float array at 48 kHz. Priority: Gemini TTS (if key set) -> Edge Neural (Hindi) -> Kokoro (offline)."""
    v = cast()[who]["voice"]
    # 1. Best natural expressive human acting: Gemini TTS
    gem_v = v.get("gemini")
    if gem_v and env("GEMINI_API_KEY", required=False):
        style_p = v.get("style_hi", "Speak in natural expressive Hindi.") if lang == "hi" else v.get("style_en", "Speak in natural expressive English.")
        key = hashlib.sha1(json.dumps(["gemini", text, gem_v, style_p, mood, lang]).encode()).hexdigest()[:16]
        p = cache / f"{who}_{key}.wav"
        if not p.exists():
            try:
                _speak_gemini(text, gem_v, style_p, mood, p)
                return sf.read(p, dtype="float32")[0]
            except Exception as e:
                print(f"[voice] Gemini TTS failed for {who} ({e}); falling back")
        else:
            return sf.read(p, dtype="float32")[0]

    # 2. Free online Hindi fallback: Edge Neural
    edge_v = v.get("hi_edge") if lang == "hi" else v.get("en_edge")
    edge_r = v.get("hi_rate", "+0%") if lang == "hi" else v.get("en_rate", "+0%")
    edge_p = v.get("hi_pitch", "+0Hz") if lang == "hi" else v.get("en_pitch", "+0Hz")
    if edge_v:
        key = hashlib.sha1(json.dumps(["edge", text, edge_v, edge_r, edge_p, lang]).encode()).hexdigest()[:16]
        p = cache / f"{who}_{key}.wav"
        if not p.exists():
            last_err = None
            for attempt in range(2):
                try:
                    _speak_edge(text, edge_v, edge_r, edge_p, p)
                    return sf.read(p, dtype="float32")[0]
                except Exception as e:
                    last_err = e
            print(f"[voice] edge-tts unavailable for {who} ({last_err}); falling back to Kokoro")
        else:
            return sf.read(p, dtype="float32")[0]

    spec, speed, pitch = v.get("hi", v["en"]) if lang == "hi" else v["en"], v.get("speed", 1.0), v.get("pitch", 1.0)
    key = hashlib.sha1(json.dumps([text, spec, speed, pitch, lang]).encode()).hexdigest()[:16]
    p = cache / f"{who}_{key}.wav"
    if not p.exists():
        a, sr = engine().create(text, voice=style(spec), speed=min(2.0, max(0.5, speed / pitch)), lang="hi" if lang == "hi" else "en-us")
        n = int(len(a) / pitch * SR / sr)          # raise pitch, keep pace
        a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a)
        loud = np.where(np.abs(a) > 0.01)[0]
        a = a[max(0, loud[0] - 960): loud[-1] + 2400] if len(loud) else a
        rms = np.sqrt(np.mean(a ** 2)) + 1e-9
        a = np.clip(a * (0.12 / rms) * v.get("gain", 1.0), -0.95, 0.95)
        sf.write(p, a.astype(np.float32), SR)
    return sf.read(p, dtype="float32")[0]


# ---------- original synthesised sound effects (no copyright claims) ----------
def _t(d): return np.arange(int(d * SR)) / SR


def sfx(name):
    r = np.random.default_rng(7)
    if name == "pop":
        t = _t(.12); return .5 * np.sin(2 * np.pi * (300 * t + 2600 * t * t)) * np.exp(-t * 30)
    if name == "ding":
        t = _t(.9); return .28 * (np.sin(2 * np.pi * 1318 * t) + .5 * np.sin(2 * np.pi * 1976 * t)) * np.exp(-t * 5)
    if name == "whoosh":
        t = _t(.45); n = np.cumsum(r.normal(size=len(t))); n -= np.convolve(n, np.ones(200) / 200, "same")
        return .25 * n / np.abs(n).max() * np.sin(np.pi * t / .45) ** 2
    if name == "boing":
        t = _t(.6); return .35 * np.sin(2 * np.pi * (180 * t + 8 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 3))) * np.exp(-t * 5)
    if name == "thud":
        t = _t(.35); return .8 * np.sin(2 * np.pi * (90 * t - 60 * t * t)) * np.exp(-t * 12)
    if name == "gasp":
        t = _t(.35); return .12 * r.normal(size=len(t)) * np.sin(np.pi * t / .35) ** 2
    if name == "sad":
        t = _t(1.2); f = np.where(t < .4, 311, np.where(t < .8, 293, 261)); return .22 * np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * .5 * np.exp(-((t % .4) * 3))
    if name == "rumble":
        t = _t(1.6); n = np.cumsum(r.normal(size=len(t))); n = np.convolve(n, np.ones(400) / 400, "same")
        n = n / (np.abs(n).max() + 1e-6)
        return .35 * (0.6 * np.sin(2 * np.pi * (46 + 8 * np.sin(2 * np.pi * 1.5 * t)) * t) + 0.4 * n) * np.sin(np.pi * t / 1.6)
    if name == "boom":
        t = _t(1.1); n = np.convolve(r.normal(size=len(t)), np.ones(120) / 120, "same")
        return .75 * (np.sin(2 * np.pi * (110 * t - 42 * t * t)) * np.exp(-t * 4.5) + 0.35 * n * np.exp(-t * 7))
    if name == "zap":
        t = _t(.28); return .32 * np.sin(2 * np.pi * (1400 * t - 3600 * t * t)) * np.exp(-t * 14)
    if name == "chime":
        t = _t(1.3); return .24 * (np.sin(2 * np.pi * 880 * t) + .5 * np.sin(2 * np.pi * 1320 * t) + .25 * np.sin(2 * np.pi * 1760 * t)) * np.exp(-t * 2.8)
    if name == "alarm":
        t = _t(1.0); f = np.where((t * 4).astype(int) % 2 == 0, 740, 560)
        return .22 * np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.6 + 0.4 * np.sin(2 * np.pi * 8 * t)) * np.exp(-t * 0.6)
    die(f"unknown sfx '{name}'")


SFX = ("pop", "ding", "whoosh", "boing", "thud", "gasp", "sad", "rumble", "boom", "zap", "chime", "alarm")


def music(dur, seed=1):
    """Original deep-space ambient bed with subtle pulsing synth & shimmer (no copyright claims)."""
    r = np.random.default_rng(seed)
    n = int(dur * SR) + SR
    t = np.arange(n, dtype=np.float32) / SR
    root = 55.0 * (2.0 ** (int(r.integers(-2, 4)) / 12.0))
    # Warm low cosmic drone pad
    lfo1 = 0.55 + 0.45 * np.sin(2 * np.pi * 0.08 * t + float(r.random() * 6.28))
    lfo2 = 0.55 + 0.45 * np.sin(2 * np.pi * 0.13 * t + float(r.random() * 6.28))
    drone = (
        0.16 * np.sin(2 * np.pi * root * t)
        + 0.10 * np.sin(2 * np.pi * root * 1.5 * t) * lfo1
        + 0.06 * np.sin(2 * np.pi * root * 2.01 * t) * lfo2
        + 0.04 * np.sin(2 * np.pi * root * 3.0 * t) * lfo1
    )
    # Soft filtered space wind texture
    noise = r.normal(size=n).astype(np.float32)
    wind = np.convolve(noise, np.ones(600, dtype=np.float32) / 600.0, "same")
    wind *= 0.22 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.06 * t))
    out = (drone + wind).astype(np.float32)
    # Sparse gentle cosmic shimmer notes
    step = 1.6
    nt = _t(1.4).astype(np.float32)
    scale = [0, 3, 7, 10, 12, 15]
    for i in range(int(dur / step)):
        if r.random() < 0.55:
            continue
        f = root * 8.0 * (2.0 ** (int(r.choice(scale)) / 12.0))
        s = int(i * step * SR)
        bell = (np.sin(2 * np.pi * f * nt) + 0.3 * np.sin(4 * np.pi * f * nt)) * np.exp(-nt * 2.2)
        end = min(len(out), s + len(bell))
        out[s:end] += 0.075 * bell[:end - s]
    return out[: int(dur * SR)]


def timeline(ep, d, only=None):
    """Speak every line, place it in time and mix the sound. Returns (beats, scenes, duration, mix)."""
    lang = ep.get("language") or channel().get("language", "en")
    cache = d / "build" / "voice"
    cache.mkdir(parents=True, exist_ok=True)
    beats, scenes, clips, now = [], [], [], 0.0
    for sc in ep["scenes"]:
        if only and sc["id"] not in only:
            continue
        s0 = now
        now += .12
        for b in sc["beats"]:
            b = dict(b)
            now += float(b.get("pause", 0))
            if b.get("say"):
                a = speak(b["say"], b["who"], lang, cache, b.get("mood"))
                clips.append((now, a)); dur = len(a) / SR
            else:
                a, dur = None, float(b.get("hold", 1.0))
            b.update(t0=now, t1=now + dur, scene=sc["id"], wav=a)
            for s in ([b["sfx"]] if isinstance(b.get("sfx"), str) else b.get("sfx", [])):
                clips.append((max(0, now - .05), sfx(s)))
            beats.append(b)
            now += dur + float(b.get("after", .16))
        now += .15
        scenes.append(dict(sc, t0=s0, t1=now))
    now += .5
    if scenes:
        scenes[-1]["t1"] = now
    mix = np.zeros(int(now * SR) + SR, np.float32)
    for at, a in clips:
        i = int(at * SR); a = a[: len(mix) - i]; mix[i:i + len(a)] += a
    speech = np.convolve(np.abs(mix[::480]), np.ones(40) / 40, "same")
    duck = 1 - .6 * np.clip(np.interp(np.arange(len(mix)), np.arange(len(speech)) * 480, speech) / .05, 0, 1)
    seed = int(hashlib.sha1(ep["id"].encode()).hexdigest()[:6], 16)
    m = music(len(mix) / SR, seed) * float(channel().get("music_level", .5))
    mix[: len(m)] += m * duck[: len(m)]
    mix = np.tanh(mix[: int(now * SR)])
    fade = int(.4 * SR); mix[-fade:] *= np.linspace(1, 0, fade)
    return beats, scenes, now, mix
