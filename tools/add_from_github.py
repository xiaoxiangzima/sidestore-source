#!/usr/bin/env python3
"""从 GitHub 仓库拉取最新 Release 里的 .ipa 并加入源。

用法:
    python3 tools/add_from_github.py owner/repo [--tag mobile-latest] [--asset 正则] [--name ..] [--developer ..] [--icon 本地png]
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import add_app  # noqa: E402
import build as builder  # noqa: E402


def gh_api(url):
    out = subprocess.check_output(["gh", "api", url], text=True)
    return json.loads(out)


def version_key(name):
    """按文件名中的版本号排序，避免滚动 Release 里拿到旧版本附件。"""
    m = re.search(r"(\d+(?:\.\d+)+)", name)
    return tuple(int(x) for x in m.group(1).split(".")) if m else ()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", help="owner/repo")
    ap.add_argument("--tag", help="指定 Release tag；省略则取 latest")
    ap.add_argument("--asset", default=r"\.ipa$", help="附件名匹配正则（默认匹配 .ipa 结尾）")
    ap.add_argument("--name")
    ap.add_argument("--developer")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--desc", default="")
    ap.add_argument("--icon")
    ap.add_argument("--tint")
    args = ap.parse_args()

    if args.tag:
        rel = gh_api(f"repos/{args.repo}/releases/tags/{args.tag}")
    else:
        rel = gh_api(f"repos/{args.repo}/releases/latest")
    tag = rel.get("tag_name", "")
    assets = [a for a in rel.get("assets", []) if re.search(args.asset, a["name"], re.I)]
    if not assets:
        raise SystemExit(f"{args.repo} Release({tag}) 里没有匹配 {args.asset} 的附件")
    assets.sort(key=lambda a: version_key(a["name"]), reverse=True)
    asset = assets[0]

    tmpdir = tempfile.mkdtemp(prefix="ss-ipa-")
    print(f"下载 {asset['name']} ...")
    subprocess.check_call([
        "gh", "release", "download", tag, "-R", args.repo,
        "-p", asset["name"], "-D", tmpdir,
    ])
    ipa_path = os.path.join(tmpdir, asset["name"])
    if not os.path.exists(ipa_path):
        raise SystemExit(f"下载失败：{ipa_path} 不存在")

    meta = add_app.read_ipa(ipa_path)
    src = builder.load_json(add_app.SRC_PATH)
    existing = next((a for a in src["apps"] if a["bundleIdentifier"] == meta["bundleIdentifier"]), None)
    if existing and any(
        v["version"] == meta["version"] and str(v.get("buildVersion")) == str(meta["buildVersion"])
        for v in existing.get("versions", [])
    ):
        print(f"已是最新: {meta['bundleIdentifier']} v{meta['version']} ({meta['buildVersion']})")
        return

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