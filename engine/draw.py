"""Orbit House original Solar System renderer: textured 3D-shaded planets, expressive faces, cosmic sets, diagrams."""
import math, random
import skia
from .common import ROOT

W, H, FLOOR = 1920, 1080, 740
INK = "#131026"
TF = skia.Typeface.MakeFromFile(str(ROOT / "assets/fonts/Baloo2-ExtraBold.ttf"))


def col(h, a=1.0):
    h = h.lstrip("#")
    return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(max(0, min(1, a)) * 255))


def mix(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    t = max(0.0, min(1.0, t))
    return "#" + "".join(f"{int(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}" for i in (0, 2, 4))


def fill(c, a=1.0):
    return skia.Paint(AntiAlias=True, Color=col(c, a))


def line(c=INK, w=7, a=1.0):
    return skia.Paint(AntiAlias=True, Color=col(c, a), Style=skia.Paint.kStroke_Style, StrokeWidth=w,
                      StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)


def path(*cmds):
    p = skia.Path()
    for c in cmds:
        {"M": p.moveTo, "L": p.lineTo, "Q": p.quadTo, "C": p.cubicTo}[c[0]](*c[1:]) if c[0] != "Z" else p.close()
    return p


def shape(c, p, f, w=7):
    c.drawPath(p, fill(f))
    c.drawPath(p, line(w=w))


def rr(x, y, w, h, r):
    return skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)


def text(c, s, x, y, size, color="#FFFFFF", align="c", stroke=0, sc=INK):
    f = skia.Font(TF, size)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    w = f.measureText(s)
    x -= w / 2 if align == "c" else w if align == "r" else 0
    b = skia.TextBlob.MakeFromString(s, f)
    if stroke:
        c.drawTextBlob(b, x, y, line(sc, stroke))
    c.drawTextBlob(b, x, y, fill(color))
    return w


def wrap(s, size, maxw):
    f, out, cur = skia.Font(TF, size), [], ""
    for w in str(s).split():
        t = (cur + " " + w).strip()
        if f.measureText(t) > maxw and cur:
            out.append(cur)
            cur = w
        else:
            cur = t
    return out + [cur]


# mood: (brow tilt, brow lift, eye height, mouth curve, mouth width, pupil scale)
MOODS = {
    "calm":     (0.0,   2, 1.00,  0.30, 0.95, 1.00),
    "happy":    (-0.12, 8, 1.02,  0.95, 1.25, 1.08),
    "smug":     (0.22, -2, 0.58,  0.65, 0.92, 0.92),
    "panic":    (-0.42, 18, 1.28, -0.75, 1.12, 0.68),
    "angry":    (0.55, -8, 0.80, -0.68, 1.02, 0.88),
    "sad":      (-0.38, 6, 0.82, -0.82, 0.80, 1.10),
    "confused": (-0.22, 11, 1.06, -0.18, 0.72, 0.95),
    "shout":    (0.32, 10, 1.14,  0.22, 1.38, 0.80),
}
GESTURES = ("none", "point", "shrug", "wave", "hips", "hands_up", "facepalm")


# ------------------------------------------------------------------ planet textures
def _draw_crater(c, x, y, r, base, dark, light):
    c.drawCircle(x, y, r, fill(dark, 0.55))
    c.drawCircle(x - r * 0.14, y - r * 0.14, r * 0.82, fill(mix(base, dark, 0.35), 0.75))
    c.drawArc(skia.Rect.MakeLTRB(x - r * 0.86, y - r * 0.86, x + r * 0.86, y + r * 0.86), 205, 110, False,
              line(light, max(2, r * 0.14), 0.55))


def _solar_corona(c, r, t, color, accent):
    for i in range(18):
        ang = i * (2 * math.pi / 18) + math.sin(t * 0.9 + i) * 0.08
        ln = r * (1.16 + 0.10 * math.sin(t * 4.2 + i * 1.9))
        a1, a2 = ang - 0.14, ang + 0.14
        p = path(
            ("M", math.cos(a1) * r * 0.92, math.sin(a1) * r * 0.92),
            ("Q", math.cos(ang - 0.04) * ln * 0.98, math.sin(ang - 0.04) * ln * 0.98, math.cos(ang) * ln, math.sin(ang) * ln),
            ("Q", math.cos(ang + 0.04) * ln * 0.98, math.sin(ang + 0.04) * ln * 0.98, math.cos(a2) * r * 0.92, math.sin(a2) * r * 0.92),
            ("Z",),
        )
        c.drawPath(p, fill(accent if i % 2 == 0 else color, 0.88))
        c.drawPath(p, line(mix(accent, "#3A0D00", 0.35), 3, 0.45))


