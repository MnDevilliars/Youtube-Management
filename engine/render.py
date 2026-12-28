"""episode.yaml -> video. Lip-sync, camera, captions, thumbnail, Shorts."""
import math, multiprocessing as mp, os, subprocess
import numpy as np, skia, soundfile as sf
from .common import cast, channel, die, ffmpeg, load_ep, run
from . import draw as D
from .voice import SR, timeline


def captions(beats):
    out = []
    for b in beats:
        s = (b.get("caption") or b.get("say") or "").split()
        if not s: continue
        groups, cur = [], []
        for w in s:
            cur.append(w)
            if len(cur) >= 5 or (len(cur) >= 2 and w[-1] in ".?!,"): groups.append(cur); cur = []
        if cur:
            if groups and len(cur) == 1 and len(groups[-1]) < 5 and groups[-1][-1][-1] not in ".?!": groups[-1] += cur
            else: groups.append(cur)
        tot = sum(len(w) + 2 for w in s); t = b["t0"]; per = (b["t1"] - b["t0"]) / tot
        for g in groups:
            ws, g0 = [], t
            for w in g: ws.append((w, t)); t += (len(w) + 2) * per
            out.append((g0, t, ws, b["who"]))
    return out


def srt(caps, p):
    f = lambda t: f"{int(t//3600):02}:{int(t%3600//60):02}:{int(t%60):02},{int(t%1*1000):03}"
    p.write_text("\n".join(f"{i}\n{f(a)} --> {f(b)}\n{' '.join(w for w, _ in ws)}\n" for i, (a, b, ws, _) in enumerate(caps, 1)), encoding="utf-8")


