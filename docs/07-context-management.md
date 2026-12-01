# 第七章：上下文管理

## 本章目标

- [ ] 理解为什么对话历史不能无限增长
- [ ] 掌握两种压缩方式：截断和摘要
- [ ] 理解什么时候触发压缩、压缩哪些消息
- [ ] 理解 Agent 的"记忆"在代码层面是什么

---

## 0. 先记住：为什么要有 v8？

v2 里我们得出过一个结论：

**模型本身是无状态的，所有"记忆"都来自你每次请求时主动带上完整的消息历史。**

这个做法有一个前提：历史不能太长。每个模型都有**上下文窗口**（context window）上限，一次请求的输入加输出不能超过它。而 Agent 的历史比普通聊天增长得快得多——每调用一次工具，历史里就多两条消息，其中工具结果（网页正文、文件内容）往往是最长的。

v4~v7 能正常运行，是因为两个原因：

- `AgentLoop.run()` 每次都从空历史开始，任务一结束历史就丢了
- v5 的 `fetch_webpage` 把网页截断到 8000 字符，单条工具结果不会太长

但如果你想要一个**能连续对话的 Agent**，让它在第 10 轮还记得第 1 轮说过的话，历史就一定会越来越长，迟早超出上限。即使没超出上限，输入越长，每次请求也越慢、越贵。

所以 v8 只新增一项能力：

**历史快超出预算时，把旧消息压缩掉，同时尽量保住重要信息。**

---

## 1. 两种压缩方式：截断和摘要

### 截断：直接丢掉最早的消息

最简单的做法是只保留最近的一段对话（按消息条数或按 token 数），更早的直接删除。这种做法在业界叫**滑动窗口**（sliding window）。

- 优点：实现简单，不需要额外请求模型
- 缺点：丢掉的信息就彻底没了。用户在第 1 轮说"我叫小明"，截断之后模型就不知道了

### 摘要：让模型把旧消息总结成一段话

另一种做法是**单独请求一次模型**，让它把旧消息总结成一段摘要，然后用摘要代替原始消息。业界叫**滚动摘要**（rolling summarization），也常被归入**上下文压缩**（context compaction）这一类做法。

- 优点：关键信息（用户偏好、已确认的结论、未完成的事项）能保留下来
- 缺点：多一次模型请求，而且这次请求要把被压缩的旧历史完整再发一遍；摘要可能遗漏细节

两种方式的对比：

| | 截断 | 摘要 |
|------|------|------|
| 额外请求 | 无 | 每次压缩请求一次模型 |
| 旧信息 | 全部丢失 | 保留要点，丢失细节 |
| 适用场景 | 只关心最近几轮的对话 | 需要记住早期信息的长对话 |

v8 两种都实现了，默认用摘要，可以通过命令行参数切换成截断来对比效果。

---

## 2. 压缩后的消息结构

压缩前，发给模型的消息是这样的：

```mermaid
graph LR
    S[system<br/>基础提示 + 工具描述] --> M1[旧消息 1] --> M2[旧消息 2] --> M3[...] --> R1[最近消息 1] --> R2[最近消息 2]

    style S fill:#fef9c3
    style M1 fill:#fee2e2
    style M2 fill:#fee2e2
    style M3 fill:#fee2e2
    style R1 fill:#dcfce7
    style R2 fill:#dcfce7
```

压缩后，旧消息（红色）被删除，它们的摘要追加到 system 消息末尾，最近的消息（绿色）原样保留：

```mermaid
graph LR
    S[system<br/>基础提示 + 工具描述<br/>+ 旧对话摘要] --> R1[最近消息 1] --> R2[最近消息 2]

    style S fill:#fef9c3
    style R1 fill:#dcfce7
    style R2 fill:#dcfce7
```

这里能看清楚一件事：

**在本项目的做法里，"长期记忆"就是把旧信息整理成一段文本，再放回 prompt 里。**

和 v7 的 Skill 一样，它最终是 system prompt 里的一段文字。

业界还有另一类做法叫**检索式记忆**：历史存在外部（文件、数据库、向量库），每次只取回和当前问题相关的那几段放进 prompt。由检索决定取哪一段，但最终去向仍然是 prompt。

### 为什么摘要放在 system 消息的末尾？

- 放在 system 消息里，模型会把它当作背景信息，而不是用户刚说的话
- 放在末尾，前面的"基础提示 + 工具描述"保持不变。缓存的判断依据是"请求开头的部分和上次是否相同"（见 [附录：为什么缓存命中这么便宜？](appendix/prompt-caching.md)），所以基础提示和工具描述这部分仍然可以命中，每次压缩只会让摘要之后的部分失效