def _planet_surface(c, tex, r, s, t):
    base, belly, accent = s["color"], s["belly"], s["accent"]
    if tex == "sun":
        g = skia.GradientShader.MakeRadial((-r * 0.25, -r * 0.25), r * 1.35, [col("#FFF3A1"), col("#FFC02E"), col("#F98617"), col("#D94214")])
        c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=g))
        rng = random.Random(11)
        for _ in range(28):
            px, py = rng.uniform(-r * 0.9, r * 0.9), rng.uniform(-r * 0.9, r * 0.9)
            pr = rng.uniform(r * 0.08, r * 0.22)
            c.drawCircle(px, py, pr, fill("#FFE566" if rng.random() > 0.45 else "#E04A14", 0.22))
    elif tex == "mercury":
        g = skia.GradientShader.MakeRadial((-r * 0.3, -r * 0.3), r * 1.4, [col("#C8C6CC"), col(base), col("#59575E")])
        c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=g))
        for cx, cy, cr in ((-0.52, -0.35, 0.22), (0.48, -0.22, 0.16), (-0.28, 0.56, 0.20), (0.56, 0.42, 0.18),
                           (0.08, -0.68, 0.14), (-0.70, 0.18, 0.14), (0.18, 0.72, 0.11)):
            _draw_crater(c, cx * r, cy * r, cr * r, base, "#4A484F", "#DCDCE2")
    elif tex == "venus":
        g = skia.GradientShader.MakeRadial((-r * 0.28, -r * 0.28), r * 1.45, [col("#FFF0B8"), col(base), col("#9E541E")])
        c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=g))
        drift = math.sin(t * 0.45) * r * 0.06
        for y, h, clr, a in ((-0.62, 0.22, "#F9E2A2", 0.55), (-0.30, 0.20, "#C97A34", 0.45),
                             (0.05, 0.24, "#F5D085", 0.50), (0.38, 0.20, "#B86026", 0.48), (0.68, 0.18, "#E8B86B", 0.52)):
            p = path(("M", -r * 1.2, (y + h * 0.3) * r),
                     ("Q", -r * 0.3 + drift, (y - h * 0.6) * r, r * 0.3 + drift, (y + h * 0.5) * r),
                     ("Q", r * 0.8 + drift, (y - h * 0.2) * r, r * 1.2, (y + h * 0.2) * r),
                     ("L", r * 1.2, (y + h) * r), ("L", -r * 1.2, (y + h) * r), ("Z",))
            c.drawPath(p, fill(clr, a))
    elif tex == "earth":
        g = skia.GradientShader.MakeRadial((-r * 0.28, -r * 0.28), r * 1.45, [col("#5BC4FF"), col("#2282C9"), col("#104480")])
        c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=g))
        # Stylized continents
        c.drawPath(path(("M", -r * 0.88, -r * 0.38), ("C", -r * 0.55, -r * 0.72, -r * 0.18, -r * 0.60, -r * 0.24, -r * 0.28),
                        ("C", -r * 0.30, -r * 0.05, -r * 0.62, r * 0.05, -r * 0.88, -r * 0.08), ("Z",)), fill("#4EB857"))
        c.drawPath(path(("M", r * 0.18, -r * 0.62), ("C", r * 0.58, -r * 0.70, r * 0.90, -r * 0.35, r * 0.72, -r * 0.05),
                        ("C", r * 0.55, r * 0.15, r * 0.25, -r * 0.12, r * 0.15, -r * 0.32), ("Z",)), fill("#52C05B"))
        c.drawPath(path(("M", r * 0.10, r * 0.28), ("C", r * 0.42, r * 0.20, r * 0.66, r * 0.48, r * 0.48, r * 0.78),
                        ("C", r * 0.26, r * 0.88, r * 0.02, r * 0.66, r * 0.10, r * 0.28), ("Z",)), fill("#48A84F"))
        c.drawPath(path(("M", -r * 0.78, r * 0.32), ("C", -r * 0.48, r * 0.24, -r * 0.32, r * 0.52, -r * 0.52, r * 0.82),
                        ("C", -r * 0.76, r * 0.78, -r * 0.92, r * 0.55, -r * 0.78, r * 0.32), ("Z",)), fill("#68C25D"))
        # Polar caps
        c.drawOval(skia.Rect.MakeXYWH(-r * 0.46, -r * 1.12, r * 0.92, r * 0.32), fill("#EFFBFF", 0.95))
        c.drawOval(skia.Rect.MakeXYWH(-r * 0.52, r * 0.82, r * 1.04, r * 0.32), fill("#EFFBFF", 0.92))
        # Drifting cloud wisps
        cd = math.sin(t * 0.5) * r * 0.08
        for cx, cy, cw, ch in ((-0.52, -0.58, 0.48, 0.12), (0.48, 0.18, 0.54, 0.13), (-0.30, 0.62, 0.44, 0.10)):
            c.drawRRect(rr((cx + cd / r) * r, cy * r, cw * r, ch * r, ch * r * 0.5), fill("#FFFFFF", 0.58))
        # Subtle golden city-light glints on the shaded night side (Earth Hero detail)
        for lx, ly in ((0.46, -0.22), (0.56, -0.18), (0.62, -0.12), (0.52, 0.05), (0.68, 0.14), (0.44, 0.38)):
            c.drawCircle(lx * r, ly * r, max(2.2, r * 0.022), fill("#FFE58F", 0.78))
    elif tex == "moon":
        g = skia.GradientShader.MakeRadial((-r * 0.3, -r * 0.3), r * 1.4, [col("#E7EAF2"), col(base), col("#6E7382")])
        c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=g))
        for cx, cy, cr in ((-0.45, -0.45, 0.24), (0.50, -0.10, 0.20), (-0.52, 0.38, 0.18), (0.28, 0.58, 0.16), (0.05, -0.70, 0.13)):
            _draw_crater(c, cx * r, cy * r, cr * r, base, "#737888", "#F4F6FA")
    elif tex == "mars":
        g = skia.GradientShader.MakeRadial((-r * 0.28, -r * 0.28), r * 1.4, [col("#F08B5A"), col(base), col("#7A2814")])
        c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=g))
        for ox, oy, ow, oh in ((-0.75, -0.42, 0.72, 0.36), (0.22, 0.36, 0.78, 0.38), (-0.38, 0.52, 0.58, 0.26)):
            c.drawOval(skia.Rect.MakeXYWH(ox * r, oy * r, ow * r, oh * r), fill("#8C2F18", 0.35))
        c.drawOval(skia.Rect.MakeXYWH(-r * 0.38, -r * 1.12, r * 0.76, r * 0.28), fill("#FFF2EB", 0.90))
        _draw_crater(c, -r * 0.52, r * 0.22, r * 0.14, base, "#7A2512", "#F4A47C")
        _draw_crater(c, r * 0.54, -r * 0.42, r * 0.12, base, "#7A2512", "#F4A47C")
    elif tex == "jupiter":
        g = skia.GradientShader.MakeLinear([(0, -r), (0, r)], [col("#C8A986"), col("#F2DFC0"), col("#B77647"), col("#EED5AE"), col("#9E5E35"), col("#DFBE94"), col("#8C6A4A")])
        c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=g))
        for y, h, clr, a in ((-0.72, 0.14, "#A86C42", 0.65), (-0.42, 0.18, "#8F4F2B", 0.55), (-0.08, 0.15, "#F9EAD2", 0.60),
                             (0.22, 0.18, "#A65A34", 0.65), (0.50, 0.14, "#F5E2C4", 0.58), (0.72, 0.14, "#8A5438", 0.62)):
            c.drawRect(skia.Rect.MakeXYWH(-r * 1.1, y * r, r * 2.2, h * r), fill(clr, a))
        # Iconic Great Red Spot
        c.drawOval(skia.Rect.MakeXYWH(r * 0.26, r * 0.34, r * 0.48, r * 0.26), fill("#C94A2A", 0.92))
        c.drawOval(skia.Rect.MakeXYWH(r * 0.33, r * 0.39, r * 0.32, r * 0.15), fill("#E8774E", 0.72))
        c.drawOval(skia.Rect.MakeXYWH(r * 0.26, r * 0.34, r * 0.48, r * 0.26), line("#8C2B14", 3, 0.6))
    elif tex == "saturn":
        g = skia.GradientShader.MakeLinear([(0, -r), (0, r)], [col("#EBD6A7"), col("#D4B06E"), col("#F6E7C1"), col("#C69E58"), col("#EAD2A0")])
        c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=g))
        for y, h, clr, a in ((-0.58, 0.15, "#C7A466", 0.45), (-0.22, 0.16, "#FAF0D4", 0.50), (0.20, 0.18, "#B8904C", 0.42), (0.56, 0.15, "#F2DFB4", 0.48)):
            c.drawRect(skia.Rect.MakeXYWH(-r * 1.1, y * r, r * 2.2, h * r), fill(clr, a))
    elif tex == "uranus":
        g = skia.GradientShader.MakeRadial((-r * 0.28, -r * 0.28), r * 1.45, [col("#B8F9FF"), col(base), col("#328B99")])
        c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=g))
        c.save()
        c.rotate(72)
        c.drawRect(skia.Rect.MakeXYWH(-r * 1.1, -r * 0.18, r * 2.2, r * 0.34), fill("#A4F0F7", 0.28))
        c.drawRect(skia.Rect.MakeXYWH(-r * 1.1, r * 0.30, r * 2.2, r * 0.18), fill("#3B9AA8", 0.25))
        c.restore()
    elif tex == "neptune":
        g = skia.GradientShader.MakeRadial((-r * 0.28, -r * 0.28), r * 1.45, [col("#5F8DFF"), col(base), col("#12266B")])
        c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=g))
        for y, h, clr, a in ((-0.55, 0.12, "#80A8FF", 0.38), (-0.25, 0.16, "#1B3EA8", 0.45), (0.26, 0.14, "#16308A", 0.48), (0.54, 0.12, "#89B4FF", 0.36)):
            c.drawRect(skia.Rect.MakeXYWH(-r * 1.1, y * r, r * 2.2, h * r), fill(clr, a))
        # Dark storm vortex
        c.drawOval(skia.Rect.MakeXYWH(-r * 0.62, r * 0.26, r * 0.42, r * 0.24), fill("#122261", 0.72))
        c.drawRRect(rr(r * 0.20, -r * 0.56, r * 0.50, r * 0.08, 6), fill("#B8D4FF", 0.55))
    elif tex == "pluto":
        g = skia.GradientShader.MakeRadial((-r * 0.3, -r * 0.3), r * 1.45, [col("#EBD9C8"), col(base), col("#6E4F3D")])
        c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=g))
        c.drawOval(skia.Rect.MakeXYWH(-r * 0.85, -r * 0.65, r * 0.80, r * 0.52), fill("#8A624B", 0.42))
        # Iconic pale heart-shaped basin
        hp = path(("M", r * 0.16, r * 0.42),
                  ("C", -r * 0.18, r * 0.18, -r * 0.12, -r * 0.08, r * 0.16, r * 0.06),
                  ("C", r * 0.44, -r * 0.08, r * 0.50, r * 0.18, r * 0.16, r * 0.42), ("Z",))
        c.drawPath(hp, fill("#F7EFE6", 0.86))
    elif tex == "asteroid":
        g = skia.GradientShader.MakeRadial((-r * 0.3, -r * 0.3), r * 1.45, [col("#A89A8F"), col(base), col("#3D342E")])
        c.drawCircle(0, 0, r * 1.15, skia.Paint(AntiAlias=True, Shader=g))
        for cx, cy, cr in ((-0.52, -0.35, 0.24), (0.50, -0.18, 0.20), (-0.28, 0.54, 0.22), (0.48, 0.44, 0.16)):
            _draw_crater(c, cx * r, cy * r, cr * r, base, "#3A312C", "#C4B6AC")
    elif tex == "comet":
        g = skia.GradientShader.MakeRadial((-r * 0.28, -r * 0.28), r * 1.4, [col("#FFFFFF"), col("#9CF2FF"), col("#2AA4D4")])
        c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=g))
        for cx, cy, cr in ((-0.40, -0.35, 0.18), (0.45, 0.25, 0.16), (-0.15, 0.52, 0.14)):
            c.drawCircle(cx * r, cy * r, cr * r, fill("#FFFFFF", 0.48))
    elif tex == "blackhole":
        g = skia.GradientShader.MakeRadial((0, 0), r * 1.05, [col("#020206"), col("#090612"), col("#1A0B04")])
        c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=g))
    else:  # probe (Fax)
        g = skia.GradientShader.MakeRadial((-r * 0.3, -r * 0.3), r * 1.4, [col("#99B0CF"), col(base), col("#34405A")])
        c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Shader=g))
        c.drawRRect(rr(-r * 0.78, -r * 0.52, r * 1.56, r * 1.04, r * 0.36), fill("#10242A", 0.85))
        c.drawRRect(rr(-r * 0.78, -r * 0.52, r * 1.56, r * 1.04, r * 0.36), line(accent, 4, 0.9))


