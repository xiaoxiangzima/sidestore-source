#!/usr/bin/env python3
"""批量更新 repos.txt 里的所有 GitHub 仓库（有新版才写入）。

repos.txt 每行一个 owner/repo，可带可选参数：
    owner/repo | --name 名称 --asset 正则
"""
import os
import shlex
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPOS = os.path.join(ROOT, "repos.txt")


def main():
    if not os.path.exists(REPOS):
        print("没有 repos.txt，先新建并每行写一个 owner/repo")
        return
    for line in open(REPOS, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        repo, _, extra = line.partition("|")
        repo = repo.strip()
        cmd = [sys.executable, os.path.join(ROOT, "tools", "add_from_github.py"), repo] + shlex.split(extra)
        print(f"\n=== {repo} ===")
        r = subprocess.run(cmd)
        if r.returncode != 0:
            print(f"跳过/失败: {repo}")


if __name__ == "__main__":
    main()