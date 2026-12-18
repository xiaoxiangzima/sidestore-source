# SideStore 自建源

一份静态托管、无需服务端的 SideStore / LiveContainer 应用源。源清单 `apps.json` 由 `data/apps_src.json` + `config.json` 自动生成。

## 目录

| 路径 | 作用 |
|---|---|
| `config.json` | **发布前先改这里**：`baseUrl` 填你的最终地址（如 `https://用户名.github.io/仓库名`） |
| `data/apps_src.json` | 源的数据源（脚本维护，不用手改） |
| `apps.json` | 生成的源清单，客户端添加这个地址 |
| `ipas/` | 安装包，文件名 `<bundleId>-<version>.ipa` |
| `icons/` | 应用图标 |
| `source-icon.png` | 源图标（占位图，可替换成 1024×1024 png） |
| `repos.txt` | 批量更新用的 GitHub 仓库列表 |
| `tools/` | 入库 / 构建脚本 |

## 首次发布到 GitHub Pages

1. 在 GitHub 新建公开仓库（比如 `sidestore-source`）。
2. 把 `config.json` 的 `baseUrl` 改成 `https://你的用户名.github.io/仓库名`，再跑一次 `python3 tools/build.py`。
3. 把整个目录推上去：

```bash
git init
git add -A
git commit -m "init source"
git branch -M main
git remote add origin https://github.com/你的用户名/仓库名.git
git push -u origin main
```

4. 仓库 Settings → Pages → Source 选 `Deploy from a branch`，分支 `main`，目录 `/ (root)`，保存。
5. 等一两分钟，手机蜂窝网络打开 `https://你的用户名.github.io/仓库名/apps.json` 能看到 JSON 即成功。
6. SideStore / LiveContainer → Sources → 右上角 `+` → 粘贴上面的 `apps.json` 地址。

## 添加 App

### 方式 A：从 GitHub 仓库自动拉最新 Release

```bash
python3 tools/add_from_github.py owner/repo
# 指定名字、副标题、本地图标等
python3 tools/add_from_github.py owner/repo --name 文件管理 --subtitle 文件管理器 --icon ./icon.png
```

要求 Release 附件里有 `.ipa`；匹配规则默认 `\.ipa$`，可用 `--asset "正则"` 改。

### 方式 B：本地 IPA

```bash
python3 tools/add_app.py --ipa ./xxx.ipa --developer 原作者 --subtitle 一句话简介
```

脚本会自动读取 `Info.plist` 里的 bundleId / 版本号 / 构建号 / minOSVersion / 字节大小，拷贝 IPA 和图标，把新版本插到 `versions` 最前面并重建 `apps.json`。

### 批量更新

把仓库写进 `repos.txt`（每行 `owner/repo`，可带 `| --name 名称`；自建 Gitea 站点直接写完整地址 `https://host/owner/repo`），然后：

```bash
python3 tools/update_all.py
```

仓库自带 `.github/workflows/update.yml`：推上 GitHub 后每天北京时间 10:00 自动检查更新并提交，也可以在 Actions 里手动触发。不需要 Actions 的话删掉 `.github` 目录即可。

## 只改源信息 / 重建清单

改 `config.json` 里的源名称、描述、图标后运行：

```bash
python3 tools/build.py
```

## 校验要点（脚本已内置）

- 顶层 `downloadURL` 与 `versions[0]` 一致（SideStore 缺顶层字段会判整份清单无效）
- `versions` 新版本在前
- `size` 为精确字节数
- `bundleIdentifier` 不重复