---

## 3. 什么时候压缩、压缩哪些消息

### 触发条件：用 API 返回的 token 用量判断

v1 里我们打印过 `response.usage`，API 每次都会返回这次请求用了多少 token：

- `prompt_tokens`：输入（整个消息列表）的 token 数
- `total_tokens`：输入加输出的 token 数

上一次请求的 `total_tokens` 大致等于"system 消息 + 当时的历史 + 模型这次的回复"。因为模型的回复已经追加进历史，拿它当"当前历史大小"来用，误差只来自之后新增的内容（主要是工具结果）。v8 在每次发请求前检查它：

```python
if self.last_total_tokens > self.context_budget:
    self._compress()
```

这样不用自己写分词器去数 token。要注意它是"上一次请求"的数字，不是"下一次请求"的：检查之后、发请求之前，历史还可能变长。

`context_budget`（上下文预算）是我们自己定的阈值，要**明显小于**模型的上下文上限。原因是：上一次请求之后，历史里可能又加入了一条工具结果，这部分还没被计数；而且还要给模型的回复留出空间。

### 压缩范围：保留最近几条，压缩其余的

`keep_recent` 参数决定至少保留最近几条消息。演示里设为 4，正好是一次带工具调用的完整问答：

1. 用户提问
2. 模型请求工具
3. 工具执行结果
4. 模型回答

还有一个细节：切分点必须落在**用户提问**上。一次提问往往对应好几条消息（提问、工具调用、工具结果、回答），如果从中间切开，保留区的第一条可能是一条没有提问的回复，也可能是一条找不到对应调用的工具结果。

所以 v8 在每次 `run()` 时记下这次提问在历史中的位置，压缩时从某一次提问开始保留：

```python
def _split_point(self) -> int:
    for start in self.turn_starts:
        if len(self.history) - start <= self.keep_recent:
            return start
    return self.turn_starts[-1] if self.turn_starts else 0
```

`self.turn_starts` 保存每次用户提问在 `history` 中的下标。压缩之后，被删掉的消息不再出现在历史里，这些下标要同步减去被删除的长度。

---

## 4. v8 代码讲解

| 文件 | 职责 |
|------|------|
| `code/v8_context_management.py` | 定义 `ContextManagedAgentLoop` 类，并用"读取本项目文档"的多轮对话演示压缩效果 |

运行方式：

```bash
python code/v8_context_management.py            # 摘要压缩（默认）
python code/v8_context_management.py truncate   # 截断，用来对比
```

### 和 v4 相比改了什么

`ContextManagedAgentLoop` 继承 v4 的 `AgentLoop`，复用了初始化、客户端和工具描述。工具执行那几行是从 v4 照抄过来的——v4 把它们直接写在 `run()` 里，没有拆成单独的方法，子类没法直接复用。改动集中在三处：

| | v4 `AgentLoop` | v8 `ContextManagedAgentLoop` |
|------|------|------|
| 对话历史 | `run()` 内的局部变量，每次从空开始 | `self.history`，跨多次 `run()` 保留 |
| system prompt | 基础提示 + 工具描述 | 基础提示 + 工具描述 + 旧对话摘要 |
| 每次请求前 | 直接发送 | 先检查 token 用量，超出预算就压缩 |

和 v7 一样，这里重写了整个 `run()`，因为 v4 的消息列表是 `run()` 内部的局部变量，子类没法在循环中途修改它。

### run()：历史保留在实例上

```python
def run(self, user_message: str) -> str:
    self.history.append({"role": "user", "content": user_message})

    for iteration in range(self.max_iterations):
        # 新增：发请求前检查历史是否超出预算
        if self.last_total_tokens > self.context_budget:
            self._compress()

        messages = [{"role": "system", "content": self._build_system_prompt()}] + self.history
        response = self.client.chat.completions.create(...)

        # 新增：记录这次请求的 token 用量
        self.last_total_tokens = response.usage.total_tokens
        ...
```

system 消息不存进 `self.history`，而是每次请求时用 `_build_system_prompt()` 重新拼。这样压缩后摘要变了，下一次请求自然就带上新摘要。

### _compress() 和 _summarize()：压缩旧消息

```python
def _compress(self):
    split = self._split_point()
    if split == 0:
        return  # 没有可压缩的旧消息

    old_messages = self.history[:split]
    self.history = self.history[split:]
    self.turn_starts = [start - split for start in self.turn_starts if start >= split]

    if self.strategy == "summarize":
        self.summary = self._summarize(old_messages)

    self.last_total_tokens = 0
```

