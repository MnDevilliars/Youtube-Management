"""The only door to the internet. Limits are enforced here, in code, not in a prompt."""
import datetime as dt, os, sys, time
from .common import DATA, channel, die, env, load_ep, read_json, sha, write_json

LEDGER = DATA / "published.json"
now = lambda: dt.datetime.now(dt.timezone.utc)


def gate(d, ep, name, cf):
    if ep.get("demo"): die("the demo episode is never published")
    qc = read_json(d / "build" / "qc.json") or die("run  studio.py qc  first")
    if not qc["passed"]: die("QC has not passed")
    f = d / f"{name}.mp4"
    if name not in qc["files"] or not f.exists(): die(f"{name} was not checked by QC")
    if sha(f) != qc["files"][name]["sha"]: die("the video changed after QC: run qc again")
    led = read_json(LEDGER, [])
    if any(r["episode"] == ep["id"] and r["file"] == name for r in led): die(f"{ep['id']} {name} is already uploaded")
    p = cf["publishing"]; kind = "long" if name == "long" else "short"; t = lambda r: dt.datetime.fromisoformat(r["at"])
    if sum(r["kind"] == kind and now() - t(r) < dt.timedelta(days=7) for r in led) >= p[f"max_{kind}{'s' if kind == 'short' else ''}_per_week"]: die(f"weekly limit for {kind} videos reached")
    if led and now() - max(map(t, led)) < dt.timedelta(hours=p["min_hours_between_uploads"]): die(f"wait {p['min_hours_between_uploads']} hours between uploads")
    return led, kind


def title_of(ep, name): return ep["title"] if name == "long" else next(s["title"] for s in ep["shorts"] if f"short_{s['name']}" == name)


def publish(ep_id, name="long", dry=False):
    d, ep = load_ep(ep_id); cf = channel(); led, kind = gate(d, ep, name, cf); p = cf["publishing"]; auto = p["mode"] == "auto"
    print(f"{ep['id']} {name}: \"{title_of(ep, name)}\" -> YouTube as {'PUBLIC' if auto else 'PRIVATE, waiting for owner approval'}")
    if dry: return print("dry run: nothing was uploaded")
    from . import youtube
    rec = dict(episode=ep["id"], file=name, kind=kind, at=now().isoformat(), public=auto)
    if p["youtube"]: rec["youtube"] = youtube.upload(ep, d, name, title_of(ep, name), cf, auto)
    led.append(rec); write_json(LEDGER, led)
    if auto and kind == "short": meta(ep, d, name, cf, rec); write_json(LEDGER, led)
    print("done:", "https://youtu.be/" + rec["youtube"] if rec.get("youtube") else rec)


def approve(ep_id):
    if not sys.stdin.isatty(): die("approve is for the owner, typed by hand in a terminal")
    from . import youtube
    d, ep = load_ep(ep_id); cf = channel(); led = read_json(LEDGER, []); todo = [r for r in led if r["episode"] == ep["id"] and not r["public"]]
    if not todo: die("nothing is waiting for approval")
    for r in todo:
        print(f"\n{r['file']}: {title_of(ep, r['file'])}\nhttps://studio.youtube.com/video/{r.get('youtube')}/edit")
        if input("Type YES to make it public: ").strip() != "YES": print("skipped"); continue
        youtube.make_public(r["youtube"], cf); r["public"] = True; write_json(LEDGER, led)
        if r["kind"] == "short": meta(ep, d, r["file"], cf, r); write_json(LEDGER, led)
        print("public")


def meta(ep, d, name, cf, rec):
    """Shorts also go to Instagram Reels and the Facebook Page, if switched on."""
    import requests
    p = cf["publishing"]
    if not (p["instagram"] or p["facebook"]): return
    tok, v = env("META_PAGE_TOKEN"), os.environ.get("META_API_VERSION", "").strip() or die("META_API_VERSION is empty in .env"); g = f"https://graph.facebook.com/{v}"; f = d / f"{name}.mp4"
    cap = title_of(ep, name) + "\n\n" + " ".join("#" + t.replace(" ", "") for t in ep.get("tags", [])[:5])

    def ok(r, what):
        if not r.ok: raise RuntimeError(f"{what}: {r.status_code} {r.text[:200].replace(tok, '***')}")
        return r.json()
    if p["instagram"]:
        try:
            ig = env("META_IG_USER_ID"); c = ok(requests.post(f"{g}/{ig}/media", data=dict(media_type="REELS", upload_type="resumable", caption=cap, access_token=tok), timeout=60), "container")
            with open(f, "rb") as fh: ok(requests.post(c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{v}/{c['id']}", headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(f.stat().st_size)}, data=fh, timeout=600), "upload")
            for _ in range(40):
                s = ok(requests.get(f"{g}/{c['id']}", params=dict(fields="status_code", access_token=tok), timeout=60), "status")["status_code"]
                if s == "FINISHED": break
                if s in ("ERROR", "EXPIRED"): raise RuntimeError(f"processing {s}")
                time.sleep(10)
            else: raise RuntimeError("processing took too long")
            rec["instagram"] = ok(requests.post(f"{g}/{ig}/media_publish", data=dict(creation_id=c["id"], access_token=tok), timeout=60), "publish")["id"]; print("Instagram done")
        except Exception as e: print("Instagram failed:", e)
    if p["facebook"]:
        try:
            with open(f, "rb") as fh: rec["facebook"] = ok(requests.post(f"{g}/{env('META_PAGE_ID')}/videos", data=dict(description=cap, access_token=tok), files=dict(source=fh), timeout=900), "video")["id"]; print("Facebook done")
        except Exception as e: print("Facebook failed:", e)
