#!/usr/bin/env python3
"""把一个本地 IPA 加入源：读 Info.plist、拷贝 IPA/图标、写入 data/apps_src.json 并重建 apps.json。

用法:
    python3 tools/add_app.py --ipa ./xxx.ipa [--name 名称] [--developer 作者] [--subtitle 副标题]
                             [--desc 描述] [--icon ./icon.png] [--tint "#2F6BFF"]
                             [--notes "更新说明"]
"""
import argparse
import json
import os
import plistlib
import re
import shutil
import sys
import zipfile
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_PATH = os.path.join(ROOT, "data", "apps_src.json")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build as builder  # noqa: E402


def read_ipa(ipa_path):
    with zipfile.ZipFile(ipa_path) as z:
        names = z.namelist()
        plist_name = next(
            (n for n in names if re.match(r"^Payload/[^/]+\.app/Info\.plist$", n)),
            None,
        )
        if not plist_name:
            raise SystemExit("IPA 里找不到 Payload/xxx.app/Info.plist，不是合法的 IPA")
        info = plistlib.loads(z.read(plist_name))
        app_dir = os.path.dirname(plist_name)

        # 尝试从包里找最大的 PNG 作为图标兜底
        icon_bytes = None
        best = 0
        for n in names:
            if not n.startswith(app_dir + "/") or "/" in n[len(app_dir) + 1 :]:
                continue
            if re.search(r"AppIcon|Icon", os.path.basename(n), re.I) and n.lower().endswith(".png"):
                data = z.read(n)
                if len(data) > best:
                    best = len(data)
                    icon_bytes = data

    return {
        "bundleIdentifier": info["CFBundleIdentifier"],
        "version": info["CFBundleShortVersionString"],
        "buildVersion": str(info["CFBundleVersion"]),
        "minOSVersion": info.get("MinimumOSVersion", ""),
        "displayName": info.get("CFBundleDisplayName") or info.get("CFBundleName") or info["CFBundleIdentifier"],
        "size": os.path.getsize(ipa_path),
        "icon_bytes": icon_bytes,
    }


def add_app(ipa_path, name=None, developer=None, subtitle="", desc="", icon=None, tint=None, notes="", date_str=None):
    meta = read_ipa(ipa_path)
    bid = meta["bundleIdentifier"]

    # 拷贝 IPA，文件名带版本号
    ipa_name = f"{bid}-{meta['version']}.ipa"
    ipa_rel = f"ipas/{ipa_name}"
    os.makedirs(os.path.join(ROOT, "ipas"), exist_ok=True)
    shutil.copy2(ipa_path, os.path.join(ROOT, ipa_rel))

    # 图标
    os.makedirs(os.path.join(ROOT, "icons"), exist_ok=True)
    icon_rel = None
    if icon:
        ext = os.path.splitext(icon)[1].lower() or ".png"
        icon_rel = f"icons/{bid}{ext}"
        dst = os.path.join(ROOT, icon_rel)
        if os.path.abspath(icon) != os.path.abspath(dst):
            shutil.copy2(icon, dst)
    elif meta["icon_bytes"]:
        icon_rel = f"icons/{bid}.png"
        with open(os.path.join(ROOT, icon_rel), "wb") as f:
            f.write(meta["icon_bytes"])

    src = builder.load_json(SRC_PATH)
    app = next((a for a in src["apps"] if a["bundleIdentifier"] == bid), None)
    if app is None:
        app = {
            "name": name or meta["displayName"],
            "bundleIdentifier": bid,
            "developerName": developer or "Unknown",
            "subtitle": subtitle,
            "localizedDescription": desc,
            "iconPath": icon_rel,
            "tintColor": tint or "#2F6BFF",
            "versions": [],
        }
        src["apps"].append(app)
    else:
        if name:
            app["name"] = name
        if developer:
            app["developerName"] = developer
        if subtitle:
            app["subtitle"] = subtitle
        if desc:
            app["localizedDescription"] = desc
        if tint:
            app["tintColor"] = tint
        if icon_rel:
            app["iconPath"] = icon_rel

    ver = {
        "version": meta["version"],
        "buildVersion": meta["buildVersion"],
        "date": date_str or date.today().isoformat(),
        "size": meta["size"],
        "minOSVersion": meta["minOSVersion"],
        "downloadPath": ipa_rel,
    }
    if notes:
        ver["localizedDescription"] = notes

    # 去重后插到最前（最新版必须在 versions[0]）
    app["versions"] = [v for v in app["versions"] if not (v["version"] == ver["version"] and v["buildVersion"] == ver["buildVersion"])]
    app["versions"].insert(0, ver)

    with open(SRC_PATH, "w", encoding="utf-8") as f:
        json.dump(src, f, ensure_ascii=False, indent=2)
        f.write("\n")

    manifest = builder.build()
    if isinstance(manifest, int):
        raise SystemExit(1)
    with open(builder.OUT_PATH, "w", encoding="utf-8") as f:
        f.write(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    print(f"已加入: {app['name']} ({bid}) v{meta['version']} ({meta['buildVersion']}), {meta['size']} 字节")
    print(f"IPA: {ipa_rel}")
    return app


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ipa", required=True)
    ap.add_argument("--name")
    ap.add_argument("--developer")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--desc", default="")
    ap.add_argument("--icon")
    ap.add_argument("--tint")
    ap.add_argument("--notes", default="")
    ap.add_argument("--date", default="")
    args = ap.parse_args()
    add_app(args.ipa, args.name, args.developer, args.subtitle, args.desc, args.icon, args.tint, args.notes, args.date or None)


if __name__ == "__main__":
    main()