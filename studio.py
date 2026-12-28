#!/usr/bin/env python3
"""One command for everything:  python studio.py <command>   (python studio.py help)"""
import argparse, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main():
    p = argparse.ArgumentParser(prog="studio.py"); s = p.add_subparsers(dest="cmd", required=True)
    for n, h in (("setup", "download voices and check the machine"), ("doctor", "check what is installed and connected"), ("research", "competitor and trend numbers"), ("stats", "our own channel numbers"), ("login-youtube", "connect the channel (owner does this once)"), ("castsheet", "picture of the whole cast"), ("help", "this list")):
        s.add_parser(n, help=h)
    x = s.add_parser("new", help="new empty episode"); x.add_argument("slug")
    for n, h in (("check", "check the script before rendering"), ("render", "make the long video"), ("shorts", "make every Short"), ("thumb", "make the thumbnail"), ("qc", "final quality gate"), ("make", "check + render + shorts + thumb + qc"), ("approve", "owner only: release a private upload")):
        x = s.add_parser(n, help=h); x.add_argument("episode")
    x = s.add_parser("publish", help="upload after QC"); x.add_argument("episode"); x.add_argument("--file", default="long"); x.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    if a.cmd == "help": return p.print_help()
    from engine import render as R, qc as Q
    if a.cmd == "setup":
        from engine.voice import fetch_models
        fetch_models(); return Q.doctor()
    if a.cmd == "doctor": return Q.doctor()
    if a.cmd == "castsheet": return R.cast_sheet("brand/cast_sheet.png")
    if a.cmd == "new": return Q.new(a.slug)
    if a.cmd == "check": return Q.check(a.episode)
    if a.cmd == "render": return R.render(a.episode)
    if a.cmd == "shorts": return shorts(a.episode)
    if a.cmd == "thumb": return R.thumbnail(a.episode)
    if a.cmd == "qc": return Q.qc(a.episode)
    if a.cmd == "make":
        Q.check(a.episode); R.render(a.episode); shorts(a.episode); R.thumbnail(a.episode); return Q.qc(a.episode)
    if a.cmd == "research":
        from engine import research; return research.run()
    if a.cmd == "stats":
        from engine import youtube; return youtube.stats()
    if a.cmd == "login-youtube":
        from engine import youtube; return youtube.login()
    from engine import publish
    return publish.approve(a.episode) if a.cmd == "approve" else publish.publish(a.episode, a.file, a.dry_run)


def shorts(ep):
    from engine import render as R
    from engine.common import load_ep
    for s in load_ep(ep)[1].get("shorts", []): R.render(ep, s["name"])


if __name__ == "__main__":
    main()