def _rings(c, tex, r, front=False):
    if tex == "saturn":
        c.save()
        c.rotate(-14)
        for rx, ry, sw, clr, a in ((1.92, 0.52, 26, "#EAD4A6", 0.92), (1.68, 0.44, 18, "#C7A468", 0.85), (1.48, 0.38, 12, "#F7E9C8", 0.88)):
            rect = skia.Rect.MakeLTRB(-r * rx, -r * ry, r * rx, r * ry)
            c.drawArc(rect, 0 if front else 180, 180, False, line(clr, sw * (r / 132), a))
            c.drawArc(rect, 0 if front else 180, 180, False, line(INK, 3, 0.45))
        c.restore()
    elif tex == "uranus":
        c.save()
        c.rotate(72)
        rect = skia.Rect.MakeLTRB(-r * 1.62, -r * 0.36, r * 1.62, r * 0.36)
        c.drawArc(rect, 0 if front else 180, 180, False, line("#B8F4FA", max(6, r * 0.09), 0.55))
        c.restore()
    elif tex == "blackhole":
        c.save()
        c.rotate(-10)
        for rx, ry, sw, clr, a in ((2.02, 0.50, 26, "#FF5500", 0.78), (1.76, 0.42, 18, "#FF9E1A", 0.90), (1.50, 0.34, 10, "#FFE88A", 0.95)):
            rect = skia.Rect.MakeLTRB(-r * rx, -r * ry, r * rx, r * ry)
            c.drawArc(rect, 0 if front else 180, 180, False, line(clr, sw * (r / 122), a))
        c.restore()


