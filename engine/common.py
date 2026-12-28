"""Shared helpers: paths, config, episode loading, ffmpeg."""
import hashlib, json, os, subprocess, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
EPISODES, DATA, SECRETS, MODELS = ROOT / "episodes", ROOT / "data", ROOT / "secrets", ROOT / "models"
for _p in (EPISODES, DATA, SECRETS, MODELS):
    _p.mkdir(exist_ok=True)


def die(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def load_yaml(p):
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def channel():
    return load_yaml(ROOT / "config" / "channel.yaml")


def cast():
    return load_yaml(ROOT / "brand" / "cast.yaml")["characters"]


def env(name, required=True):
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    v = os.environ.get(name, "").strip()
    if required and not v:
        die(f"{name} is empty in .env (see START-HERE.md)")
    return v


def ep_dir(ep_id):
    hits = [d for d in EPISODES.iterdir() if d.is_dir() and (d.name == ep_id or d.name.startswith(ep_id + "-"))]
    if len(hits) != 1:
        die(f"episode '{ep_id}' matched {len(hits)} folders in episodes/")
    return hits[0]


def load_ep(ep_id):
    d = ep_dir(ep_id)
    ep = load_yaml(d / "episode.yaml")
    (d / "build").mkdir(exist_ok=True)
    return d, ep


def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def run(cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode:
        die(f"{Path(str(cmd[0])).name} failed:\n{r.stderr[-1500:]}")
    return r


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def read_json(p, default=None):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def write_json(p, obj):
    Path(p).write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
