# 更新记录（CHANGELOG）

本项目的更新记录，按日期倒序。每次调整计划、知识库、脚本或界面时，建议在此追加一条。

## 2026-12-25 · 1.3.1 · 反爬补充措施与说明

- 新增根目录 [robots.txt](<robots.txt>)（`Disallow: /`），本地服务新增 `/robots.txt` 路由。
- 看板 `index.html` 与阅读页/错误页增加 `<meta name="robots" content="noindex, nofollow, noarchive">` 与 `referrer=no-referrer`。
- 本地服务所有响应增加 `X-Robots-Tag: noindex, nofollow, noarchive`。
- README 增加「反爬与公开范围」：说明 GitHub 公开仓库无法用 robots/noindex 可靠屏蔽爬虫，唯一可靠方式是设为 Private；上述措施仅对自建站点/Pages 生效。

## 2026-12-25 · 1.3.0 · 公开仓库初始化

- 初始化 Git 仓库（`main` 分支）；新增 `.gitignore`（排除 API Key 配置、知识容器备份、原始 zip、Python/编辑器缓存）与 `.gitattributes`（统一换行/二进制识别）。
- 新增根目录 [LICENSE](<LICENSE>)（CC BY-NC-SA 4.0，原文与知识内容）、[LICENSE-CODE](<LICENSE-CODE>)（MIT，自写脚本与看板代码）与 [NOTICE.md](<NOTICE.md>)（来源、署名、修改说明、商业使用与隐私提示）。
- 新增 `data/ai_config.example.json`；`data/ai_config.json` 不提交。
- 同步 README：公开仓库说明、许可与隐私检查、`archive/*.zip` 不入库说明；`archive/README.md` 更新。
- 当前提交为初始干净状态：84 天计划 / 13 篇知识库 / 63 个概念 159 条关联 / 学习进度为空；初始快照 `ai-guide-main/` 一并提交，共约 1000 个文件、17 MB。
- 已创建并推送公开 GitHub 仓库：<https://github.com/xiaoyi478/ai-study-desk>（`main` 分支，`origin` 已配置）。

## 2026-12-25 · 1.2.0 · 知识容器归档分类 + 文件归档与文档同步

- 知识容器新增分类归档：`知识容器/分类/<分类>/<概念>.md`（带 YAML front matter 与 `[[概念名]]` 互链，适合 Obsidian）、`知识容器/归档/`（移除概念时保留原卡片）、自动生成的 `知识容器/README.md`。
- 概念图谱扩展：从首批 34 个概念 / 69 条关联扩展到 63 个概念 / 159 条关联（补充 AI 基础、工程与上线等分类）；导出同步更新。
- 新增学习归档 [`学习记录/2026-12-25-大模型原理与上下文工程-学习归档.md`](<学习记录/2026-12-25-大模型原理与上下文工程-学习归档.md>)：从当日对话整理的学习地图、易混对照表、自测题与知识卡片索引，对应知识容器新增的 29 张概念卡；`学习记录/README.md` 增加归档入口。
- 知识容器界面新增：卡片/思维导图切换、图片知识点（粘贴/拖入/选择文件，存入 `知识容器/媒体/`）、放入时的「我的理解」输入、概念卡阅读更完整；详情里可手动改分类（自动分类不准时），归档文件可在线查看（`/view?src=vault`）。
- 新增 `archive/`：归档原始仓库压缩包、文件清单与来源清单；说明更新原文的流程。
- 新增目录说明：`knowledge-base/README.md`、`plan/README.md`、`data/README.md`、`tools/README.md`、`学习记录/README.md`、`知识容器/README.md`、`screenshots/README.md`。
- 新增 `screenshots/`：今日学习、知识容器、思维导图、概念卡片、阅读页五个预览截图，README 增加「界面预览」。
- 新增本 `CHANGELOG.md`；更新根目录 `README.md` 与 `学习教练SOP.md`，补齐知识容器、AI 配置、数据隐私与更新流程。
- 清理临时分析脚本与缓存（`_*.py`、`tools/__pycache__` 等）。
- 修复/完善：阅读页列表内链接与加粗渲染、知识容器搜索索引、移动端顶栏与导航细节、重置进度后的视图回跳。
- 校验：`python tools/study.py build` 的计划链接全部通过；`node --check dashboard/app.js` 通过；文档本地链接/图片校验通过（138 条，含 README、SOP、知识库、各目录说明、知识归档与截图说明）。

## 2026-12-25 · 1.1.0 · 知识容器

- 新增 `tools/knowledge.py`、`tools/knowledge_seeds.py`：概念容器引擎，含 54 个内置概念、自动分类、关系图谱、自动展开、掌握度、我的理解、链接抓取、图片笔记与可选 AI 深化（OpenAI 兼容接口）。
- 新增 `data/knowledge.json`、`data/ai_config.json` 与 `知识容器/我的知识容器.md` 自动导出。
- 看板新增「知识容器」页面：放入概念/链接、分类筛选、筛选、概念详情（关联跳转、掌握度、我的理解、继续衍生、AI 深化、移除）、AI 设置、导出与在线查看。
- CLI 新增 `kb` 子命令（`add / expand / ai / list / show / export / config`）；服务端新增 `/api/kn/export`、`/kn-media/` 与 `kn_*` 动作。
- 初始容器：首批 34 个概念、69 条关联（来自内置图谱的首次使用与示例理解）；1.2.0 扩展为 63 个概念、159 条关联。

## 2026-12-25 · 1.0.0 · 个人 AI 学习台

- 基于 `liyupi/ai-guide`（2026-12-25 快照）搭建：`ai-guide-main/` 原文、84 天 / 12 周 / 3 阶段学习计划。
- 知识库 13 篇：学习地图、AI 与 Vibe Coding 入门、提示词与对话工程、上下文与记忆管理、核心心法与开发流程、AI 编程工具与模型选择、AI 核心概念与 Agent、编程基础与技术栈、项目实战与上线、产品变现与长期成长、术语速查表、常见问题与排错、我的学习法。
- 本地看板 5 个页面：今日学习、学习路线、知识与笔记、学习统计、使用说明；支持自测、费曼回答、笔记自动保存、间隔复习（第 N-1 / N-3 / N-7 天）、深浅色主题、手机布局、原文/笔记阅读器与全文搜索。
- 每日计划：`每日计划/第01天.md` … `第84天.md`、`今日计划.md`；学习记录自动导出到 `学习记录/我的学习笔记.md`。
- 命令行：`today / done / undo / note / feynman / quiz / minutes / status / review / search / serve / build / export / reset`。
- 学习教练：`学习教练SOP.md`，配套 DSH 每日陪学流程。
- 数据：`data/progress.json`；设置：`profile.json`。

## 后续可做

- 把知识容器与每日计划的「今日概念」进一步联动（例如从某天一键把核心概念放入容器）。
- 增加「毕业后的长期循环」页面（每周一个小项目 + 两篇输出 + 每月资讯复盘）。
- 把原文配图做本地缓存，进一步改善离线阅读体验（需注意 CC BY-NC-SA 署名与非商业限制）。
- 增加导出为 HTML/PDF 的学习报告。