class Show:
    """Everything needed to draw any single frame; workers each build one."""
    def __init__(self, beats, scenes, dur, fps, w, h):
        self.b, self.sc, self.dur, self.fps, self.w, self.h = beats, scenes, dur, fps, w, h
        self.cast, self.caps, self.n = cast(), captions(beats), int(dur * fps)
        self.vert = h > w
        self.env = []
        for b in beats:
            if b.get("wav") is None: self.env.append(None); continue
            st = SR // fps; a = b["wav"]; e = np.array([np.sqrt(np.mean(a[i:i + st] ** 2)) for i in range(0, len(a), st)])
            e = np.clip((e / (np.percentile(e, 92) + 1e-6)) ** .8, 0, 1); self.env.append(np.convolve(np.pad(e, 1, "edge"), [.2, .6, .2], "valid"))
        self.bg = {}
        self._camera()

    def pos(self, sc, who):
        ids = list(sc["cast"]); v = sc["cast"][who] or {}
        return v.get("x", 260 + 1400 * (ids.index(who) + .5) / len(ids)), v.get("y", D.FLOOR), v.get("scale", 1.0)

    def _target(self, b, sc, k):
        if b is None or b.get("cam") == "wide" or not b.get("who") or b["who"] not in sc["cast"]:
            z = 1.0; x, y = D.W / 2, D.H / 2
        else:
            x, fy, s = self.pos(sc, b["who"]); hgt = self.cast[b["who"]]["height"] * s
            z = {"close": 2.1, "medium": 1.5}.get(b.get("cam") or ("medium" if k % 2 else "loose"), 1.18)
            y = fy - hgt * .62
        if self.vert:
            z = max(z, 1.25) * .82 if b and b.get("who") else 1.0
            if b and b.get("show"): y -= 150 / z
        elif b and b.get("show"): z, x, y = 1.0, D.W / 2, D.H / 2
        base = self.h / D.H; vw, vh = self.w / (base * z), D.H / z
        x = min(max(x, vw / 2 - 60), D.W - vw / 2 + 60) if vw < D.W else D.W / 2
        y = min(max(y, vh / 2 - 60), D.H - vh / 2 + 30) if not self.vert else min(y, D.H - vh / 2 + 120)
        return x, y, z

    def _camera(self):
        self.cam, cur, last, k = [], None, None, 0
        for f in range(self.n):
            t = f / self.fps; sc = self.scene(t); i = self.beat(t, sc)
            tg = self._target(self.b[i] if i is not None else None, sc, i or 0)
            if cur is None or sc["id"] != last: cur = tg
            else: cur = tuple(c + (g - c) * (1 - math.exp(-7.5 / self.fps)) for c, g in zip(cur, tg))
            last = sc["id"]; self.cam.append(cur)

    def scene(self, t): return next((s for s in self.sc if t < s["t1"]), self.sc[-1])

    def beat(self, t, sc):
        r = None
        for i, b in enumerate(self.b):
            if b["scene"] == sc["id"] and b["t0"] <= t + .1: r = i
        if r is None: r = next(i for i, b in enumerate(self.b) if b["scene"] == sc["id"])
        return r

    def frame(self, c, f, caption=True):
        t = f / self.fps; sc = self.scene(t); i = self.beat(t, sc); b = self.b[i]
        x, y, z = self.cam[min(f, self.n - 1)]; base = self.h / D.H * z
        x += math.sin(t * .5) * 5; y += math.cos(t * .4) * 4
        c.save(); c.translate(self.w / 2, self.h / 2); c.scale(base, base); c.translate(-x, -y)
        if sc["bg"] not in self.bg:
            r = skia.PictureRecorder(); D.SETS[sc["bg"]](r.beginRecording(skia.Rect.MakeLTRB(-D.W, -D.H, 2 * D.W, 2 * D.H)))
            pic = r.finishRecordingAsPicture(); S = 1.5; s = skia.Surface(int(2500 * S), int(1900 * S)); k = s.getCanvas(); k.scale(S, S); k.translate(290, 500); k.drawPicture(pic); self.bg[sc["bg"]] = s.makeImageSnapshot()
        c.drawImageRect(self.bg[sc["bg"]], skia.Rect.MakeXYWH(-290, -500, 2500, 1900), skia.SamplingOptions(skia.FilterMode.kLinear))
        spk = b.get("who"); sx = self.pos(sc, spk)[0] if spk in sc["cast"] else D.W / 2
        order = sorted(sc["cast"], key=lambda q: -self.cast[q]["height"])
        for who in order:
            px, py, ps = self.pos(sc, who); mood = (sc["cast"][who] or {}).get("mood", "calm"); g = "none"; seed = sum(map(ord, who)) % 17
            for bb in self.b[: i + 1]:
                if bb["scene"] == sc["id"]:
                    if bb.get("who") == who: mood, g = bb.get("mood", mood), "none"
                    mood = (bb.get("react") or {}).get(who, mood)
            on = who == spk and b["t0"] <= t < b["t1"]
            if who == spk and t < b["t1"] + .35: g = b.get("do", "none")
            m = 0.0
            if on and self.env[i] is not None: m = float(self.env[i][min(len(self.env[i]) - 1, int((t - b["t0"]) * self.fps))])
            hop = abs(math.sin((t - b["t0"]) * 9)) * 26 * max(0, 1 - (t - b["t0"]) * 1.8) if who == spk and b["t0"] <= t and (mood in ("shout", "panic")) else 0
            look = 0 if who == spk else (1 if sx > px else -1)
            D.character(c, self.cast[who], t, px, py - hop, ps, mood, m, g, look, seed, on)
        c.restore()
        if b.get("show") and t >= b["t0"] - .05: D.diagram(c, b["show"], t - b["t0"] + .05, self.w, self.h)
        if caption: self._caption(c, t)

    def _caption(self, c, t):
        cp = next((q for q in self.caps if q[0] <= t < q[1] + .1), None)
        if not cp: return
        size = self.w * (.078 if self.vert else .038); f = skia.Font(D.TF, size); sp = size * .26
        ws = cp[2]; rows, cur, cw = [], [], 0
        for w, wt in ws:
            m = f.measureText(w)
            if cur and cw + m > self.w * .86: rows.append(cur); cur, cw = [], 0
            cur.append((w, wt, m)); cw += m + sp
        rows.append(cur)
        y0 = self.h * (.75 if self.vert else .925) - (len(rows) - 1) * size * 1.05 * (0 if self.vert else 1)
        act = max((wt for _, wt in ws if wt <= t + .02), default=None)
        for r, row in enumerate(rows):
            x = self.w / 2 - (sum(m for *_, m in row) + sp * (len(row) - 1)) / 2
            for w, wt, m in row:
                D.text(c, w, x, y0 + r * size * 1.05, size, "#FFD84D" if wt == act else "#FFFFFF", "l", size * .26); x += m + sp