# ------------------------------------------------------------------ expressive face rig (2.5D turn, curved brows, smooth blinks, lower-lid squint)
def _smooth_blink(t, seed, mood):
    if mood in ("panic", "shout"):
        return 0.0
    p = (t + seed * 0.73) % 3.85
    if p < 0.08:
        return p / 0.08            # smooth 2-frame close
    if p < 0.13:
        return 1.0                 # brief hold
    if p < 0.21:
        return 1.0 - (p - 0.13) / 0.08  # smooth 2-frame open
    return 0.0


def _face(c, r, s, t, mood, mouth, look, seed):
    tilt, lift, eh, curve, mw, pscale = MOODS[mood]
    blink = _smooth_blink(t, seed, mood)
    # 2.5D head-turn parallax across the spherical face
    face_dx = look * r * 0.13
    ex_off = r * 0.275
    ey = -r * (0.18 if s.get("texture") in ("saturn", "blackhole") else 0.08)
    gx = look * r * 0.048
    is_bh = s.get("texture") == "blackhole"
    lid_clr = s["color"]

    c.save()
    c.translate(face_dx, 0)

    # Subtle blush cheeks for happy / panic / calm
    if mood in ("happy", "panic", "calm"):
        ba = 0.42 if mood == "happy" else 0.34 if mood == "panic" else 0.18
        c.drawOval(skia.Rect.MakeXYWH(-ex_off - r * 0.16, ey + r * 0.19, r * 0.22, r * 0.11), fill("#FF7D8E", ba))
        c.drawOval(skia.Rect.MakeXYWH(ex_off - r * 0.06, ey + r * 0.19, r * 0.22, r * 0.11), fill("#FF7D8E", ba))

    # Eyes with 2.5D foreshortening + smooth blinks + lower-lid squint
    for sd in (-1, 1):
        foreshort = 1.0 - max(0.0, sd * look) * 0.12
        er_x = r * 0.19 * foreshort
        er_y = max(r * 0.02, r * 0.22 * eh * (1.0 - 0.88 * blink))
        cx = sd * ex_off
        eye_fill = "#FFE28A" if is_bh else "#FFFFFF"
        oval = skia.Rect.MakeXYWH(cx - er_x, ey - er_y, er_x * 2, er_y * 2)
        c.drawOval(oval, fill(eye_fill))
        if blink < 0.72:
            ep = skia.Path()
            ep.addOval(oval)
            c.save()
            c.clipPath(ep, True)
            pr = r * 0.095 * pscale * (0.94 + 0.06 * math.sin(t * 5.0 + seed))
            px = cx + gx
            py = ey + (r * 0.025 if mood == "smug" else 0.0)
            c.drawCircle(px, py, pr, fill(INK))
            c.drawCircle(px - pr * 0.32, py - pr * 0.34, pr * 0.36, fill("#FFFFFF"))
            # Upper eyelid droop for smug / angry / sad
            upper_frac = 0.44 if mood == "smug" else 0.18 if mood == "angry" else 0.12 if mood == "sad" else 0.0
            if upper_frac > 0.0:
                c.drawRect(skia.Rect.MakeXYWH(cx - er_x - 3, ey - er_y - 3, er_x * 2 + 6, er_y * 2 * upper_frac), fill(lid_clr))
                ly = ey - er_y + er_y * 2 * upper_frac
                c.drawLine(cx - er_x, ly, cx + er_x, ly, line(INK, max(4, r * 0.05)))
            # Lower-lid squint for happy / smug / angry
            lower_frac = 0.24 if mood == "happy" else 0.16 if mood == "smug" else 0.12 if mood == "angry" else 0.0
            if lower_frac > 0.0:
                ly_b = ey + er_y - er_y * 2 * lower_frac
                c.drawRect(skia.Rect.MakeXYWH(cx - er_x - 3, ly_b, er_x * 2 + 6, er_y * 2 * lower_frac + 4), fill(lid_clr))
                c.drawArc(skia.Rect.MakeXYWH(cx - er_x, ly_b - er_y * 0.25, er_x * 2, er_y * 0.5), 180, 180, False, line(INK, max(3.5, r * 0.042)))
            c.restore()
        c.drawOval(oval, line("#FF6600" if is_bh else INK, max(4, r * 0.055)))

        # Organic curved Bezier eyebrows (dip slightly on blink)
        by = ey - r * 0.24 * eh - r * 0.10 - lift * (r / 120) + blink * r * 0.08
        in_x = cx - sd * er_x * 0.96
        out_x = cx + sd * er_x * 1.00
        in_y = by + tilt * r * 0.18
        out_y = by - tilt * r * 0.11
        mid_x = (in_x + out_x) * 0.5
        mid_y = (in_y + out_y) * 0.5 - (r * 0.075 if mood in ("happy", "panic", "confused") else -r * 0.025 if mood == "angry" else r * 0.03)
        c.drawPath(path(("M", in_x, in_y), ("Q", mid_x, mid_y, out_x, out_y)),
                   line("#FFB84D" if is_bh else INK, max(6.5, r * 0.082)))

    # Mouth (animated lip-sync)
    my = r * (0.24 if s.get("texture") == "saturn" else 0.16 if is_bh else 0.34)
    mhw = r * 0.24 * mw
    open_h = max(0.0, mouth) * r * 0.24 + (r * 0.14 if mood == "shout" else r * 0.08 if mood == "panic" else 0.0)
    if open_h > r * 0.04:
        if curve < -0.2:
            mp = path(
                ("M", -mhw, my + open_h * 0.28),
                ("Q", 0, my - open_h * 0.95, mhw, my + open_h * 0.28),
                ("Q", 0, my + open_h * 0.85, -mhw, my + open_h * 0.28),
                ("Z",),
            )
        else:
            mp = path(
                ("M", -mhw, my),
                ("Q", 0, my - open_h * 0.35 * curve, mhw, my),
                ("Q", 0, my + open_h * 1.45, -mhw, my),
                ("Z",),
            )
        c.drawPath(mp, fill("#3A0D1E"))
        c.save()
        c.clipPath(mp, True)
        c.drawRect(skia.Rect.MakeXYWH(-mhw, my - open_h * 0.35, mhw * 2, open_h * 0.42), fill("#FFFFFF"))
        c.drawOval(skia.Rect.MakeXYWH(-mhw * 0.58, my + open_h * 0.32, mhw * 1.16, open_h * 0.72), fill("#FF6B81"))
        c.restore()
        c.drawPath(mp, line("#FF8822" if is_bh else INK, max(4, r * 0.055)))
    else:
        mp = path(("M", -mhw, my), ("Q", 0, my + curve * r * 0.22, mhw, my))
        c.drawPath(mp, line("#FF9E3D" if is_bh else INK, max(5, r * 0.068)))

    c.restore()

    # Dramatic expression extras
    if mood == "panic":
        sx, sy = r * 0.62, -r * 0.42 + (math.sin(t * 9) * r * 0.05)
        sw = path(("M", sx, sy - r * 0.14), ("Q", sx + r * 0.11, sy + r * 0.04, sx, sy + r * 0.10), ("Q", sx - r * 0.11, sy + r * 0.04, sx, sy - r * 0.14), ("Z",))
        shape(c, sw, "#7CE8FF", max(3, r * 0.035))
    elif mood == "angry":
        pulse = 1.0 + 0.14 * math.sin(t * 14)
        vx, vy, vr = r * 0.58, -r * 0.56, r * 0.11 * pulse
        for a0, a1 in ((-1.0, -0.2), (0.2, 1.0)):
            c.drawArc(skia.Rect.MakeLTRB(vx - vr, vy - vr, vx + vr, vy + vr), a0 * 90, (a1 - a0) * 90, False, line("#FF3B30", max(4, r * 0.045)))
            c.drawArc(skia.Rect.MakeLTRB(vx - vr, vy - vr, vx + vr, vy + vr), a0 * 90 + 180, (a1 - a0) * 90, False, line("#FF3B30", max(4, r * 0.045)))


