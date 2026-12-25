# tools · 学习台脚本

全部脚本只依赖 Python 3.9+ 标准库，不需要安装第三方包。

| 文件 | 职责 |
| --- | --- |
| `study.py` | 主入口：命令行、本地 HTTP 服务、计划校验/生成、Markdown 导出、阅读器、搜索、知识容器命令 |
| `knowledge.py` | 知识容器引擎：概念卡、关系、自动分类/展开、链接抓取、图片笔记、AI 扩展、导出；同时把每个概念归档到 `知识容器/分类/<分类>/`、把移除的概念归档到 `知识容器/归档/`，并生成 `知识容器/README.md` |
| `knowledge_seeds.py` | 知识容器的内置概念图谱与分类词表（54 个种子概念） |
| `mdrender.py` | 无依赖 Markdown 渲染器，供阅读页与导出摘要使用 |

## 常用命令（在工作区根目录运行）

```text
# 每日学习
python tools/study.py today
python tools/study.py done
python tools/study.py done read
python tools/study.py quiz B
python tools/study.py note "今天的笔记"
python tools/study.py feynman "费曼题回答"
python tools/study.py minutes 120
python tools/study.py status
python tools/study.py review
python tools/study.py search RAG

# 看板与构建
python tools/study.py serve
python tools/study.py build
python tools/study.py export
python tools/study.py reset --yes

# 知识容器
python tools/study.py kb add "技术栈" --note "我的理解"
python tools/study.py kb add "https://example.com/article"
python tools/study.py kb list
python tools/study.py kb show "技术栈"
python tools/study.py kb expand "技术栈" --depth 2
python tools/study.py kb ai "技术栈"
python tools/study.py kb export
python tools/study.py kb config --base-url https://api.deepseek.com/v1 --model deepseek-chat --api-key sk-...
python tools/study.py kb config --clear
```

## 开发约定

- 修改计划：改 `plan/week-*.json`，然后 `python tools/study.py build`；`build` 会校验 84 天序号、7 天/周、所有阅读链接是否存在。字段说明见 [plan/README.md](<../plan/README.md>)。
- 修改看板：`dashboard/` 下是原生 HTML/CSS/JS，没有构建步骤；改完刷新浏览器即可（Python 服务端渲染的阅读页需重启 `serve` 才生效）。
- 修改知识容器：状态由 `knowledge.public_state()` 提供；前端通过 `/api/action` 发送 `kn_*` 动作，CLI 复用 `kn.handle_action()`。卡片字段、分类、归档路径由 `knowledge.py` 统一维护；`知识容器/分类/`、`知识容器/归档/`、`知识容器/README.md` 都是生成物，不要手改。
- 数据文件只写入 `data/`、`学习记录/`、`每日计划/`、`知识容器/`、`dashboard/data.js` 与根目录 `今日计划.md`；不要手改这些生成物，改源数据后重新 `build`。
- 图片知识点通过看板「知识容器 → 添加图片」添加（支持粘贴、拖入、选择文件，单张上限 6MB）；命令行暂不支持图片，可用 `kb add "图片笔记名"` 手动加概念后再在看板补图。
- 原文目录 `ai-guide-main/` 视为只读；任何个人理解请写进 `knowledge-base/`、`data/` 或笔记。
- 建议每次修改后运行：

```text
python -m py_compile tools/study.py tools/knowledge.py tools/mdrender.py
node --check dashboard/app.js
python tools/study.py build
```

（`node --check` 仅用于检查前端 JS 语法，运行看板本身不需要 Node.js。）
