# 附录 B：为什么缓存命中这么便宜？

简体中文 | [English](../../en/appendix/prompt-caching.md)

调用模型 API 时，每次请求都要把完整的输入发给模型——system prompt、消息历史、当前问题全部打包发过去。输入越长，费用越高，首次回复也越慢。

**缓存命中**（cache hit）解决的就是这个问题：如果这次请求的开头和上次完全一样，那段就不用重新计算，直接复用。命中缓存的部分按大幅折扣计费，通常只有正常价格的十分之一左右。

---

## 1. 用 v3 的 Agent Loop 来理解

假设用户在 v3 里问："今天是几月几号？今天是今年第几天？"

这个任务需要两次工具调用。我们来看三轮请求发生了什么：

```mermaid
sequenceDiagram
    participant P as Python 程序
    participant API as 模型 API
    participant Cache as 缓存

    Note over P,Cache: 第 1 轮：发出第一次请求

    P->>API: [system: 工具描述] + [user: 今天是几月几号？今天是第几天？]
    Note over Cache: 首次请求，无缓存<br/>把 [system: 工具描述] 存入缓存
    API-->>P: 调用 get_current_time

    Note over P,Cache: 第 2 轮：带上工具结果继续

    P->>API: [system: 工具描述] + [user: 今天是几月几号？...] + [assistant: 调用工具] + [tool: 今天是2024-09-18]
    Note over Cache: 开头的 [system: 工具描述] 和上次一样<br/>✓ 缓存命中，这部分打折计费
    API-->>P: 调用 get_day_of_year

    Note over P,Cache: 第 3 轮：带上第二个工具结果

    P->>API: [system: 工具描述] + [user: ...] + [assistant: 调工具1] + [tool: 日期] + [assistant: 调工具2] + [tool: 第262天]
    Note over Cache: 开头仍然是同一段 [system: 工具描述]<br/>✓ 缓存再次命中
    API-->>P: 今天是9月18日，今年第262天
```

第 2、3 轮都命中缓存，原因只有一个：**system prompt 没变**。工具描述从第 1 轮到第 3 轮完全一致，所以每次请求的开头都一样。

---

## 2. Skill 激活如何打破缓存

在 v6 里，如果用户在第 2 轮说"激活 web_summarizer"，情况就不同了：

```mermaid
sequenceDiagram
    participant P as SkillEnabledAgentLoop
    participant API as 模型 API
    participant Cache as 缓存

    Note over P,Cache: 第 1 轮：普通请求

    P->>API: [system: 工具描述] + [user: 帮我总结 example.com]
    Note over Cache: 存入缓存：[system: 工具描述]
    API-->>P: 调用 activate_skill("web_summarizer")

    Note over P,Cache: Skill 激活 → messages[0] 被重建！

    P->>API: [system: 工具描述 + web_summarizer指令] + [user: 帮我总结...] + [assistant: 激活Skill] + [tool: 激活成功]
    Note over Cache: 开头变成了新的 system prompt<br/>✗ 缓存未命中，按正常价格计算<br/>同时把新 system prompt 存入新缓存
    API-->>P: 调用 fetch_webpage

    Note over P,Cache: 第 3 轮：继续执行

    P->>API: [system: 工具描述 + web_summarizer指令] + [user: ...] + ... + [tool: 网页内容]
    Note over Cache: 开头是新缓存的 system prompt<br/>✓ 命中新缓存，打折计费
    API-->>P: 按 web_summarizer 格式输出摘要
```

第 2 轮缓存未命中，因为 `activate_skill` 触发了 `_build_system_prompt()`，`messages[0]` 被重写了，开头不再和第 1 轮一样。

但未命中只发生在激活的那一轮。新的 system prompt 生成之后，API 会把它存入缓存。从第 3 轮起，只要不再激活新的 Skill，system prompt 就保持不变，后续每一轮都会命中新缓存——第 4 轮、第 5 轮、乃至整个对话剩下的部分，都打折计费。

所以激活 Skill 的代价是"一次未命中"，不是"永久变贵"。

把整段对话的命中情况连起来看，就是这样：

```mermaid
graph LR
    R1["第1轮<br/>— 建立缓存<br/>（首次请求，<br/>无缓存可命中）"] --> R2["第2轮<br/>✗ 未命中<br/>（激活Skill<br/>重建system）"]
    R2 --> R3["第3轮<br/>✓ 命中<br/>（新缓存）"]
    R3 --> R4["第4轮<br/>✓ 命中<br/>（新缓存）"]
    R4 --> R5["第5轮…<br/>✓ 命中<br/>（新缓存）"]

    style R1 fill:#fef9c3,stroke:#ca8a04
    style R2 fill:#fee2e2,stroke:#ef4444
    style R3 fill:#dcfce7,stroke:#22c55e
    style R4 fill:#dcfce7,stroke:#22c55e
    style R5 fill:#dcfce7,stroke:#22c55e
```

第 1 轮是首次请求，没有缓存可命中，但 API 会把这次的 system prompt 存下来。第 2 轮激活 Skill、重建 system prompt，缓存未命中（红），同时把新的 system prompt 存入新缓存。从第 3 轮起，system prompt 稳定下来，后续每一轮都命中新缓存（绿）。整段对话里只有激活的那一轮是红的。

---

## 3. 稳定在前，动态置后

缓存从头开始匹配，**越靠前的内容越需要保持稳定**。

好的排列顺序（v6 的 `_build_system_prompt()` 已经按这个顺序拼接）：

```
[工具描述]         ← 整个会话基本不变
[激活的 Skill 指令] ← 激活后保持不动
[消息历史]         ← 随对话增长，但旧的部分不变
[当前问题]         ← 每轮都变，放最后
```

最常见的错误是把会变的内容混进 system prompt：

```
❌ 每次都把当前时间、用户 ID 写进 system prompt
   → 每次请求的开头都不一样，永远无法命中缓存

✓  system prompt 只放工具描述和 Skill 指令
   user 消息里写："当前时间是 2024-09-18，请帮我……"
```

动态内容放进用户消息，system prompt 保持稳定。

---

## 4. 触发缓存的条件（备查）

1. **前缀 token 数超过最小阈值**：不同厂商要求不同，通常是 1024 或 2048 个 token，不满足不会创建缓存
2. **前缀内容完全一致**：哪怕多一个空格，缓存就不命中
3. **在缓存有效期内**：默认 5 分钟，超时失效

想知道有没有命中，可以查看响应里的 token 使用明细——部分厂商会返回 `cache_read_input_tokens` 字段，不为零就表示命中了。