def character(c, spec, t, x, y=FLOOR, scale=1.0, mood="calm", mouth=0.0, gesture="none", look=0.0, seed=0, talking=False):
    """Draw one textured Solar System character floating in space centered above y."""
    tex = spec.get("texture", "earth")
    r = float(spec.get("radius", spec["height"] * 0.46))
    bob = math.sin(t * 2.2 + seed * 1.1) * r * 0.055
    pulse = 1.0 + (mouth * 0.05 if talking else 0.0)
    shake_x = math.sin(t * 48) * 4.5 if mood == "panic" else math.sin(t * 36) * 2.5 if mood == "shout" else 0.0
    cy = y - r * 1.10 + bob

    c.save()
    c.translate(x + shake_x, cy)
    c.scale(scale * pulse, scale * pulse)

    # Outer atmospheric glow
    glow_clr = spec.get("glow", spec["color"])
    gr = r * (1.58 if tex == "sun" else 1.38)
    c.drawCircle(0, 0, gr, skia.Paint(Shader=skia.GradientShader.MakeRadial((0, 0), gr, [col(glow_clr, 0.42 if tex == "sun" else 0.28), col(glow_clr, 0.0)])))

    # Fax probe antenna + solar wings
    if tex == "probe":
        c.drawLine(0, -r, 0, -r * 1.48, line("#9FB2CE", 6))
        c.drawCircle(0, -r * 1.54, r * 0.16, fill(spec["accent"], 0.9))
        c.drawCircle(0, -r * 1.54, r * 0.16, line(INK, 4))
        for sd in (-1, 1):
            c.drawRRect(rr(sd * r * 1.05 - (r * 0.48 if sd < 0 else 0), -r * 0.26, r * 0.48, r * 0.52, 8), fill("#2B6BA8"))
            c.drawRRect(rr(sd * r * 1.05 - (r * 0.48 if sd < 0 else 0), -r * 0.26, r * 0.48, r * 0.52, 8), line(INK, 5))

    # Comet sweeping glowing ice tail behind core
    if tex == "comet":
        sw = math.sin(t * 4.5) * r * 0.08
        t1 = path(("M", r * 0.1, -r * 0.88), ("Q", r * 1.5, -r * 1.1 + sw, r * 2.7, -r * 0.55 + sw),
                  ("Q", r * 1.6, r * 0.35 + sw, r * 0.1, r * 0.88), ("Z",))
        c.drawPath(t1, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(0, 0), (r * 2.6, -r * 0.2)], [col("#7CE8FF", 0.78), col("#24A8E0", 0.0)])))
        t2 = path(("M", r * 0.2, -r * 0.42), ("Q", r * 1.2, -r * 0.5 + sw, r * 2.0, -r * 0.25 + sw),
                  ("Q", r * 1.2, r * 0.15 + sw, r * 0.2, r * 0.42), ("Z",))
        c.drawPath(t2, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(0, 0), (r * 1.9, -r * 0.1)], [col("#FFFFFF", 0.85), col("#9CF2FF", 0.0)])))

    # Back rings
    _rings(c, tex, r, front=False)

    # Animated solar corona flares
    if tex == "sun":
        _solar_corona(c, r, t, spec["color"], spec["accent"])

    # Clipped textured planet sphere (asteroid uses slightly lumpy rocky shape)
    clip = skia.Path()
    if tex == "asteroid":
        pts = [(math.cos(i * math.pi / 6) * r * (1.02 + 0.11 * math.sin(i * 2.7)), math.sin(i * math.pi / 6) * r * (0.94 + 0.09 * math.cos(i * 3.1))) for i in range(12)]
        clip.moveTo(*pts[0])
        for px, py in pts[1:]:
            clip.lineTo(px, py)
        clip.close()
    else:
        clip.addCircle(0, 0, r)
    c.save()
    c.clipPath(clip, True)
    _planet_surface(c, tex, r, spec, t)
    # Soft 3D crescent shadow on lower-right side (skip dark shadow on Sun/Black Hole)
    if tex not in ("sun", "blackhole"):
        sg = skia.GradientShader.MakeRadial((-r * 0.42, -r * 0.42), r * 1.55, [col("#FFFFFF", 0.12), col("#050414", 0.0), col("#050414", 0.54)])
        c.drawCircle(0, 0, r * 1.2, skia.Paint(AntiAlias=True, Shader=sg))
        # Subtle bright specular highlight
        c.drawOval(skia.Rect.MakeXYWH(-r * 0.64, -r * 0.68, r * 0.52, r * 0.26), fill("#FFFFFF", 0.22))
    c.restore()

    # Crisp rim outline (Hero Earth gets extra bright atmospheric rim)
    if tex == "asteroid":
        c.drawPath(clip, line(INK, max(6, r * 0.05)))
    elif tex == "blackhole":
        c.drawCircle(0, 0, r, line("#FF8C1A", max(4, r * 0.04), 0.9))
    else:
        rim_clr = "#8AF2FF" if tex == "earth" else mix(glow_clr, "#FFFFFF", 0.35)
        c.drawCircle(0, 0, r + (3 if tex == "earth" else 0), line(rim_clr, max(4, r * 0.035), 0.72 if tex == "earth" else 0.45))
        c.drawCircle(0, 0, r, line(INK, max(6, r * 0.05)))

    # Front rings
    _rings(c, tex, r, front=True)

    # Expressive animated face
    _face(c, r, spec, t, mood, mouth, look, seed)

    c.restore()


