# NOTICE · 来源、署名与许可

本仓库是**个人学习项目**，不是程序员鱼皮官方仓库，也不代表原作者观点。

## 原始教程与内容

- **作品**：程序员鱼皮《Vibe Coding 零基础入门教程》（AI 知识库 / ai-guide）
- **上游仓库**：<https://github.com/liyupi/ai-guide>
- **在线阅读**：<https://ai.codefather.cn/vibe>
- **本仓库快照**：`ai-guide-main/`，取自上游 `main` 分支 2026-12-25 的快照；原文未作改动。
- **内容许可**：Markdown 文档及配图采用 **CC BY-NC-SA 4.0**（署名—非商业性使用—相同方式共享 4.0 国际）。许可全文见根目录 [LICENSE](<LICENSE>) 与 [ai-guide-main/LICENSE](<ai-guide-main/LICENSE>)；上游站点的构建代码（`.vuepress/`、`package.json`）采用 MIT，见 [ai-guide-main/LICENSE-CODE](<ai-guide-main/LICENSE-CODE>)。
- **商业使用**：原始教程内容版权归 **程序员鱼皮（liyupi）** 所有，作者保留全部商业权利；如需商业授权（企业内训、付费课程、出版发行、平台转载等），请通过原文仓库 README 中的联系方式联系原作者。本仓库不提供任何商业授权，也**不应被用于商业用途**。

## 本仓库新增内容

以下内容由本仓库维护者整理、编写，作为原教程的学习衍生与汇编：

- 84 天 / 12 周学习计划（`plan/`、`每日计划/`、`今日计划.md`）
- 13 篇个人知识库笔记（`knowledge-base/`）
- 本地学习看板（`dashboard/`）与脚本（`tools/`）
- 知识容器：概念图谱、卡片、分类归档（`知识容器/`、`data/knowledge.json`、`tools/knowledge.py`、`tools/knowledge_seeds.py`）
- 学习教练 SOP、AI 辅导流程、归档与更新文档

新增的知识内容（笔记、计划、概念卡等）同样按 **CC BY-NC-SA 4.0** 提供，以与上游内容保持一致的共享方式。`tools/`、`dashboard/` 中的自写代码按 MIT 提供（见 [LICENSE-CODE](<LICENSE-CODE>)），但其中所依托的原文与概念内容仍受上述许可约束。

知识容器中的部分卡片包含 AI 辅助整理的内容（导出文件里会标记「AI 提炼」）；AI 生成内容可能有误，请以原文、官方文档和实际验证为准。

## 第三方资源

- 教程中引用的图片、链接、工具和服务归各自权利人所有；本仓库不包含其商业授权。
- 配套视频课《小白都能学的 AI 编程实战》是作者独立提供的付费课程，本仓库仅提供链接，不包含课程内容，也不构成购买建议。

## 数据与隐私

- 仓库以**初始干净状态**公开：初始 `data/progress.json` 为空；知识容器包含内置示例概念与示例「我的理解」。
- `data/ai_config.json`（可能包含 API Key）与 `data/knowledge.backup-*.json` 已通过 `.gitignore` 排除，**不会提交**。如需配置 AI，请复制 `data/ai_config.example.json` 为 `data/ai_config.json` 后填写。
- 开始记录个人学习后，如果不想公开自己的打卡、笔记、费曼回答和知识容器修改，请按 `.gitignore` 中的提示取消跟踪 `data/progress.json`、`dashboard/data.js`、`学习记录/我的学习笔记.md`，并视情况处理 `data/knowledge.json` 与 `知识容器/`。
- 爬虫与搜索引擎：GitHub 公开仓库无法用 `robots.txt` / `noindex` 可靠阻止收录；仓库已加入 `robots.txt`、页面 `noindex` 与 `X-Robots-Tag` 作为自建站点/Pages 部署时的补充，但无法覆盖 GitHub 仓库页本身。需要不被爬取时，请将仓库设为 Private 或仅本地使用。

## 引用

如果你在文章、课程或项目中引用本仓库，请注明：

> 学习路线与知识内容来源：程序员鱼皮《Vibe Coding 零基础入门教程》，<https://github.com/liyupi/ai-guide>；个人学习计划与看板改编自 <https://github.com/xiaoyi478/ai-study-desk>。
