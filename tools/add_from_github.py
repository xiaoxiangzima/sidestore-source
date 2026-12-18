#!/usr/bin/env python3
"""从 GitHub 仓库拉取最新 Release 里的 .ipa 并加入源。

用法:
    python3 tools/add_from_github.py owner/repo [--asset 正则] [--name ..] [--developer ..] [--icon 本地png]
"""
import argparse
import json
import os
import re
import sys
import tempfile
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import add_app  # noqa: E402


def http_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "sidestore-source-builder", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "sidestore-source-builder"})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", help="owner/repo")
    ap.add_argument("--asset", default=r"\.ipa$", help="附件名匹配正则（默认匹配 .ipa 结尾）")
    ap.add_argument("--name")
    ap.add_argument("--developer")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--desc", default="")
    ap.add_argument("--icon")
    ap.add_argument("--tint")
    args = ap.parse_args()

    rel = http_json(f"https://api.github.com/repos/{args.repo}/releases/latest")
    tag = rel.get("tag_name", "")
    assets = [a for a in rel.get("assets", []) if re.search(args.asset, a["name"], re.I)]
    if not assets:
        raise SystemExit(f"{args.repo} 最新 Release({tag}) 里没有匹配 {args.asset} 的附件")
    asset = assets[0]

    tmpdir = tempfile.mkdtemp(prefix="ss-ipa-")
    ipa_path = os.path.join(tmpdir, asset["name"])
    print(f"下载 {asset['browser_download_url']} ...")
    download(asset["browser_download_url"], ipa_path)

    developer = args.developer or args.repo.split("/")[0]
    notes = (rel.get("body") or "").strip()
    date_str = (rel.get("published_at") or "")[:10] or None

    add_app.add_app(
        ipa_path,
        name=args.name,
        developer=developer,
        subtitle=args.subtitle,
        desc=args.desc,
        icon=args.icon,
        tint=args.tint,
        notes=notes[:300],
        date_str=date_str,
    )


if __name__ == "__main__":
    main()