# ------------------------------------------------------------------ deep space sets
def _grad(c, top, bot, y0=-H, y1=2 * H):
    c.drawRect(skia.Rect.MakeLTRB(-W, y0, 2 * W, y1),
               skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, max(0, y0)), (0, min(H, y1))], [col(top), col(bot)])))


def _stars(c, n=260, seed=7):
    r = random.Random(seed)
    for _ in range(n):
        x = r.uniform(-240, W + 240)
        y = r.uniform(-160, H + 160)
        sz = r.uniform(1.0, 3.8)
        tint = r.choice(("#FFFFFF", "#DCEBFF", "#FFF4D6", "#F2DCFF"))
        c.drawCircle(x, y, sz, fill(tint, r.uniform(0.35, 0.95)))


def _nebula(c, blobs):
    for x, y, rad, clr, a in blobs:
        c.drawCircle(x, y, rad, skia.Paint(Shader=skia.GradientShader.MakeRadial((x, y), rad, [col(clr, a), col(clr, 0.0)])))


def set_space(c):
    _grad(c, "#06071B", "#14103B", 0, H)
    _nebula(c, [(260, 260, 560, "#4E2B9E", 0.36), (1680, 740, 620, "#195AA8", 0.34), (980, 480, 480, "#2F1968", 0.25)])
    _stars(c, 340, 9)


