#!/usr/bin/env python3
"""从自建 Gitea 站点拉取最新 Release 里的 .ipa 并加入源。

用法:
    python3 tools/add_from_gitea.py https://git.example.com/owner/repo [--asset 正则] [--name ..] [--developer ..] [--icon png]
"""
import argparse
import json
import os
import re
import sys
import tempfile
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import add_app  # noqa: E402
import build as builder  # noqa: E402


def parse_repo_url(url):
    u = urllib.parse.urlparse(url.rstrip("/"))
    parts = [p for p in u.path.split("/") if p]
    if len(parts) < 2:
        raise SystemExit(f"Gitea 地址格式不对: {url}")
    owner, repo = parts[0], parts[1].removesuffix(".git")
    return f"{u.scheme}://{u.netloc}", owner, repo


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "sidestore-source-builder", "Accept": "application/json"})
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
    ap.add_argument("url", help="Gitea 仓库地址 https://host/owner/repo")
    ap.add_argument("--asset", default=r"\.ipa$")
    ap.add_argument("--name")
    ap.add_argument("--developer")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--desc", default="")
    ap.add_argument("--icon")
    ap.add_argument("--tint")
    args = ap.parse_args()

    base, owner, repo = parse_repo_url(args.url)
    api = f"{base}/api/v1/repos/{owner}/{repo}"
    rel = get_json(f"{api}/releases/latest")
    tag = rel.get("tag_name", "")
    assets = [a for a in rel.get("assets", []) if re.search(args.asset, a["name"], re.I)]
    if not assets:
        raise SystemExit(f"{owner}/{repo} 最新 Release({tag}) 里没有匹配 {args.asset} 的附件")
    asset = assets[0]

    tmpdir = tempfile.mkdtemp(prefix="ss-gitea-")
    ipa_path = os.path.join(tmpdir, asset["name"])
    print(f"下载 {asset['name']} ...")
    download(asset["browser_download_url"], ipa_path)

    meta = add_app.read_ipa(ipa_path)
    src = builder.load_json(add_app.SRC_PATH)
    existing = next((a for a in src["apps"] if a["bundleIdentifier"] == meta["bundleIdentifier"]), None)
    if existing and any(
        v["version"] == meta["version"] and str(v.get("buildVersion")) == str(meta["buildVersion"])
        for v in existing.get("versions", [])
    ):
        print(f"已是最新: {meta['bundleIdentifier']} v{meta['version']} ({meta['buildVersion']})")
        return

    icon = args.icon
    if icon and not os.path.isabs(icon):
        icon = os.path.join(ROOT, icon)
    developer = args.developer or owner
    notes = (rel.get("body") or "").strip()
    date_str = (rel.get("published_at") or rel.get("created_at") or "")[:10] or None

    add_app.add_app(
        ipa_path,
        name=args.name,
        developer=developer,
        subtitle=args.subtitle,
        desc=args.desc,
        icon=icon,
        tint=args.tint,
        notes=notes[:300],
        date_str=date_str,
    )


if __name__ == "__main__":
    main()