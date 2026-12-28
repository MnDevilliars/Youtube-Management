"""Voices (Gemini 3.8 Flash TTS with Voice Design + speech_metadata.style), timeline, SFX and space ambience."""
import asyncio, base64, hashlib, json, subprocess, urllib.request
import numpy as np, soundfile as sf
from .common import MODELS, cast, channel, die, env, ffmpeg

SR = 48000
GEMINI_TTS_MODEL = "gemini-3.8-flash-tts"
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


# ---------- gentle vocal processing (NO per-line loudness flattening) ----------
def _voice_polish(a):
    """Soft compression + subtle ~3 kHz presence/clarity lift while keeping shout vs whisper dynamics intact."""
    a = np.asarray(a, dtype=np.float32)
    if len(a) < 16:
        return a
    # Gentle soft-knee compression (preserves dynamic range between whisper and shout)
    thresh = 0.28
    mag = np.abs(a)
    over = mag > thresh
    comp = a.copy()
    comp[over] = np.sign(a[over]) * (thresh + (mag[over] - thresh) / 2.2)
    # Subtle ~3 kHz clarity boost via simple 2-band difference filter
    # Bandpass approximation around 2-4 kHz at 48 kHz SR
    k_lo = np.ones(15, dtype=np.float32) / 15.0   # ~3.2 kHz low-pass cutoff
    k_hi = np.ones(5, dtype=np.float32) / 5.0     # ~9.6 kHz low-pass cutoff
    band = np.convolve(comp, k_hi, "same") - np.convolve(comp, k_lo, "same")
    out = comp + 0.22 * band
    return np.clip(out, -0.98, 0.98).astype(np.float32)


def _trim_edges(a, thresh=0.004, pad_in=480, pad_out=1200):
    loud = np.where(np.abs(a) > thresh)[0]
    if len(loud):
        return a[max(0, loud[0] - pad_in): loud[-1] + pad_out]
    return a


def _resample_24k_to_48k(pcm_24k):
    n = int(len(pcm_24k) * SR / 24000)
    return np.interp(np.linspace(0, len(pcm_24k) - 1, n), np.arange(len(pcm_24k)), pcm_24k).astype(np.float32)


def _extract_audio_bytes(data):
    """Extract raw audio bytes + mime type from Interactions API (outputs/steps) or generateContent response."""
    def _walk(node):
        if isinstance(node, dict):
            if node.get("type") == "audio" and node.get("data"):
                return base64.b64decode(node["data"]), node.get("mime_type") or node.get("mimeType") or "audio/l16"
            inl = node.get("inlineData") or node.get("inline_data")
            if isinstance(inl, dict) and inl.get("data"):
                return base64.b64decode(inl["data"]), inl.get("mimeType") or inl.get("mime_type") or "audio/l16"
            for val in node.values():
                hit = _walk(val)
                if hit:
                    return hit
        elif isinstance(node, list):
            for item in node:
                hit = _walk(item)
                if hit:
                    return hit
        return None

    found = _walk(data)
    if found:
        return found
    raise RuntimeError(f"No audio payload found in Gemini response keys: {list(data.keys())}")


def _decode_audio(raw, mime, tmp_path):
    if "wav" in mime.lower() or raw[:4] == b"RIFF":
        tmp_path.write_bytes(raw)
        a, sr = sf.read(tmp_path, dtype="float32")
        try:
            tmp_path.unlink()
        except OSError:
            pass
        if a.ndim > 1:
            a = a.mean(axis=1)
        if sr != SR:
            n = int(len(a) * SR / sr)
            a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
        return a
    # Raw 16-bit PCM (24 kHz mono)
    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    return _resample_24k_to_48k(pcm)


# ---------- Gemini 3.8 Voice Design ----------
def design_voice(description, display_name, language_code="hi-IN", model=GEMINI_TTS_MODEL):
    """Create a persistent custom voice via Gemini Voices API (type='prompted', store=True)."""
    import requests
    key = env("GEMINI_API_KEY", required=True)
    url = "https://generativelanguage.googleapis.com/v1beta/voices"
    payload = {
        "store": True,
        "voice": {
            "model": model,
            "type": "prompted",
            "display_name": display_name,
            "language_code": language_code,
            "prompted": {"input": description},
        },
    }
    r = requests.post(url, params={"key": key}, json=payload, timeout=90)
    if r.status_code >= 400:
        raise RuntimeError(f"Voices API error {r.status_code}: {r.text[:600]}")
    return r.json()