def set_orbit_space(c):
    _grad(c, "#040514", "#10163E", 0, H)
    _nebula(c, [(160, 820, 580, "#1E4B9E", 0.32), (1740, 240, 520, "#7533A8", 0.28)])
    for rad in (520, 820, 1140, 1460):
        c.drawCircle(-220, H * 0.52, rad, line("#6E8CFF", 3, 0.14))
    _stars(c, 360, 21)


def set_sun_core(c):
    _grad(c, "#240806", "#5E180A", 0, H)
    _nebula(c, [(960, 540, 880, "#FF7A18", 0.36), (340, 260, 480, "#FFC233", 0.22), (1620, 820, 500, "#E03A12", 0.26)])
    _stars(c, 160, 33)


def set_asteroid_belt(c):
    _grad(c, "#09081E", "#21163A", 0, H)
    _nebula(c, [(980, 520, 680, "#63408C", 0.28), (320, 720, 420, "#2E4078", 0.24)])
    _stars(c, 280, 45)
    rng = random.Random(55)
    for _ in range(28):
        ax = rng.uniform(-120, W + 120)
        ay = rng.uniform(80, H - 80)
        ar = rng.uniform(12, 38)
        c.drawOval(skia.Rect.MakeXYWH(ax - ar, ay - ar * 0.72, ar * 2, ar * 1.44), fill("#4A445E", 0.65))
        c.drawOval(skia.Rect.MakeXYWH(ax - ar, ay - ar * 0.72, ar * 2, ar * 1.44), line(INK, 3, 0.55))


def set_ice_edge(c):
    _grad(c, "#030B1D", "#0E2D4D", 0, H)
    _nebula(c, [(320, 240, 600, "#1FB6CC", 0.26), (1640, 760, 560, "#2447B8", 0.30)])
    _stars(c, 360, 77)


def set_eclipse(c):
    _grad(c, "#02020A", "#0C0924", 0, H)
    _nebula(c, [(960, 540, 640, "#FF9A2E", 0.24), (960, 540, 920, "#50288C", 0.20)])
    _stars(c, 380, 91)


SETS = {
    "space": set_space,
    "orbit_space": set_orbit_space,
    "sun_core": set_sun_core,
    "asteroid_belt": set_asteroid_belt,
    "ice_edge": set_ice_edge,
    "eclipse": set_eclipse,
    # legacy aliases so E000-demo continues to render cleanly
    "rooftop": set_orbit_space,
    "apartment": set_space,
    "lab": set_ice_edge,
}


# ------------------------------------------------------------------ diagrams (screen space)
def _globe(c, x, y, r, tilt=0, lit=None):
    c.save()
    c.translate(x, y)
    c.rotate(tilt)
    c.drawCircle(0, 0, r, fill("#2B88C9"))
    c.save()
    p = skia.Path()
    p.addCircle(0, 0, r)
    c.clipPath(p, True)
    for a, b, w, h in ((-.7, -.65, .8, .6), (-.1, -.1, .5, .8), (.25, -.75, .7, .5), (-.75, .3, .45, .5), (.4, .25, .4, .35)):
        c.drawOval(skia.Rect.MakeXYWH(a * r, b * r, w * r, h * r), fill("#4EB857"))
    c.drawOval(skia.Rect.MakeXYWH(-.5 * r, -1.12 * r, r, .32 * r), fill("#FFFFFF"))
    c.drawOval(skia.Rect.MakeXYWH(-.5 * r, .8 * r, r, .32 * r), fill("#FFFFFF"))
    c.restore()
    c.drawCircle(0, 0, r, line(w=7))
    c.drawLine(0, -r - 34, 0, -r, line(w=8))
    c.drawLine(0, r, 0, r + 34, line(w=8))
    c.restore()
    if lit is not None:
        c.save()
        p = skia.Path()
        p.addCircle(x, y, r + 3)
        c.clipPath(p, True)
        c.drawRect(skia.Rect.MakeLTRB(x, y - r - 5, x + r + 5, y + r + 5) if lit < 0 else skia.Rect.MakeLTRB(x - r - 5, y - r - 5, x, y + r + 5), fill("#0B0A2A", .5))
        c.restore()


