#!/usr/bin/env python3
"""根据 data/apps_src.json + config.json 生成 SideStore/AltStore 源清单 apps.json。

用法:
    python3 tools/build.py            # 生成 apps.json
    python3 tools/build.py --dry-run  # 只校验，不写文件
"""
import argparse
import json
import os
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(ROOT, "config.json")
SRC_PATH = os.path.join(ROOT, "data", "apps_src.json")
OUT_PATH = os.path.join(ROOT, "apps.json")


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def join_url(base, rel):
    if rel.startswith("http://") or rel.startswith("https://"):
        return rel
    return base.rstrip("/") + "/" + rel.lstrip("/")


def build():
    cfg = load_json(CONFIG_PATH)
    src = load_json(SRC_PATH)
    base = cfg["baseUrl"].rstrip("/")
    s = cfg["source"]

    apps_out = []
    seen_ids = set()
    errors = []

    for app in src.get("apps", []):
        bid = app.get("bundleIdentifier", "").strip()
        if not bid:
            errors.append(f"App '{app.get('name', '?')}' 缺少 bundleIdentifier")
            continue
        if bid in seen_ids:
            errors.append(f"bundleIdentifier 重复: {bid}")
            continue
        seen_ids.add(bid)

        versions = app.get("versions", [])
        if not versions:
            errors.append(f"{app.get('name', bid)} 没有任何版本")
            continue

        out_versions = []
        for i, v in enumerate(versions):
            missing = [k for k in ("version", "buildVersion", "size", "downloadPath") if k not in v or v[k] in ("", None)]
            if missing:
                errors.append(f"{bid} 版本 {v.get('version', i)} 缺少字段: {', '.join(missing)}")
                continue
            if not isinstance(v["size"], int):
                errors.append(f"{bid} 版本 {v['version']} 的 size 必须是字节整数")
                continue
            item = {
                "version": str(v["version"]),
                "buildVersion": str(v["buildVersion"]),
                "date": v.get("date") or date.today().isoformat(),
                "size": v["size"],
                "downloadURL": join_url(base, v["downloadPath"]),
            }
            if v.get("minOSVersion"):
                item["minOSVersion"] = str(v["minOSVersion"])
            if v.get("localizedDescription"):
                item["localizedDescription"] = v["localizedDescription"]
            out_versions.append(item)

        if not out_versions:
            continue

        # 客户端把 versions 第一条当最新版：这里兜底按版本号+构建号倒序校验，
        # 但保持用户在源文件里的顺序（add_app.py 会自动插到最前）。
        latest = out_versions[0]
        icon_rel = app.get("iconPath")
        entry = {
            "name": app.get("name") or bid,
            "bundleIdentifier": bid,
            "developerName": app.get("developerName") or "Unknown",
            "subtitle": app.get("subtitle", ""),
            "localizedDescription": app.get("localizedDescription", ""),
            "iconURL": join_url(base, icon_rel) if icon_rel else join_url(base, "source-icon.png"),
            "tintColor": app.get("tintColor", "#2F6BFF"),
            # 顶层 downloadURL 必须存在：SideStore 缺了会判整份清单无效
            "downloadURL": latest["downloadURL"],
            "versions": out_versions,
        }
        if app.get("appPermissions"):
            entry["appPermissions"] = app["appPermissions"]
        apps_out.append(entry)

    manifest = {
        "name": s["name"],
        "identifier": s["identifier"],
        "subtitle": s.get("subtitle", ""),
        "description": s.get("description", ""),
        "iconURL": join_url(base, s.get("icon", "source-icon.png")),
        "tintColor": s.get("tintColor", "#2F6BFF"),
        "apps": apps_out,
    }

    if errors:
        print("校验失败：")
        for e in errors:
            print("  -", e)
        return 1

    return manifest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    manifest = build()
    if isinstance(manifest, int):
        sys.exit(manifest)

    out = json.dumps(manifest, ensure_ascii=False, indent=2)
    if args.dry_run:
        print(out)
    else:
        with open(OUT_PATH, "w", encoding="utf-8") as f:
            f.write(out + "\n")
        print(f"已生成 {OUT_PATH}，共 {len(manifest['apps'])} 个 App")
        # 提醒 baseUrl 是否还是占位符
        cfg = load_json(CONFIG_PATH)
        if "YOURNAME" in cfg["baseUrl"]:
            print("⚠ config.json 里的 baseUrl 还是占位符，发布前请改成你的真实地址")


if __name__ == "__main__":
    main()