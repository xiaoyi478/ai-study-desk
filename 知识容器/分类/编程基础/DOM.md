---
title: "DOM"
category: "编程基础"
mastery: 0
mastery_label: "新学"
source: "内置词条"
auto: true
ai_filled: false
created: "2026-12-25T13:25:43"
updated: "2026-12-25T13:25:43"
aliases: ["DOM", "文档对象模型", "Document Object Model"]
links: []
---

# DOM

> 分类：编程基础 ｜ 掌握度：新学 ｜ 来源：内置词条 ｜ 自动衍生

## 一句话理解

浏览器把 HTML 解析成的一棵可编程的“节点树”；JavaScript 通过它来读取和修改页面。

## 关键要点

- 每个 HTML 元素都是 DOM 树上的一个节点。
- 常用操作：getElementById 查找、改 textContent/innerHTML、改 style/classList。
- 框架（如 React）本质上也在这棵树上做事情，只是用更可控的方式。

## 生活类比

像给 HTML 页面配了一张可编辑的“结构地图”，JS 拿着地图改房间。

## 例子

document.getElementById('out').textContent = '你点了按钮' 就是在改 DOM 节点内容。

## 常见误区

以为改 HTML 文件就能实时改页面：运行时改的是 DOM，刷新后会回到源文件。

## 自测

1. **Q：** DOM 是什么？

   **A：** 浏览器把 HTML 解析成的节点树，JavaScript 可读取和修改它。

## 关联概念

- **相关**：[[前端]]
- **相关**：[[HTML]]
- **相关**：[[JavaScript]]

## 配套章节

- [07-编程基础与技术栈](<../../../knowledge-base/07-编程基础与技术栈.md>)

---

> 此文件由「AI 学习台 · 知识容器」自动归档，每次在看板里更新都会同步写入；直接改本文件会在下次同步时被覆盖。
