---
title: ".env 环境变量文件"
category: "工程与上线"
mastery: 0
mastery_label: "新学"
source: "内置词条"
auto: true
ai_filled: false
created: "2026-12-25T13:10:21"
updated: "2026-12-25T13:10:21"
aliases: [".env", "环境变量文件", "env文件", ".env文件"]
links: []
---

# .env 环境变量文件

> 分类：工程与上线 ｜ 掌握度：新学 ｜ 来源：内置词条 ｜ 自动衍生

## 一句话理解

存放本地环境变量的文件，用来放 API Key、数据库地址等“不能写进代码”的配置。

## 关键要点

- 代码里用 process.env.XXX（或 import.meta.env）读取，值放在 .env。
- .env 不应提交到 Git；通常提交一份 .env.example 说明需要哪些变量。
- 不同环境（本地/线上）用不同的值，代码不改，只换配置。

## 生活类比

像家里的水电总闸：每户接自己的线，不在墙上写死。

## 例子

.env 里写 DEEPSEEK_API_KEY=sk-xxx，代码里读 process.env.DEEPSEEK_API_KEY。

## 常见误区

把 .env 上传到 GitHub，密钥立刻泄露；一定要把它写进 .gitignore。

## 自测

1. **Q：** 为什么 .env 不能提交到 Git？

   **A：** 里面通常有 API Key、数据库密码等敏感信息，提交会泄露。

2. **Q：** 项目里一般用哪个文件说明需要哪些环境变量？

   **A：** .env.example（只写变量名和示例值）。

## 关联概念

- **属于**：[[项目结构]]
- **相关**：[[配置文件]]
- **前置**：[[环境变量]]

## 配套章节

- [08-项目实战与上线](<../../../knowledge-base/08-项目实战与上线.md>)

---

> 此文件由「AI 学习台 · 知识容器」自动归档，每次在看板里更新都会同步写入；直接改本文件会在下次同步时被覆盖。
