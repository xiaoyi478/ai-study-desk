# AI 学习台 · 个人 AI 知识库与 84 天学习系统

> GitHub 仓库：<https://github.com/xiaoyi478/ai-study-desk>（公开）
> 根据 [liyupi/ai-guide](https://github.com/liyupi/ai-guide)（程序员鱼皮《Vibe Coding 零基础入门教程》）搭建。
> 面向**完全零基础、每天可投入 2 小时、想系统掌握 AI 知识与编程**的学习者。
> 不是资料搬运，而是把原文拆成「每天能照着走」的任务，并配上一个能记录、复习、搜索、把概念连成网络的本地看板。

## 30 秒开始

1. 双击本目录的 **`启动学习看板.bat`**（或运行 `python tools/study.py serve`），浏览器会打开 `http://127.0.0.1:8765/`。
2. 在「今日学习」里按三件事推进：**精读 → 动手 → 复盘**，完成后点「完成今日学习」。
3. 把今天学到的概念放进「知识容器」：自动分类、展开关联概念，写下自己的理解；以后复习时看「思维导图」。
4. 想看纯文字版：打开 [今日计划.md](<今日计划.md>) 或 [每日计划索引](<每日计划/README.md>)。
5. 每天想让 AI 陪学：对 DSH 说 `请阅读 I:\CC\study\学习教练SOP.md，开始今天的辅导`。

> 看板只监听本机 `127.0.0.1`，进度保存在本地 `data/progress.json`，知识容器保存在 `data/knowledge.json`。截图、打卡、笔记都只属于你。

## 每天怎么学（约 2 小时）

| 时段 | 动作 | 在系统里做什么 |
| --- | --- | --- |
| 约 50 分钟 | **精读** | 点击今日阅读材料，在原文阅读页读完标注章节 |
| 约 50 分钟 | **动手** | 完成「动手」任务，交付物落成链接、文件或记录 |
| 约 20 分钟 | **复盘** | 做自测、写费曼回答与笔记，勾选三件事并打卡 |

- 计划按**完成顺序**推进，不按日历推进：漏了一天不会丢进度，也不需要“补课”。
- 每天都有间隔复习（第 N-1 / N-3 / N-7 天）和 1 道自测题、1 道费曼题。
- 每天顺手把 1–2 个新概念放进「知识容器」（也可在命令行 `kb add`），它会把概念、关联、我的理解和掌握度沉淀下来。
- 更多方法见 [我的学习法](<knowledge-base/12-我的学习法.md>)。

## 这套系统里有什么

| 路径 | 内容 |
| --- | --- |
| [知识库 13 篇](<knowledge-base/00-学习地图.md>) | 00 学习地图、01–11 原文提炼（含术语表与排错手册）、12 我的学习法 |
| [今日计划.md](<今日计划.md>) | 自动生成的当天 Markdown 计划，方便打印或放进 Obsidian |
| [每日计划/](<每日计划/README.md>) | 第 1–84 天的完整 Markdown 计划（带勾选框与答案） |
| [学习记录/我的学习笔记.md](<学习记录/我的学习笔记.md>) | 自动导出的打卡、自测、费曼回答与笔记 |
| [学习归档 · 2026-12-25](<学习记录/2026-12-25-大模型原理与上下文工程-学习归档.md>) | 今日对话整理的学习归档（含学习地图、易混对照表与自测题），对应知识容器新增的 29 张概念卡 |
| [学习教练SOP.md](<学习教练SOP.md>) | 让 AI 当教练的完整指令：如何提问、讲解、检查、记录 |
| [知识容器/](<知识容器/README.md>) | 概念卡片导出：`我的知识容器.md`、`分类/<分类>/<概念>.md`、`归档/`、`媒体/` |
| [plan/](<plan/README.md>) | 12 周计划数据（`week-01.json` … `week-12.json`）+ 校验后的 `plan.json`（字段说明见 README） |
| [tools/](<tools/README.md>) | `study.py` 主入口、`knowledge.py` 知识容器引擎、`knowledge_seeds.py` 内置图谱、`mdrender.py` 渲染器 |
| [data/](<data/README.md>) | 私有运行数据：`progress.json`、`knowledge.json`、可选 `ai_config.json` |
| [dashboard/](<dashboard>) | 本地学习看板（原生 HTML/CSS/JS，无需联网与构建） |
| [archive/](<archive/README.md>) | 原始资料归档说明、文件清单与来源清单（原始 zip 仅本地保留，解压后的 `ai-guide-main/` 已入库） |
| [screenshots/](<screenshots/README.md>) | 看板预览截图：今日学习、知识容器、思维导图、概念卡片、阅读页 |
| [CHANGELOG.md](<CHANGELOG.md>) | 版本更新记录（当前 1.3.0） |
| [LICENSE](<LICENSE>) / [LICENSE-CODE](<LICENSE-CODE>) / [NOTICE.md](<NOTICE.md>) | 内容许可（CC BY-NC-SA 4.0）、自写代码许可（MIT）与来源署名 |
| `ai-guide-main/` | 程序员鱼皮原教程快照（只读原文，保留配图链接与许可） |
| [profile.json](<profile.json>) | 你的学习画像：零基础 / 120 分钟 / 系统掌握 AI 与编程 |

知识库章节：

| 编号 | 章节 | 一句话 |
| --- | --- | --- |
| 00 | [学习地图](<knowledge-base/00-学习地图.md>) | 3 阶段 × 12 周 × 84 天总览 |
| 01 | [AI 与 Vibe Coding 入门](<knowledge-base/01-AI 与 Vibe Coding 入门.md>) | AI 的本质与人与 AI 的分工 |
| 02 | [提示词与对话工程](<knowledge-base/02-提示词与对话工程.md>) | 从一次问答到多轮推进 |
| 03 | [上下文与记忆管理](<knowledge-base/03-上下文与记忆管理.md>) | 短期记忆、长期文件与断裂修复 |
| 04 | [核心心法与开发流程](<knowledge-base/04-核心心法与开发流程.md>) | 五心法 + 五步开发流程 + 防失控 |
| 05 | [AI 编程工具与模型选择](<knowledge-base/05-AI 编程工具与模型选择.md>) | 工具四类、模型分层与省额度 |
| 06 | [AI 核心概念与 Agent](<knowledge-base/06-AI 核心概念与 Agent.md>) | 从 LLM 到 Agent、MCP、RAG、Skill |
| 07 | [编程基础与技术栈](<knowledge-base/07-编程基础与技术栈.md>) | 网页三件套、Git、Python、API 与全栈 |
| 08 | [项目实战与上线](<knowledge-base/08-项目实战与上线.md>) | 文档四件套、质量/性能/安全/成本、部署 |
| 09 | [产品变现与长期成长](<knowledge-base/09-产品变现与长期成长.md>) | 需求验证、盈利、SEO/GEO、作品集 |
| 10 | [术语速查表](<knowledge-base/10-术语速查表.md>) | 49 条高频术语 |
| 11 | [常见问题与排错](<knowledge-base/11-常见问题与排错.md>) | 21 个高频问题与可复制提示词 |
| 12 | [我的学习法](<knowledge-base/12-我的学习法.md>) | 费曼、主动回忆、间隔重复与复盘模板 |

## 知识容器：把概念连成网

知识库是「按主题读」，知识容器是「按概念记」。它把今天新学到的概念做成卡片，并自动建立关系：

- **放入**：输入概念名（如 `技术栈`、`RAG`）或粘贴链接；支持粘贴/拖入图片生成图片知识点。放入后可自动展开 1–2 层关联概念。
- **卡片**：一句话、关键要点、生活类比、例子、常见误区、自测、我的理解；掌握度分 4 级（新学 / 理解了 / 会用了 / 能讲清楚）。
- **关系与视图**：内置图谱自动分类（AI 基础、编程基础、工程与上线、产品与增长、学习方法）并建立包含/相关/前置/应用于关系；支持卡片视图与思维导图视图，可在概念间跳转。
- **AI 深化（可选）**：在「知识容器 → AI 设置」配置一个 OpenAI 兼容接口（默认 DeepSeek），可自动补充卡片、提炼链接、识别图片。不配置也能使用全部内置图谱与本地功能。
- **导出与归档**：自动生成 [我的知识容器.md](<知识容器/我的知识容器.md>)，并把每个概念同步为 `知识容器/分类/<分类>/<概念>.md`（带 YAML front matter 与 `[[概念名]]` 互链，可直接用 Obsidian 打开）；移除的概念归档到 `知识容器/归档/`，不丢内容。
- **数据位置**：`data/knowledge.json`；AI 配置在 `data/ai_config.json`（含 Key，明文仅存本机，不要外传或提交）。详细说明见 [知识容器/README.md](<知识容器/README.md>)。

当前容器含 63 个概念、159 条关联：34 张来自内置图谱的首次示例与自动展开，29 张来自今天对话整理（大模型原理与上下文工程，见 [学习归档](<学习记录/2026-12-25-大模型原理与上下文工程-学习归档.md>)）。内置图谱共 54 个种子概念、119 条关系；你随时可以继续添加、展开、改分类或归档，概念数量会随使用变化，看板顶部实时显示。

## 看板六个页面

- **今日学习**：今日目标、三件事、自测、费曼题、笔记、温故、实际用时、完成打卡。
- **学习路线**：12 周 84 天全览，点任意一天查看详情或处理历史记录。
- **知识与笔记**：13 篇知识库 + 原文精读入口 + 全文搜索（计划/知识库/原文/知识容器导出）。
- **知识容器**：概念卡片与思维导图、添加概念/链接/图片、我的理解、掌握度、AI 设置、导出与归档。
- **学习统计**：完成天数、连续打卡、自测正确率、12 周柱状图、阶段进度、笔记回看与导出。
- **使用说明**：每日流程、AI 教练用法、命令行速查、文件地图、许可与重置。

深浅色主题跟随系统，也可手动切换；支持手机浏览器；所有图标为内联 SVG，不依赖外部资源。

## 界面预览

| 今日学习 | 知识容器 |
| --- | --- |
| ![今日学习看板](<screenshots/01-今日学习.png>) | ![知识容器](<screenshots/02-知识容器.png>) |
| **思维导图** | **概念卡片详情** |
| ![思维导图](<screenshots/03-思维导图.png>) | ![概念卡片](<screenshots/04-概念卡片.png>) |

更多截图与说明见 [screenshots/](<screenshots/README.md>)。

## 命令行速查

在看板根目录 `I:\CC\study` 下运行：

```text
python tools/study.py today          # 查看今日计划（同时刷新 今日计划.md）
python tools/study.py done           # 完成今日三件事
python tools/study.py done read      # 只完成精读
python tools/study.py undo read      # 取消某个完成标记
python tools/study.py quiz B         # 回答今日自测（A/B/C/D）
python tools/study.py note "笔记"    # 追加今日笔记（--set 覆盖）
python tools/study.py feynman "回答" # 保存费曼题回答
python tools/study.py minutes 135    # 记录今日实际用时
python tools/study.py status         # 学习进度与各周统计
python tools/study.py review         # 今日间隔复习清单
python tools/study.py search RAG     # 搜索知识库/原文/每日计划
python tools/study.py serve          # 启动看板（默认 8765，--port 可换端口）
python tools/study.py build          # 重建计划、每日 Markdown、导出与看板快照
python tools/study.py export         # 只导出学习笔记
python tools/study.py reset --yes    # 清空进度（谨慎）

# 知识容器
python tools/study.py kb list        # 查看容器里的概念（--category 可筛选）
python tools/study.py kb add "技术栈" --note "我的理解"   # 放入概念或链接，自动分类/展开
python tools/study.py kb show "技术栈"                    # 查看一张概念卡
python tools/study.py kb expand "技术栈" --depth 2        # 继续衍生关联概念
python tools/study.py kb ai "技术栈"                      # AI 深化（需先配置 AI）
python tools/study.py kb export      # 重新生成 知识容器/ 下的全部归档与总览
python tools/study.py kb config --base-url https://api.deepseek.com/v1 --model deepseek-chat --api-key sk-...
python tools/study.py kb config --clear                    # 清除 AI 配置
```

也提供了 `今日学习.bat`（查看今日计划）与 `启动学习看板.bat` 两个双击入口。需要 Python 3.9+（本机已验证 3.9.4），不依赖任何第三方库。图片知识点通过看板「知识容器」添加（粘贴/拖入/选择图片）。

## 和 AI 教练一起学

[学习教练SOP.md](<学习教练SOP.md>) 是一份给 AI 的“上岗说明”：每次先读你的进度和今日计划，再用「提问 → 讲解 → 引导动手 → 自测 → 费曼 → 收尾记录」陪你学。常用开场：

```text
请阅读 I:\CC\study\学习教练SOP.md，然后开始今天的辅导。
请按学习教练 SOP，考考我第 3 天的内容。
请检查我今天的费曼回答，指出不准确的地方，不要直接替我重写。
请按学习教练 SOP，带我做一个 15 分钟的周复盘。
请按学习教练 SOP，抽查我知识容器里的概念（先看 kb list，挑掌握度低的考我）。
```

## 怎么调整计划

- **改每天时间**：编辑 [profile.json](<profile.json>) 的 `daily_minutes`。
- **改课程安排**：编辑 `plan/week-01.json` … `plan/week-12.json`。每个文件包含 `week`、`phase`、`title`、`theme`、`summary` 和 7 个 `days`；每天有 `day`、`title`、`focus`、`read`（`path` + `focus`）、`practice`、`output`、`quiz`（`q`、`options`、`answer`、`explain`）、`feynman`、可选 `review`。其中 `path` 为相对 `ai-guide-main/` 的原文路径；以 `@kb/` 开头表示引用 `knowledge-base/` 下的笔记。改完运行 `python tools/study.py build`。
- **换原文版本**：把新的 `ai-guide` 仓库解压覆盖到 `ai-guide-main/`，再运行 `build`；链接校验会告诉你哪些文件失效。原压缩包与来源清单归档在 [archive/](<archive/README.md>)，更新步骤见该目录 README。
- **备份/迁移**：只备份学习记录时，复制 `data/progress.json` 与 `学习记录/`；想连知识容器一起带走，再加 `data/knowledge.json` 与 `知识容器/`。换机器时连同整个目录一起拷走最省事（`tools/`、`dashboard/`、`plan/`、`knowledge-base/`、`ai-guide-main/` 都带上），再双击启动。`data/ai_config.json` 含 Key，单独保管、不要外传。

## 内容来源与许可

- **原文**：程序员鱼皮《Vibe Coding 零基础入门教程》，开源仓库 <https://github.com/liyupi/ai-guide>；在线阅读 <https://ai.codefather.cn/vibe>。本工作区中的 `ai-guide-main/` 是 2026-12-25 的快照（GitHub 直连不可达时通过镜像下载）。
- **许可**：教程文档与配图采用 **CC BY-NC-SA 4.0**——可分享、可改编，需署名、**禁止商业使用**、衍生作品需相同协议。知识库笔记与每日计划是本系统基于原文的个人学习提炼，仅限个人学习，不得商用；如需商业授权请联系原作者（见仓库 README）。
- **配套视频课**（可选，独立付费）：[B 站 · 小白都能学的 AI 编程实战](https://bilibili.com/cheese/play/ss475098271) ｜ [鱼皮 AI 导航课程页](https://ai.codefather.cn/course/2087008226460565505)。本系统的 84 天计划不依赖视频课，可独立完成。
- **知识容器**：内置概念图谱（`tools/knowledge_seeds.py`）与看板/脚本是本工作区自建的辅助学习材料，用于个人学习；概念内容基于公开的编程与 AI 常识整理，并结合了本教程的学习路线，不能替代原文与官方文档。配置 AI 扩展后生成的内容需自行核对。
- **看板与脚本**：本工作区自建部分（`tools/`、`dashboard/`、`plan/`、`knowledge-base/`、`知识容器/`、`学习记录/` 等）为个人学习用途，无商业授权。`archive/` 中的原文压缩包与 `ai-guide-main/` 仍适用原仓库许可。
- **更新记录**：见 [CHANGELOG.md](<CHANGELOG.md>)；当前为 1.3.0（2026-12-25，公开仓库初始化）。
- **公开仓库**：本仓库可作为公开项目发布。根目录 [LICENSE](<LICENSE>) 为原文与知识内容的 CC BY-NC-SA 4.0 许可，[LICENSE-CODE](<LICENSE-CODE>) 为自写脚本/看板代码的 MIT 许可，[NOTICE.md](<NOTICE.md>) 给出署名、修改说明与商业使用提示。原文仓库、笔记、计划、知识容器与截图均已保留来源链接，请勿移除署名或用于商业用途。
- **公开前的隐私检查**：`data/ai_config.json`（API Key）、`data/knowledge.backup-*.json` 与 `archive/*.zip` 已在 `.gitignore` 中排除。当前已提交的是初始干净状态；开始记录个人学习后，如果不想公开「我的学习笔记」、打卡进度与看板快照，请按 `.gitignore` 注释取消跟踪 `data/progress.json`、`dashboard/data.js`、`学习记录/我的学习笔记.md`；知识容器里的「我的理解」如需保密，也请先导出/清理 `data/knowledge.json` 与 `知识容器/`。

## 反爬与公开范围

- **GitHub 仓库页面无法可靠反爬**：仓库页由 GitHub 控制，公开仓库根目录的 `robots.txt` 对 `github.com/<user>/<repo>` 页面不起作用；搜索引擎仍可能收录仓库。要确保项目不被爬取/收录，唯一可靠方式是把仓库设为 **Private**（Settings → General → Danger Zone → Change visibility），或仅在本机/内网使用。
- **本仓库已做的补充措施**（适用于部署到自建站点 / GitHub Pages 时）：根目录 [robots.txt](<robots.txt>) 禁止抓取；看板与阅读页加入 `<meta name="robots" content="noindex, nofollow, noarchive">`；本地服务所有响应带 `X-Robots-Tag: noindex, nofollow, noarchive`。这些措施**不能**阻止 GitHub 仓库页被索引。
- **本地看板只监听 `127.0.0.1`**，默认不暴露到局域网/公网；不要用内网穿透或公网反向代理直接暴露它，除非你明确要公开并已做好访问控制。
- 如仓库已经公开并被收录，改为 Private 后可在 Google Search Console / Bing Webmaster 提交移除请求；GitHub 自身搜索会随仓库变为私有而移除。

## 常见问题

**看板打不开 / 端口被占用？**
双击 `启动学习看板.bat` 会自动尝试 8765–8774；也可以 `python tools/study.py serve --port 8899` 指定端口。也可直接双击 `dashboard/index.html`，但那是只读快照，无法保存。

**提示找不到 Python？**
安装 Python 3.9+，安装时勾选 “Add Python to PATH”，重开终端后再试。本系统只用标准库。

**笔记/进度存在哪里？**
`data/progress.json`；`学习记录/我的学习笔记.md` 是供阅读的导出副本；`dashboard/data.js` 是只读快照。重置进度只清空 `progress.json` 中的学习记录，不影响知识库、知识容器与计划。

**知识容器存在哪里？怎么备份/清空？**
概念与关系在 `data/knowledge.json`，导出在 `知识容器/`（`我的知识容器.md`、`分类/`、`归档/`、`媒体/`）。备份这两处即可。清空容器：在看板里逐个移除概念（移除会归档到 `知识容器/归档/`），或备份后删除 `data/knowledge.json`。AI 配置在 `data/ai_config.json`，可在「知识容器 → AI 设置」里清除。

**AI 深化需要花钱吗？要配置吗？**
它是可选功能。不配置时，知识容器的内置图谱、分类、展开、链接收藏、图片笔记都可用。配置时填写一个 OpenAI 兼容接口地址、模型与 API Key（默认示例为 DeepSeek），调用产生的费用由你的账号承担；Key 只保存在本机 `data/ai_config.json`，请不要外传。

**搜索不到内容？**
搜索覆盖 `knowledge-base/`、`每日计划/`、根目录文档、`知识容器/` 导出与 `ai-guide-main/`（排除 `translations`、`.vuepress` 等）。第一次搜索会建立内存索引，稍等片刻；索引随服务重启刷新。

**如何更新「今日计划.md」？**
运行 `python tools/study.py build` 或 `today`；完成打卡后，看板会自动更新当前进度。

---

祝你在 84 天后，拥有 3–5 个能拿得出手的作品、一套自己的 AI 工作流，以及继续学习的底气。
