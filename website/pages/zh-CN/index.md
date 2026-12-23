---
layout: home
title: 从零理解 AI Agent
description: 不依赖 Agent 框架，用 Python 从对话 API 一步步搭出 Tool、Agent Loop、MCP、Skill、上下文管理、Sub-agent 和编码 Agent。
hero:
  name: 从 Chat 到 Agent
  text: 用最小实现看懂 AI Agent
  tagline: 不借助 Agent 框架。沿着 v1.1 到 v9，一步一步把模型对话、工具调用、Agent Loop、MCP、Skill、上下文管理、Sub-agent 和编码 Agent 搭出来。
  image:
    src: /agent-learning-path.svg
    alt: 从 Chat API 到 Coding Agent 的学习路线图
  actions:
    - theme: brand
      text: 开始学习
      link: /zh-CN/00-overview
    - theme: alt
      text: 查看第一章
      link: /zh-CN/01-api-basics
features:
  - icon: 🧩
    title: 每一版只增加一个能力
    details: 从单次 API 调用开始，逐步加入记忆、工具、循环、MCP、Skill、上下文管理和任务委派。
  - icon: 🔍
    title: 把抽象机制拆开看
    details: 通过 system prompt、消息历史、Python 代码和循环控制理解 Agent 的实际运行方式。
  - icon: 🐍
    title: 适合边读边跑
    details: 每一章都对应可运行的 Python 代码，适合有基础语法经验的学习者按版本递进实践。
---

<script setup>
import { onMounted } from 'vue'
onMounted(() => localStorage.setItem('from-chat-to-agent-locale', 'zh-CN'))
</script>

## 学习路线

主线从 **v1.1 → v4**，先掌握对话 API、记忆、工具调用和 Agent Loop。随后继续 **v5 → v9**，学习 MCP、Skill、上下文管理、Sub-agent 与最小编码 Agent。

[先看项目总览 →](/zh-CN/00-overview)
