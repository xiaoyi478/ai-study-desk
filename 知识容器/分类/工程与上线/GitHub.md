---
title: "GitHub"
category: "工程与上线"
mastery: 0
mastery_label: "新学"
source: "内置词条"
auto: true
ai_filled: false
created: "2026-12-25T13:25:43"
updated: "2026-12-25T13:25:43"
aliases: ["GitHub"]
links: []
---

# GitHub

> 分类：工程与上线 ｜ 掌握度：新学 ｜ 来源：内置词条 ｜ 自动衍生

## 一句话理解

托管 Git 仓库的网站：备份代码、协作开发、查看历史，还常用来触发自动部署。

## 关键要点

- git push 把本地提交推上去，代码就有了远端备份。
- 可以通过 Issues 管任务、Pull Request 做代码审查，Actions 做自动检查/部署。
- 把私有密钥写进仓库是高风险错误；用 .gitignore 和 Settings → Secrets 管理。

## 生活类比

像代码的云端保险箱 + 项目部公告板。

## 例子

本地写完一个功能 → git push 到 GitHub → 触发 Vercel 自动部署。

## 常见误区

把 .env、node_modules、数据库备份提交上去：要么泄露密钥，要么把仓库撑爆。

## 自测

1. **Q：** GitHub 是什么，和 Git 有什么区别？

   **A：** GitHub 是托管 Git 仓库的网站；Git 是本地版本控制工具。

## 关联概念

- **相关**：[[Git]]
- **相关**：[[部署上线]]
- **相关**：[[Vercel]]

---

> 此文件由「AI 学习台 · 知识容器」自动归档，每次在看板里更新都会同步写入；直接改本文件会在下次同步时被覆盖。
