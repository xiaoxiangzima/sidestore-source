#!/usr/bin/env python3
"""批量更新 repos.txt 里的所有仓库（有新版才写入）。

repos.txt 每行一个来源，可带可选参数：
    owner/repo                                  # GitHub 仓库
    https://host/owner/repo                     # Gitea 等自建站点仓库
    owner/repo | --name 名称 --asset 正则
"""
import os
import shlex
import subprocess
import sys
import urllib.parse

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
        script = "add_from_github.py"
        if repo.startswith("http://") or repo.startswith("https://"):
            host = urllib.parse.urlparse(repo).netloc.lower()
            if host not in ("github.com", "www.github.com"):
                script = "add_from_gitea.py"
        cmd = [sys.executable, os.path.join(ROOT, "tools", script), repo] + shlex.split(extra)
        print(f"\n=== {repo} ===")
        r = subprocess.run(cmd)
        if r.returncode != 0:
            print(f"跳过/失败: {repo}")


if __name__ == "__main__":
    main()