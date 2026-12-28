"""Our own channel: login, upload, numbers."""
import datetime as dt, statistics as st
from .common import DATA, SECRETS, die, read_json, write_json

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl", "https://www.googleapis.com/auth/yt-analytics.readonly"]
TOKEN = SECRETS / "youtube_token.json"


def login():
    from google_auth_oauthlib.flow import InstalledAppFlow
    f = SECRETS / "client_secret.json"
    if not f.exists(): die("put the OAuth desktop file at secrets/client_secret.json first")
    TOKEN.write_text(InstalledAppFlow.from_client_secrets_file(str(f), SCOPES).run_local_server(port=0, prompt="consent").to_json(), encoding="utf-8")
    me = api().channels().list(part="snippet", mine=True).execute().get("items") or die("this Google account has no YouTube channel")
    print("connected channel:", me[0]["snippet"]["title"], "- if this is the wrong channel, delete secrets/youtube_token.json and log in again")


def api(name="youtube", ver="v3"):
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    if not TOKEN.exists(): die("not logged in: the owner runs  python studio.py login-youtube")
    c = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if not c.valid:
        try: c.refresh(Request())
        except RefreshError: die("YouTube login expired. Set the Google app to 'In production', then  python studio.py login-youtube")
        TOKEN.write_text(c.to_json(), encoding="utf-8")
    return build(name, ver, credentials=c, cache_discovery=False)


def body(ep, title, cf, public, short):
    desc = ep["description"].strip() + "\n\nSources:\n" + "\n".join(f"- {s['claim']}: {s['url']}" for s in ep["sources"]) + "\n\nOriginal characters and animation. Voices are AI-generated."
    lang = ep.get("language") or cf.get("language", "en"); p = cf["publishing"]
    return dict(snippet=dict(title=title[:100], description=desc[:4900], tags=ep.get("tags", [])[:15], categoryId=str(p["category_id"]), defaultLanguage=lang, defaultAudioLanguage=lang),
                status=dict(privacyStatus="public" if public else "private", selfDeclaredMadeForKids=bool(p["made_for_kids"]), containsSyntheticMedia=bool(p["altered_or_synthetic"])))


def upload(ep, d, name, title, cf, public):
    from googleapiclient.http import MediaFileUpload
    yt = api(); rq = yt.videos().insert(part="snippet,status", body=body(ep, title, cf, public, name != "long"), media_body=MediaFileUpload(str(d / f"{name}.mp4"), mimetype="video/mp4", chunksize=8 << 20, resumable=True)); r = None
    while r is None: s, r = rq.next_chunk(num_retries=5); print(f"  {int(s.progress() * 100)}%") if s else None
    vid = r["id"]
    for what, call in (("thumbnail", lambda: yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(d / "thumbnail.png"))).execute() if name == "long" else None),
                       ("captions", lambda: yt.captions().insert(part="snippet", body=dict(snippet=dict(videoId=vid, language=ep.get("language") or cf.get("language", "en"), name="")), media_body=MediaFileUpload(str(d / f"{name}.srt"), mimetype="application/octet-stream")).execute())):
        try: call()
        except Exception as e: print(f"  {what} not added ({str(e)[:140]}). Add it in YouTube Studio.")
    return vid


def make_public(vid, cf):
    p = cf["publishing"]
    api().videos().update(part="status", body=dict(id=vid, status=dict(privacyStatus="public", selfDeclaredMadeForKids=bool(p["made_for_kids"]), containsSyntheticMedia=bool(p["altered_or_synthetic"])))).execute()


def stats():
    from .research import secs
    yt = api(); ch = yt.channels().list(part="statistics,contentDetails", mine=True).execute()["items"][0]; up = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    end = dt.date.today(); rep = api("youtubeAnalytics", "v2").reports().query(ids="channel==MINE", startDate=str(end - dt.timedelta(days=28)), endDate=str(end), dimensions="video", metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained", sort="-views", maxResults=200).execute().get("rows", [])
    ids = [x["contentDetails"]["videoId"] for x in yt.playlistItems().list(part="contentDetails", playlistId=up, maxResults=50).execute().get("items", [])]; meta = {}
    if ids: meta = {v["id"]: v for v in yt.videos().list(part="snippet,contentDetails,status", id=",".join(ids)).execute()["items"]}
    rows = [dict(id=i, title=meta[i]["snippet"]["title"] if i in meta else i, short=secs(meta[i]["contentDetails"]["duration"]) <= 180 if i in meta else None, views=v, watch_hours=round(m / 60, 1), avg_seconds=a, avg_percent=round(p, 1), subs=s) for i, v, m, a, p, s in rep]
    for kind in (True, False):
        g = [r for r in rows if r["short"] is kind]; med = st.median([r["views"] for r in g]) if g else 0
        for r in g: r["times_median"] = round(r["views"] / med, 1) if med else None
    snap = dict(date=str(end), subscribers=int(ch["statistics"].get("subscriberCount", 0)), long_watch_hours_28d=round(sum(r["watch_hours"] for r in rows if r["short"] is False), 1), videos=rows)
    write_json(DATA / "stats.json", snap); h = read_json(DATA / "history.json", []); h = [x for x in h if x["date"] != snap["date"]] + [{k: snap[k] for k in ("date", "subscribers", "long_watch_hours_28d")}]; write_json(DATA / "history.json", h)
    print(f"{snap['subscribers']} subscribers, {snap['long_watch_hours_28d']} long-video watch hours in 28 days. Read data/stats.json")