def _work(a):
    show_args, lo, hi, out = a
    s = Show(*show_args); buf = np.zeros((s.h, s.w, 4), np.uint8); surf = skia.Surface(buf); c = surf.getCanvas()
    p = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra" if skia.kN32_ColorType == skia.kBGRA_8888_ColorType else "rgba", "-s", f"{s.w}x{s.h}", "-r", str(s.fps), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-threads", "2", out], stdin=subprocess.PIPE)
    for f in range(lo, hi):
        c.clear(0xFF000000); s.frame(c, f); surf.flushAndSubmit(); p.stdin.write(buf)
    p.stdin.close()
    if p.wait(): raise RuntimeError("ffmpeg chunk failed")


def render(ep_id, short=None):
    """short=None -> long video. short=<name in shorts:> -> vertical 1080x1920 cut."""
    d, ep = load_ep(ep_id); cf = channel(); only = None; w, h, name = cf["width"], cf["height"], "long"
    if short:
        sh = next((s for s in ep.get("shorts", []) if s["name"] == short), None) or die(f"no short named {short}")
        only, w, h, name = sh["scenes"], 1080, 1920, f"short_{short}"
    print("voices..."); beats, scenes, dur, mix = timeline(ep, d, only)
    if not scenes: die("no scenes selected")
    b = d / "build"; wav = b / f"{name}.wav"; sf.write(wav, mix, SR)
    args = (beats, scenes, dur, cf["fps"], w, h); n = int(dur * cf["fps"]); k = max(1, min(os.cpu_count() or 1, 6)); cut = [n * i // k for i in range(k + 1)]
    parts = [str(b / f"{name}_{i}.mp4") for i in range(k)]
    print(f"drawing {n} frames ({dur:.1f}s) on {k} cores...")
    with mp.get_context("spawn").Pool(k) as pool: pool.map(_work, [(args, cut[i], cut[i + 1], parts[i]) for i in range(k)])
    lst = b / f"{name}.txt"; lst.write_text("".join(f"file '{os.path.basename(p)}'\n" for p in parts))
    out = d / f"{name}.mp4"
    run([ffmpeg(), "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out])
    for p in parts: os.remove(p)
    srt(captions(beats), d / f"{name}.srt"); print("wrote", out)
    return out


def thumbnail(ep_id):
    d, ep = load_ep(ep_id); th = ep["thumbnail"]; w, h = 1280, 720; s = skia.Surface(w, h); c = s.getCanvas(); ca = cast()
    c.save(); c.scale(w / D.W, h / D.H); D.SETS[th.get("bg", "space")](c); c.restore()
    c.drawRect(skia.Rect.MakeWH(w, h), skia.Paint(Shader=skia.GradientShader.MakeRadial((w * .6, h * .5), w * .75, [D.col("#FFFFFF", .10), D.col("#0B0A2A", .72)])))
    for q in th["cast"]:
        D.character(c, ca[q["who"]], .8, q["x"] * w, q.get("y", 1.06) * h, q.get("scale", 1.3), q.get("mood", "panic"), q.get("mouth", .8), q.get("do", "none"), q.get("look", 0), 2, True)
    for j, l in enumerate(th["text"][:2]):
        D.text(c, l, 48, 150 + j * 148, 150, "#FFD84D" if j == 0 else "#FFFFFF", "l", 34)
    out = d / "thumbnail.png"; s.makeImageSnapshot().save(str(out), skia.kPNG); print("wrote", out)
    return out


def cast_sheet(out):
    ca = cast()
    items = list(ca.items())
    # Main 1920x1080 cast sheet (clean grid for all Solar System characters)
    s = skia.Surface(1920, 1080); c = s.getCanvas(); D.set_orbit_space(c)
    D.text(c, "ORBIT HOUSE  ·  SOLAR SYSTEM CAST", 960, 82, 62, "#FFD84D", stroke=16)
    cols = 5
    rows = (len(items) + cols - 1) // cols
    cell_w = 1780 / cols
    cell_h = 910 / rows
    for i, (k, v) in enumerate(items):
        row, col_i = divmod(i, cols)
        in_row = min(cols, len(items) - row * cols)
        row_start = 960 - (in_row * cell_w) / 2
        cx = row_start + (col_i + 0.5) * cell_w
        base_y = 148 + row * cell_h + cell_h * 0.68
        r = float(v.get("radius", 110))
        fit_scale = min(0.88, (cell_w * 0.21) / max(r, 1.0), (cell_h * 0.20) / max(r, 1.0))
        if v.get("texture") in ("saturn", "blackhole", "comet"):
            fit_scale *= 0.86
        mood = v.get("default_mood", "calm")
        D.character(c, v, 0.8 + i * 0.3, cx, base_y, fit_scale, mood, 0.0, "none", 0.0, i, False)
        is_hero = v.get("role") == "hero"
        D.text(c, v["name"].upper() if is_hero else v["name"], cx, base_y + 34, 34, "#FFD84D" if is_hero else "#FFFFFF", stroke=9)
        sub = f"{v['stands_for']}  ·  {v.get('gender','?')[0].upper()}  ·  Aggr {v.get('aggression','-')}/10"
        D.text(c, sub, cx, base_y + 68, 19, "#9FE6FF", stroke=5)
    s.makeImageSnapshot().save(str(out), skia.kPNG); print("wrote", out)
    # Also save individual PNG card per character
    from pathlib import Path
    card_dir = Path(out).parent / "characters"
    card_dir.mkdir(parents=True, exist_ok=True)
    for i, (k, v) in enumerate(items):
        cs = skia.Surface(900, 900); cc = cs.getCanvas()
        bg_fn = D.set_sun_core if k == "sol" else D.set_eclipse if k == "void" else D.set_ice_edge if k in ("ura", "nep", "comet", "pluto") else D.set_asteroid_belt if k in ("jo", "rusty", "ast") else D.set_orbit_space
        cc.save(); cc.scale(900 / D.W, 900 / D.H); bg_fn(cc); cc.restore()
        r = float(v.get("radius", 110))
        sc = (170.0 / r) if v.get("texture") in ("saturn", "blackhole", "comet") else (210.0 / r)
        mood = v.get("default_mood", "calm")
        D.character(cc, v, 0.9 + i * 0.25, 450, 420 + r * sc * 1.1, sc, mood, 0.35 if mood in ("shout", "panic") else 0.0, "none", 0.0, i, False)
        is_hero = v.get("role") == "hero"
        title = v["name"].upper() if v["name"].lower() == v["stands_for"].lower() else f"{v['name'].upper()}  ({v['stands_for'].upper()})"
        if is_hero:
            title = "EARTH  ·  MAIN HERO"
        D.text(cc, title, 450, 748, 48, "#FFD84D", stroke=14)
        D.text(cc, f"Gender: {v.get('gender','?').title()}  ·  Aggression: {v.get('aggression','-')}/10  ·  Mood: {mood}", 450, 804, 28, "#C7F0FF", stroke=8)
        D.text(cc, f"Voice (EN): {v['voice']['en']}   |   Voice (HI): {v['voice'].get('hi','-')}", 450, 846, 22, "#A8B6D8", stroke=6)
        p = card_dir / f"{k}.png"
        cs.makeImageSnapshot().save(str(p), skia.kPNG); print("wrote", p)