def _speak_gemini38(text, voice_id, style_text, out_wav, model=GEMINI_TTS_MODEL):
    """Generate expressive TTS via gemini-3.8-flash-tts using speech_metadata.style strictly separated from text."""
    import requests
    key = env("GEMINI_API_KEY", required=True)
    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    annotations = [{"type": "speech_metadata", "style": style_text}] if style_text else []
    payload = {
        "model": model,
        "input": [
            {
                "type": "user_input",
                "content": [
                    {
                        "type": "text",
                        "text": text,
                        **({"annotations": annotations} if annotations else {}),
                    }
                ],
            }
        ],
        "response_format": {"type": "audio", "mime_type": "audio/l16", "sample_rate": 24000},
        "generation_config": {"speech_config": [{"voice": voice_id}]},
    }
    r = requests.post(url, params={"key": key}, json=payload, timeout=90)
    if r.status_code >= 400:
        raise RuntimeError(f"Gemini 3.8 TTS error {r.status_code}: {r.text[:600]}")
    raw, mime = _extract_audio_bytes(r.json())
    a = _decode_audio(raw, mime, out_wav.with_suffix(".tmp.wav"))
    a = _voice_polish(_trim_edges(a))
    sf.write(out_wav, a, SR)


def speak_custom(text, voice_id, style_text, out_wav, model=GEMINI_TTS_MODEL):
    """Direct audition helper — fails loudly on error, never falls back silently."""
    _speak_gemini38(text, voice_id, style_text, out_wav, model=model)
    return sf.read(out_wav, dtype="float32")[0]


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
    a = _voice_polish(_trim_edges(a))
    sf.write(out_wav, a, SR)


def speak(text, who, lang, cache, mood=None, style_override=None, strict=False):
    """One line -> mono float array at 48 kHz. NO per-line loudness flattening; final mix hits -14 LUFS."""
    v = cast()[who]["voice"]
    model = v.get("model", GEMINI_TTS_MODEL)
    voice_id = v.get("voice_id") or v.get("gemini")
    style_text = style_override or (f"{mood}, natural conversational Hindi" if mood else "")
    if voice_id and env("GEMINI_API_KEY", required=False):
        key = hashlib.sha1(json.dumps(["g38", model, text, voice_id, style_text, lang]).encode()).hexdigest()[:16]
        p = cache / f"{who}_{key}.wav"
        if not p.exists():
            try:
                _speak_gemini38(text, voice_id, style_text, p, model=model)
                return sf.read(p, dtype="float32")[0]
            except Exception as e:
                if strict:
                    raise
                print(f"[voice] Gemini 3.8 TTS failed for {who} ({e})")
                raise RuntimeError(f"Gemini TTS failed for {who}: {e}") from e
        else:
            return sf.read(p, dtype="float32")[0]

    # Offline fallback only if no GEMINI_API_KEY is configured
    if strict:
        raise RuntimeError(f"GEMINI_API_KEY missing or voice_id not set for {who}")
    edge_v = v.get("hi_edge") if lang == "hi" else v.get("en_edge")
    if edge_v:
        key = hashlib.sha1(json.dumps(["edge", text, edge_v, v.get("hi_rate", "+0%"), "+0Hz", lang]).encode()).hexdigest()[:16]
        p = cache / f"{who}_{key}.wav"
        if not p.exists():
            _speak_edge(text, edge_v, v.get("hi_rate", "+0%"), "+0Hz", p)
        return sf.read(p, dtype="float32")[0]

    spec, speed = v.get("hi", v["en"]) if lang == "hi" else v["en"], v.get("speed", 1.0)
    key = hashlib.sha1(json.dumps([text, spec, speed, lang]).encode()).hexdigest()[:16]
    p = cache / f"{who}_{key}.wav"
    if not p.exists():
        a, sr = engine().create(text, voice=style(spec), speed=min(2.0, max(0.5, speed)), lang="hi" if lang == "hi" else "en-us")
        n = int(len(a) * SR / sr)          # NO pitch shifting!
        a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a)
        a = _voice_polish(_trim_edges(a))
        sf.write(p, a, SR)
    return sf.read(p, dtype="float32")[0]


