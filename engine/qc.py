"""Gates. A script must pass `check`; a video must pass `qc`. The publisher refuses anything else."""
import difflib, re, shutil, sys
from .common import DATA, EPISODES, MODELS, ROOT, SECRETS, cast, channel, die, ffmpeg, load_ep, load_yaml, read_json, sha, write_json

REVIEW = ("hook", "clarity", "humour", "character_voice", "visuals", "facts_verified", "original")
TEMPLATE = '''id: {id}
title: ""                         # chosen BEFORE the script
description: |

tags: []
viewer_question: ""               # the one question this video answers
answer_in_one_line: ""
hook_type: ""                     # contradiction | danger | mystery | impossible_choice | wrong_belief
why_this_topic: ""                # the number from data/ that supports it
sources: []                       # - {{claim: "", url: ""}}
thumbnail: {{bg: space, text: ["", ""], cast: [{{who: blu, x: 0.6, y: 1.2, scale: 1.25, mood: panic, do: hands_up}}]}}
shorts: []                        # - {{name: a, scenes: [hook], title: ""}}
scenes: []
'''


def words(ep): return " ".join(b.get("say", "") for s in ep.get("scenes") or [] for b in s.get("beats") or [])
def norm(s): return re.sub(r"[^\w ]+", " ", str(s).lower()).strip()
def alike(a, b): return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def new(slug):
    n = max([int(m.group(1)) for d in EPISODES.iterdir() if (m := re.match(r"E(\d+)", d.name))] or [0]) + 1
    d = EPISODES / f"E{n:03}-{re.sub(r'[^a-z0-9]+', '-', slug.lower()).strip('-')[:40]}"; d.mkdir()
    (d / "episode.yaml").write_text(TEMPLATE.format(id=f"E{n:03}"), encoding="utf-8"); print("created", d / "episode.yaml")