def _sun(c, x, y, r, t):
    for k in range(12):
        a = k * math.pi / 6 + t * .25
        c.drawLine(x + math.cos(a) * r * 1.18, y + math.sin(a) * r * 1.18, x + math.cos(a) * r * 1.42, y + math.sin(a) * r * 1.42, line("#FFD36B", 13))
    c.drawCircle(x, y, r, fill("#F99B1D"))
    c.drawCircle(x, y, r, line(w=7))


def diagram(c, d, t, w, h):
    """Animated card. t = seconds since it appeared; w, h = output size."""
    k = 1 - (1 - min(1, t / .28)) ** 3
    vert = h > w
    cw, ch = (w * .92, w * .74) if vert else (w * .60, h * .60)
    cy = h * (.27 if vert else .40)
    c.save()
    c.translate(w / 2, cy + (1 - k) * 60)
    c.scale(.8 + .2 * k, .8 + .2 * k)
    s = cw / 1150
    c.drawRRect(rr(-cw / 2 + 10, -ch / 2 + 14, cw, ch, 40 * s), fill("#000000", .35 * k))
    c.drawRRect(rr(-cw / 2, -ch / 2, cw, ch, 40 * s), fill("#FFF8EC", k))
    c.drawRRect(rr(-cw / 2, -ch / 2, cw, ch, 40 * s), line(w=9 * s, a=k))
    c.scale(s, s)
    hh = ch / s
    ty, dt = -hh / 2 + 92, max(0, t - .25)
    if d.get("title"):
        text(c, d["title"], 0, ty, 64, "#E4572E")
    kind = d["type"]
    if kind == "orbit":
        near, far = d["near"], d["far"]
        mid = 40
        for (v, lab, sd) in ((near, d.get("near_label", ""), -1), (far, d.get("far_label", ""), 1)):
            L = 255 if sd < 0 else 345
            q = min(1, dt * 1.6)
            ex = sd * (100 + L * q)
            c.drawLine(sd * 100, mid, ex - sd * 62, mid, line("#8D86B8", 7))
            _globe(c, ex, mid, 54, -23.4)
            text(c, lab, sd * 300, mid + 135, 50, INK)
            text(c, v, sd * 300, mid + 192, 52, "#1F7FB0")
        _sun(c, 0, mid, 78, t)
        text(c, "not to scale", 0, mid + 192, 32, "#8D86B8")
    elif kind == "tilt":
        mid = 45
        q = min(1, dt * 1.3)
        for i in range(5):
            c.drawLine(-510 + (dt * 90) % 40, mid - 124 + i * 62, -510 + 340 * q, mid - 124 + i * 62, line("#F6A821", 10))
        _globe(c, 20, mid, 158, 23.4 * q if d.get("north", "away") == "away" else -23.4 * q, lit=-1)
        text(c, d.get("top", ""), 540, mid - 118, 46, "#1F7FB0", "r")
        text(c, d.get("bottom", ""), 540, mid + 158, 46, "#E4572E", "r")
        text(c, d.get("angle", "23.4°"), 118, mid - 172, 54, INK, "l")
        text(c, d.get("light", "Sunlight"), -340, mid + 188, 42, "#C97F0A")
    elif kind == "compare":
        it = d["items"]
        mx = max(float(i["value"]) for i in it)
        rh = min(150, (hh - 170) / len(it))
        for n, i in enumerate(it):
            y = ty + 60 + n * rh
            q = 1 - (1 - min(1, max(0, dt - n * .15) * 1.5)) ** 3
            text(c, i["label"], -520, y + 38, 46, INK, "l")
            bw = 1040 * float(i["value"]) / mx * q
            c.drawRRect(rr(-520, y + 52, max(20, bw), 44, 18), fill(i.get("color", "#3FA7D6")))
            c.drawRRect(rr(-520, y + 52, max(20, bw), 44, 18), line(w=5))
            text(c, i.get("text", str(i["value"])), 520, y + 38, 46, "#1F7FB0", "r")
    elif kind == "steps":
        it = d["items"]
        rh = min(130, (hh - 170) / len(it))
        for n, i in enumerate(it):
            q = min(1, max(0, dt - n * .5) * 4)
            y = ty + 95 + n * rh
            c.drawCircle(-480, y - 16, 36, fill("#19C39C", q))
            if q > .5:
                text(c, str(n + 1), -480, y, 46, "#FFFFFF")
            for j, l in enumerate(wrap(i, 48, 900)[:2]):
                if q > .3:
                    text(c, l, -420, y + j * 50, 48, INK, "l")
    elif kind == "fact":
        c.save()
        c.translate(0, -hh / 2 + 20)
        c.rotate(-3)
        c.drawRRect(rr(-210, -56, 420, 92, 20), fill("#19C39C"))
        c.drawRRect(rr(-210, -56, 420, 92, 20), line(w=8))
        text(c, "FACT CHECK", 0, 14, 62)
        c.restore()
        big = d.get("big")
        if big:
            text(c, big, 0, 40, 150 if len(big) < 12 else 104, "#1F7FB0", stroke=0)
        ls = wrap(d.get("text", ""), 56, 1000)[:3]
        for j, l in enumerate(ls):
            text(c, l, 0, (130 if big else -20) + j * 66, 56, INK)
    c.restore()


DIAGRAMS = {"orbit": ("near", "far"), "tilt": (), "compare": ("items",), "steps": ("items",), "fact": ("text",)}