# ---------- original synthesised sound effects (no copyright claims) ----------
def _t(d):
    return np.arange(int(d * SR)) / SR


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
    """Original deep-space ambient bed softly sitting under dialogue (no copyright claims)."""
    r = np.random.default_rng(seed)
    n = int(dur * SR) + SR
    t = np.arange(n, dtype=np.float32) / SR
    root = 55.0 * (2.0 ** (int(r.integers(-2, 4)) / 12.0))
    lfo1 = 0.55 + 0.45 * np.sin(2 * np.pi * 0.08 * t + float(r.random() * 6.28))
    lfo2 = 0.55 + 0.45 * np.sin(2 * np.pi * 0.13 * t + float(r.random() * 6.28))
    drone = (
        0.13 * np.sin(2 * np.pi * root * t)
        + 0.08 * np.sin(2 * np.pi * root * 1.5 * t) * lfo1
        + 0.05 * np.sin(2 * np.pi * root * 2.01 * t) * lfo2
        + 0.03 * np.sin(2 * np.pi * root * 3.0 * t) * lfo1
    )
    noise = r.normal(size=n).astype(np.float32)
    wind = np.convolve(noise, np.ones(600, dtype=np.float32) / 600.0, "same")
    wind *= 0.16 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.06 * t))
    out = (drone + wind).astype(np.float32)
    step = 1.6
    nt = _t(1.4).astype(np.float32)
    scale = [0, 3, 7, 10, 12, 15]
    for i in range(int(dur / step)):
        if r.random() < 0.6:
            continue
        f = root * 8.0 * (2.0 ** (int(r.choice(scale)) / 12.0))
        s = int(i * step * SR)
        bell = (np.sin(2 * np.pi * f * nt) + 0.3 * np.sin(4 * np.pi * f * nt)) * np.exp(-nt * 2.2)
        end = min(len(out), s + len(bell))
        out[s:end] += 0.055 * bell[:end - s]
    return out[: int(dur * SR)]


def timeline(ep, d, only=None):
    """Speak every line with dynamic gap/overlap timing (negative pause = interrupt overlap).
    No per-line loudness flattening; final mix is normalized to -14 LUFS in ffmpeg."""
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
            # Support negative pause / overlap (e.g. overlap: 0.15 or pause: -0.15)
            gap = float(b.get("pause", -float(b.get("overlap", 0))))
            now = max(0.0, now + gap)
            if b.get("say"):
                a = speak(b["say"], b["who"], lang, cache, mood=b.get("mood"), style_override=b.get("style"))
                clips.append((now, a))
                dur = len(a) / SR
            else:
                a, dur = None, float(b.get("hold", 1.0))
            b.update(t0=now, t1=now + dur, scene=sc["id"], wav=a)
            for s in ([b["sfx"]] if isinstance(b.get("sfx"), str) else b.get("sfx", [])):
                clips.append((max(0, now - .05), sfx(s)))
            beats.append(b)
            # Tight default gap (0.08s) so dialogue feels snappy; scripts can add pause: 0.4-0.7 before jokes
            now += dur + float(b.get("after", .08))
        now += .15
        scenes.append(dict(sc, t0=s0, t1=now))
    now += .5
    if scenes:
        scenes[-1]["t1"] = now
    mix = np.zeros(int(now * SR) + SR, np.float32)
    for at, a in clips:
        i = int(at * SR)
        a = a[: len(mix) - i]
        mix[i:i + len(a)] += a
    # Sidechain-style music ducking so music stays comfortably below dialogue
    speech = np.convolve(np.abs(mix[::480]), np.ones(40) / 40, "same")
    duck = 1 - .72 * np.clip(np.interp(np.arange(len(mix)), np.arange(len(speech)) * 480, speech) / .04, 0, 1)
    seed = int(hashlib.sha1(ep["id"].encode()).hexdigest()[:6], 16)
    m = music(len(mix) / SR, seed) * float(channel().get("music_level", .4))
    mix[: len(m)] += m * duck[: len(m)]
    # Gentle safety limiter only (actual -14 LUFS loudness happens once on final mix in ffmpeg)
    peak = np.max(np.abs(mix)) + 1e-9
    if peak > 0.96:
        mix *= (0.96 / peak)
    mix = mix[: int(now * SR)]
    fade = int(.4 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)
    return beats, scenes, now, mix