`_summarize()` 把旧消息拼成一段对话记录，连同**之前的摘要**一起发给模型，要求它输出一份新摘要。这样多次压缩时，摘要是不断合并更新的，而不是每次覆盖掉上一次的内容。

摘要用的 system prompt（`SUMMARY_PROMPT`）明确列出了必须保留的内容：用户的身份和偏好、已确认的事实、工具结果的结论、未完成的事项。摘要的质量取决于这段提示，你可以按自己的场景调整。

---

## 5. 运行演示：对比两种策略

演示脚本模拟了 5 轮对话，Agent 用 `read_doc` 工具读取本项目的文档：

1. "我叫小明……请尽量用表格总结。"
2. 读 `01-api-basics.md`
3. 读 `02-function-calling.md`
4. 读 `03-agent-loop.md`
5. "我叫什么名字？我希望你用什么格式回答？我们前面读过哪几篇文档？"

为了让压缩尽快发生，演示把 `context_budget` 设成了 3000。真实场景里，模型的上下文窗口通常是十几万到上百万 token（如 128K、200K、1M），预算会按上限留出余量后再定。每读一篇文档，历史就会增加几千 token，读到第二、三篇时就会触发压缩，第 1 轮的消息会被压缩掉。

看最后一轮的回答：

- **摘要模式**：模型能答出"小明"、"表格"和读过的文档，因为这些信息在摘要里
- **截断模式**：模型不知道用户叫什么，也不知道要用表格，因为第 1 轮的消息已经被丢掉了

运行时加了 `verbose=True`，你能看到每次请求的输入 token 数、什么时候触发了压缩，以及生成的摘要内容。

> 不同模型的分词方式不同，同样的文字算出的 token 数不一样，所以压缩发生在第几轮可能和上面描述的略有差别。

---

## 6. 和业界做法的关系

本项目的实现是教学用的最小版本，但思路和实际产品是一致的：

- **编码 Agent 的上下文压缩**：Claude Code 的 `/compact` 命令，以及上下文快满时默认开启的自动压缩，做的就是"把之前的对话总结成摘要，用摘要继续对话"。压缩时 system prompt 一侧的内容（如 CLAUDE.md、Skill 描述）会重新注入，对话历史一侧被替换成摘要，和本章的结构是一致的
- **单条内容过长**：v5 在工具内部截断网页正文，和 v8 是互补的——v5 控制单条消息的长度，v8 控制整个历史的长度
- **跨会话的长期记忆**：如果把摘要写进文件，下次启动时再读出来放进 system prompt，Agent 就能"记住"上一次会话的内容。机制和本章相同，只是摘要的存放位置从内存换成了文件

---

## 7. 常见问题

**Q: 为什么不直接用模型的上下文上限作为预算？**
A: 两个原因。一是检查时用的是上一次请求的 token 数，之后新加的工具结果还没被计算；二是要给模型的回复留空间。另外，就算没超上限，输入越长请求也越慢、越贵，所以预算通常设得比上限小很多。

**Q: 摘要会不会丢信息？**
A: 会。摘要只保留要点，原文细节（比如工具返回的完整内容）会丢失。如果后面需要原文，模型可以再调用一次工具重新获取。这是用信息完整性换上下文空间。

**Q: 如果最近几条消息本身就超出预算怎么办？**
A: v8 处理不了这种情况，因为最近的消息会被原样保留。这时要从源头控制单条消息的长度，比如 v5 和 v8 的工具都会截断过长的内容。

**Q: 压缩会影响缓存吗？**
A: 会。压缩后摘要变了、旧消息删除了，这一次请求的缓存会部分失效。但压缩之后历史稳定下来，后续请求又能继续命中缓存。

这一点和 v7 激活 Skill 相似：都改变了发出去的 system 消息。区别在于位置——v8 把摘要追加在工具描述**之后**，前面的部分不受影响；v7 把 Skill 指令插在工具描述**之前**，它后面的工具描述也要重新计算。见 [附录：为什么缓存命中这么便宜？](appendix/prompt-caching.md)。

---

## 8. 下一步

到这里，项目已经手写实现了 Agent 的几个核心机制：

| 版本 | 核心概念 | 本质 |
|------|----------|------|
| v3 | Function Calling | 模型输出约定格式的文本，程序解析并执行 |
| v4 | Agent 循环 | 只要模型还在请求工具，就继续循环 |
| v6 | MCP | 用统一协议从外部进程获取工具 |
| v7 | Skill | 按需注入 system prompt 的一段指令 |
| v8 | 上下文管理 | 把旧历史压缩成摘要，放回 system prompt |

如果还想继续深入，可以看 [附录](../README.md#扩展阅读)，或者回到 [项目总览](00-overview.md) 检查自己是否理解了整条演进路线。