def check(ep_id, quiet=False):
    from . import draw as D
    from .voice import SFX
    d, ep = load_ep(ep_id); q, ca, bad, warn = channel()["quality"], cast(), [], []
    for k in ("id", "title", "description", "viewer_question", "answer_in_one_line", "scenes", "thumbnail"):
        if not ep.get(k): bad.append(f"'{k}' is empty")
    if len(ep.get("title") or "") > q["max_title_chars"]: bad.append(f"title is over {q['max_title_chars']} characters")
    if len(ep.get("sources") or []) < q["min_sources"]: bad.append(f"needs at least {q['min_sources']} sources")
    for s in ep.get("sources") or []:
        if not s.get("claim") or not str(s.get("url", "")).startswith("https://"): bad.append(f"source needs a claim and an https url: {s}")
    ids, run_who, runlen, since = [], None, 0, 0
    for sc in ep.get("scenes") or []:
        w = f"scene {sc.get('id')}"; ids.append(sc.get("id"))
        if sc.get("bg") not in D.SETS: bad.append(f"{w}: bg must be one of {list(D.SETS)}")
        if not sc.get("beats"): bad.append(f"{w}: no beats"); continue
        for who in sc.get("cast") or {}:
            if who not in ca: bad.append(f"{w}: '{who}' is not in brand/cast.yaml")
        xs = sorted(((v or {}).get("x"), k) for k, v in (sc.get("cast") or {}).items() if (v or {}).get("x") is not None)
        for (a, p), (b2, r) in zip(xs, xs[1:]):
            if p in ca and r in ca and b2 - a < (ca[p]["width"] + ca[r]["width"]) * .5: bad.append(f"{w}: {p} and {r} overlap, move them apart")
        for n, b in enumerate(sc["beats"], 1):
            at = f"{w} beat {n}"
            if b.get("say") and b.get("who") not in (sc.get("cast") or {}): bad.append(f"{at}: speaker '{b.get('who')}' is not in this scene's cast")
            if b.get("mood", "calm") not in D.MOODS: bad.append(f"{at}: mood must be one of {list(D.MOODS)}")
            if b.get("do", "none") not in D.GESTURES: bad.append(f"{at}: do must be one of {list(D.GESTURES)}")
            if b.get("cam", "medium") not in ("wide", "medium", "close"): bad.append(f"{at}: cam must be wide, medium or close")
            for x in [b["sfx"]] if isinstance(b.get("sfx"), str) else b.get("sfx", []):
                if x not in SFX: bad.append(f"{at}: sfx must be one of {list(SFX)}")
            for m in (b.get("react") or {}).values():
                if m not in D.MOODS: bad.append(f"{at}: react mood '{m}' does not exist")
            if b.get("show"):
                since = 0; t = b["show"].get("type")
                if t not in D.DIAGRAMS: bad.append(f"{at}: show.type must be one of {list(D.DIAGRAMS)}")
                else: bad += [f"{at}: {t} needs '{k}'" for k in D.DIAGRAMS[t] if not b["show"].get(k)]
            else: since += 1
            if since == 14: warn.append(f"{at}: 14 beats without a diagram")
            if len((b.get("say") or "").split()) > q["max_words_per_line"]: bad.append(f"{at}: line is over {q['max_words_per_line']} words")
            if re.search(r"\d", b.get("say", "")): warn.append(f"{at}: write numbers as words in 'say' so the voice reads them well")
            runlen = runlen + 1 if b.get("who") == run_who else 1; run_who = b.get("who")
            if runlen == 4: warn.append(f"{at}: {run_who} speaks 4 times in a row")
    if len(ids) != len(set(ids)): bad.append("two scenes share the same id")
    for s in ep.get("shorts") or []:
        if set(s.get("scenes", [])) - set(ids): bad.append(f"short {s.get('name')}: unknown scene")
    first = ((ep.get("scenes") or [{}])[0].get("beats") or [{}])[0].get("say", "")
    if len(first.split()) > 18: bad.append("opening line is over 18 words")
    text = words(ep); secs = len(text.split()) / 2.5; lo, hi = q["long_seconds"]
    if not ep.get("demo") and not lo * .85 <= secs <= hi * 1.15: bad.append(f"script is about {secs:.0f}s, needs {lo}-{hi}s")
    everything = norm(" ".join([ep.get("title") or "", ep.get("description") or "", " ".join(ep.get("tags") or []), text]))
    for t in load_yaml(ROOT / "brand/banned.yaml")["terms"]:
        if f" {norm(t)} " in f" {everything} ": bad.append(f"banned term: {t}")
    lim = q["title_similarity_limit"]
    for r in (read_json(DATA / "competitors.json", {}) or {}).get("videos", []):
        if alike(ep.get("title"), r["title"]) > lim: bad.append(f"title too close to competitor: \"{r['title']}\"")
    for o in EPISODES.iterdir():
        if o.is_dir() and o != d and (o / "episode.yaml").exists():
            e2 = load_yaml(o / "episode.yaml")
            if e2.get("demo"): continue
            if e2.get("title") and alike(e2["title"], ep.get("title")) > .75: bad.append(f"title repeats {o.name}")
            t2 = words(e2)
            if t2 and text:
                a = [tuple(norm(text).split()[i:i + 5]) for i in range(len(norm(text).split()) - 4)]; b = {tuple(norm(t2).split()[i:i + 5]) for i in range(len(norm(t2).split()) - 4)}
                if a and sum(x in b for x in a) / len(a) > .12: bad.append(f"script reuses too much of {o.name}")
    if not quiet:
        for x in warn: print("warning:", x)
        for x in bad: print("FIX:", x)
        print(f"script: {len(text.split())} words, about {secs:.0f}s")
    if bad: sys.exit(1) if not quiet else None
    if not quiet: print("CHECK PASSED")
    return not bad


def probe(f):
    import subprocess
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(f), "-vf", "blackdetect=d=0.6,freezedetect=n=0.0005:d=4", "-af", "silencedetect=n=-45dB:d=2.5,ebur128", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r); wh = re.search(r"Video:.*? (\d{3,4})x(\d{3,4})", r); l = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    return dict(seconds=round(int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]), 1), size=[int(wh[1]), int(wh[2])], lufs=float(l[-1]), black=len(re.findall("black_start", r)), frozen=len(re.findall("freeze_start", r)), silent=len(re.findall("silence_start", r)))


