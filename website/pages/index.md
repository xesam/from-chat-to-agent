---
layout: page
title: From Chat to Agent
description: 从零理解 AI Agent / Build an AI Agent from scratch
head:
  - - meta
    - name: robots
      content: index,follow
---

<script setup>
import { onMounted } from 'vue'

onMounted(() => {
  const stored = localStorage.getItem('from-chat-to-agent-locale')
  if (stored === 'zh-CN' || stored === 'en') {
    window.location.replace(`./${stored}/`)
    return
  }

  const languages = navigator.languages?.length ? navigator.languages : [navigator.language]
  const prefersChinese = languages.some((language) => language.toLowerCase().startsWith('zh'))
  window.location.replace(prefersChinese ? './zh-CN/' : './en/')
})
</script>

<div class="language-gateway">
  <h1>From Chat to Agent</h1>
  <p>正在根据浏览器语言打开教程。Your language is detected automatically.</p>
  <p><a href="./zh-CN/">简体中文</a> · <a href="./en/">English</a></p>
</div>
