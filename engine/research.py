"""Public numbers through the official YouTube Data API. No scraping, no downloads, no transcripts."""
import datetime as dt, re, statistics as st
from .common import DATA, ROOT, env, load_yaml, write_json


def secs(s):
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or ""); d, h, mi, x = (int(v or 0) for v in m.groups()); return d * 86400 + h * 3600 + mi * 60 + x


def videos(yt, ids):
    out, now = [], dt.datetime.now(dt.timezone.utc)
    for i in range(0, len(ids), 50):
        for v in yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50])).execute()["items"]:
            age = max(1, (now - dt.datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))).days); n = int(v["statistics"].get("viewCount", 0))
            out.append(dict(id=v["id"], title=v["snippet"]["title"], channel=v["snippet"]["channelTitle"], days=age, views=n, per_day=round(n / age), seconds=secs(v["contentDetails"].get("duration")), comments=int(v["statistics"].get("commentCount", 0))))
    return out


def outliers(vs):
    """views compared with the same channel's median, Shorts and long videos kept apart."""
    g = {}
    for v in vs: g.setdefault((v["channel"], v["seconds"] <= 180), []).append(v)
    for grp in g.values():
        m = st.median(v["views"] for v in grp) or 1
        for v in grp: v["times_median"] = round(v["views"] / m, 1) if len(grp) >= 5 else None
    return vs


def run():
    from googleapiclient.discovery import build
    yt = build("youtube", "v3", developerKey=env("YOUTUBE_API_KEY"), cache_discovery=False); c = load_yaml(ROOT / "config/competitors.yaml"); allv = []
    for h in c["channels"]:
        it = yt.channels().list(part="contentDetails", forHandle=h).execute().get("items")
        if not it: print("channel not found:", h); continue
        ids = [x["contentDetails"]["videoId"] for x in yt.playlistItems().list(part="contentDetails", playlistId=it[0]["contentDetails"]["relatedPlaylists"]["uploads"], maxResults=50).execute()["items"]]
        allv += videos(yt, ids)
    outliers(allv); trend = []; since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=45)).strftime("%Y-%m-%dT%H:%M:%SZ")
    for s in c["searches"]:
        ids = [x["id"]["videoId"] for x in yt.search().list(part="id", q=s, type="video", order="viewCount", publishedAfter=since, regionCode=c.get("region", "US"), maxResults=25).execute()["items"]]
        trend += [dict(v, search=s) for v in videos(yt, ids)]
    today = dt.date.today().isoformat()
    write_json(DATA / "competitors.json", dict(date=today, videos=allv)); write_json(DATA / "trends.json", dict(date=today, videos=trend))
    top = sorted((v for v in allv if v["times_median"]), key=lambda v: -v["times_median"])[:20]; tr = sorted(trend, key=lambda v: -v["per_day"])[:20]
    L = [f"# Research {today}", "", "Use topics and packaging patterns only. Never copy titles, characters, scripts or art.", "", "## Videos far above their own channel's normal", "", "| x normal | views | length | title | channel |", "|---|---|---|---|---|"]
    L += [f"| {v['times_median']} | {v['views']:,} | {v['seconds']//60}:{v['seconds']%60:02} | {v['title'].replace('|', '/')} | {v['channel']} |" for v in top] + ["", "## Rising in the last 45 days", "", "| views a day | views | title | channel |", "|---|---|---|---|"]
    L += [f"| {v['per_day']:,} | {v['views']:,} | {v['title'].replace('|', '/')} | {v['channel']} |" for v in tr]
    (DATA / "research.md").write_text("\n".join(L), encoding="utf-8"); print(f"{len(allv)} competitor videos, {len(trend)} trending. Read data/research.md")