def qc(ep_id):
    d, ep = load_ep(ep_id); q = channel()["quality"]; bad, files = [], {}
    if not check(ep_id, quiet=True): bad.append("script check fails: run  studio.py check")
    want = [("long", q["long_seconds"], (1920, 1080))] + [(f"short_{s['name']}", q["short_seconds"], (1080, 1920)) for s in ep.get("shorts") or []]
    for name, (lo, hi), size in want:
        f = d / f"{name}.mp4"
        if not f.exists(): bad.append(f"{name}.mp4 is missing"); continue
        if f.stat().st_mtime < (d / "episode.yaml").stat().st_mtime: bad.append(f"{name}.mp4 is older than episode.yaml: render again")
        p = probe(f); p["sha"] = sha(f); files[name] = p
        if not (ep.get("demo") and name == "long") and not lo <= p["seconds"] <= hi: bad.append(f"{name}: {p['seconds']}s, needs {lo}-{hi}s")
        if tuple(p["size"]) != size: bad.append(f"{name}: size {p['size']}")
        if not -16.5 <= p["lufs"] <= -12.5: bad.append(f"{name}: loudness {p['lufs']} LUFS")
        for k in ("black", "frozen", "silent"):
            if p[k]: bad.append(f"{name}: {p[k]} {k} section(s)")
        n = 16; step = max(.5, p["seconds"] / n)
        from .common import run
        run([ffmpeg(), "-y", "-loglevel", "error", "-i", f, "-vf", f"fps=1/{step:.3f},scale={'480:-1' if name == 'long' else '270:-1'},tile={'4x4' if name == 'long' else '8x2'}", "-frames:v", "1", d / "build" / f"{name}_sheet.png"])
    if not (d / "thumbnail.png").exists(): bad.append("thumbnail.png is missing")
    rv, vs = load_yaml(d / "review.yaml") if (d / "review.yaml").exists() else {}, files.get("long", {}).get("sha")
    if rv.get("video") != (vs or "")[:12]: bad.append(f"review missing or old: look at build/*_sheet.png and thumbnail.png, then write review.yaml with  video: {(vs or '')[:12]}  and scores for {', '.join(REVIEW)}")
    else: bad += [f"review: {k} is {rv.get(k, 'missing')}, needs 8+" for k in REVIEW if not isinstance(rv.get(k), int) or rv[k] < 8]
    write_json(d / "build" / "qc.json", dict(passed=not bad, problems=bad, files=files))
    for b in bad: print("FIX:", b)
    print("QC PASSED" if not bad else "QC NOT PASSED"); return not bad


def doctor():
    ok = lambda n, v, h="": print(f"[{'ok' if v else '--'}] {n}" + ("" if v else f"   -> {h}"))
    ok(f"Python {sys.version_info.major}.{sys.version_info.minor}", (3, 10) <= sys.version_info[:2] <= (3, 13), "use Python 3.10 to 3.13")
    for m in ("skia", "kokoro_onnx", "imageio_ffmpeg", "yaml", "soundfile", "googleapiclient", "google_auth_oauthlib", "dotenv", "requests"):
        try: __import__(m); ok(m, True)
        except Exception: ok(m, False, "pip install -r requirements.txt")
    ok("voice files", all((MODELS / f).exists() for f in ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin")), "python studio.py setup")
    ok("free disk 5 GB+", shutil.disk_usage(ROOT).free > 5e9, "free some space")
    import os
    from dotenv import load_dotenv; load_dotenv(ROOT / ".env"); c = channel()["publishing"]
    ok("research key", os.environ.get("YOUTUBE_API_KEY"), "YOUTUBE_API_KEY in .env")
    ok("YouTube app file", (SECRETS / "client_secret.json").exists(), "secrets/client_secret.json")
    ok("YouTube login", (SECRETS / "youtube_token.json").exists(), "python studio.py login-youtube")
    if c["instagram"] or c["facebook"]: ok("Meta keys", os.environ.get("META_PAGE_TOKEN"), "META_* in .env")
    print(f"publishing mode: {c['mode']}")
