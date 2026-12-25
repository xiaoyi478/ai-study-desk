# archive · 原始资料归档

这里保存的是本学习系统所依据的**原始快照**，用于溯源、离线恢复和后续更新对照。日常学习不需要打开这里的文件。

| 文件 | 内容 |
| --- | --- |
| `ai-guide-source-2026-12-25.zip` | 从 GitHub `liyupi/ai-guide` `main` 分支下载的仓库压缩包（2026-12-25 快照，约 7.4 MB）。**仅在本地保留，不提交到 Git**（解压后的 `ai-guide-main/` 已入库）；需要时可按下方地址重新下载 |
| `source-files.json` | 下载时通过 jsDelivr 获取的仓库文件清单（路径、大小、哈希，供核对） |
| `source-inventory.txt` | 按目录整理的中文 Markdown 文件清单（含文件大小；排除 translations） |

## 说明

- 原始仓库：<https://github.com/liyupi/ai-guide>（程序员鱼皮《Vibe Coding 零基础入门教程》）。
- 本机直连 GitHub 不可达，快照通过镜像 `gh-proxy.com` 下载；下载后解压为工作区根目录下的 `ai-guide-main/`。
- 公开仓库已包含解压后的 `ai-guide-main/`、来源清单与许可文件；`.gitignore` 中的 `archive/*.zip` 仅用于避免重复提交二进制压缩包。
- 原文与配图采用 **CC BY-NC-SA 4.0** 许可：可分享、可改编，需署名、**禁止商业使用**、衍生作品需同协议。本归档仅用于个人学习与溯源，不得商用。根目录 [LICENSE](<../LICENSE>) 与 [NOTICE.md](<../NOTICE.md>) 说明了本仓库的许可与署名。
- 原文中引用的部分图片托管在 `pic.yupi.icu` 等外部域名；离线阅读时图片可能无法加载，可在阅读页点击原文标题或在浏览器中联网查看。

## 如何更新原文

1. 下载最新仓库压缩包（`https://github.com/liyupi/ai-guide/archive/refs/heads/main.zip` 或镜像）。
2. 解压后的内容覆盖工作区的 `ai-guide-main/`（保留本 `archive/` 不动）。
3. 运行 `python tools/study.py build`，检查输出里是否有「阅读链接失效」的提示；如有，按提示修正 `plan/week-*.json` 或 `knowledge-base/` 中的路径。
4. 把新的压缩包按日期存入本目录（例如 `ai-guide-source-2027-01-01.zip`），并在 [CHANGELOG.md](<../CHANGELOG.md>) 记录一次更新。

> 更新原文不会改动你的学习进度（`data/progress.json`）或知识容器（`data/knowledge.json`）。
