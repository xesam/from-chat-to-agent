# 第八章：Sub-agent

简体中文 | [English](../en/08-sub-agent.md)

## 本章目标

- [ ] 理解子 Agent 在代码层面是什么
- [ ] 理解主 Agent 和子 Agent 的上下文为什么是隔离的
- [ ] 理解委派任务时，任务描述为什么要写完整
- [ ] 理解子 Agent 和上下文压缩是两种互补的上下文控制方法

---

## 0. 为什么要有 v8？

v7 解决的是"历史变长之后怎么办"：超出预算时把旧对话压缩成摘要。

但有一类任务，中间过程本来就很长，而我们真正需要的只是最后的结论。比如"对比第 2、3、7 章分别解决了什么问题"：要读三篇文档，每篇几千字，最后的答案只需要一张小表格。

如果让主 Agent 自己读，这三篇原文全都会进入它的消息历史。后面每一次请求都要带着它们，很快就会触发 v7 的压缩。

换个思路：**让另一个 Agent 去读，读完只把结论交回来。** 原文留在那个 Agent 的历史里，不进入主 Agent 的历史。

这就是 v8 只新增的一项能力：

**把一个 Agent 包装成另一个 Agent 的工具。**

---

## 1. 子 Agent 是什么

先说结论：**子 Agent 就是另一个 `AgentLoop` 实例，被包装成了一个工具函数。**

回忆一下 v2 和 v3：工具就是一个 Python 函数，接收参数，返回一段文本。至于函数里面做了什么，模型不知道也不关心。

那么函数里面完全可以再运行一个 Agent：

```python
def delegate_research(task: str) -> str:
    sub_agent = AgentLoop(tools=doc_tools, functions=..., system_prompt=SUB_AGENT_PROMPT)
    return sub_agent.run(task)   # 只把最终回答交回去
```

在主 Agent 看来，`delegate_research` 和 v2 的 `get_current_time` 没有区别：调用一个工具，拿回一段文本。区别只在工具内部：`get_current_time` 读一下系统时间，`delegate_research` 运行了一整个 Agent 循环。

所以"多 Agent"并不需要新机制，用的还是第 2 章的工具调用和第 3 章的 Agent 循环。

---

## 2. 上下文隔离：主 Agent 只看到结论

两个 Agent 各有自己的 `messages` 列表，互相看不到对方的内容：

```mermaid
sequenceDiagram
    participant U as 用户
    participant M as 主 Agent
    participant S as 子 Agent
    participant D as read_doc 工具

    U->>M: 第 2、3、7 章分别解决了什么问题？
    M->>S: delegate_research(task="读第 2、3、7 章，总结各自解决的问题")
    Note over S: 子 Agent 从空历史开始
    S->>D: read_doc("02-function-calling.md")
    D-->>S: 约 3000 字符原文
    S->>D: read_doc("03-agent-loop.md")
    D-->>S: 约 3000 字符原文
    S->>D: read_doc("07-context-management.md")
    D-->>S: 约 3000 字符原文
    Note over S: 三篇原文只在子 Agent 的历史里
    S-->>M: 几百字的结论
    Note over M: 主 Agent 的历史里只有<br/>任务描述 + 结论
    M-->>U: 对比表格
```

主 Agent 的消息历史里只多了两条：一条是它发出的工具调用（任务描述），一条是工具结果（子 Agent 的结论）。

子 Agent 的 `AgentLoop` 实例在 `delegate_research` 返回后就不再使用，它的历史也随之丢弃。

---

## 3. 任务描述要写完整

隔离是双向的：子 Agent 也看不到主 Agent 的对话。

假设用户先说了"我只关心每章的核心问题，别讲实现细节"，然后问"第 2、3、7 章分别解决了什么问题？"。如果主 Agent 委派时只写"读第 2、3、7 章"，子 Agent 并不知道"别讲实现细节"这个要求。

所以子 Agent 能拿到的全部信息，就是：

- 它自己的 system prompt
- 主 Agent 交给它的任务描述
- 它自己调用工具读到的内容

v8 在两个地方提醒了这一点：

- 主 Agent 的 system prompt：`子 Agent 看不到我们的对话，所以交给它的任务描述要完整`
- `task` 参数的描述：`交给子 Agent 的完整任务描述，写清楚要查什么、需要什么结论`

反过来也一样：子 Agent 的 system prompt 告诉它"主 Agent 只能看到你的最终回答"，所以结论要直接写出来，不能写"如上文所述"。

---

## 4. v8 代码讲解

| 文件 | 职责 |
|------|------|
| `code/v8_sub_agent.py` | 定义子 Agent 工具 `delegate_research`，并用一个只能委派、不能读文档的主 Agent 演示 |

运行方式：

```bash
python code/v8_sub_agent.py
```

v8 没有新的类，直接用 v3 的 `AgentLoop` 创建两个 Agent。读文档的工具 `list_docs`、`read_doc` 和它们的描述 `tools` 直接从 v7 导入复用。

### delegate_research()：把子 Agent 包装成工具

```python
def delegate_research(task: str) -> str:
    chars_read = 0

    def read_doc_and_count(filename: str) -> str:
        nonlocal chars_read
        content = read_doc(filename)
        chars_read += len(content)
        return content

    sub_agent = AgentLoop(
        tools=doc_tools,
        functions={"list_docs": list_docs, "read_doc": read_doc_and_count},
        system_prompt=SUB_AGENT_PROMPT
    )
    result = sub_agent.run(task)
    print(f"完成：读取原文 {chars_read} 字符，交回主 Agent {len(result)} 字符")
    return result
```

有三点值得注意：

- **每次委派都新建一个子 Agent**。它从空历史开始，上一次委派读过什么，这一次完全不知道。
- **`read_doc_and_count` 只是在 `read_doc` 外面加了一个计数**，用来在演示中打印"读了多少、交回多少"。它不是子 Agent 机制的一部分，去掉它，`functions` 里直接放 `read_doc` 也能正常运行。
- **子 Agent 的工具和主 Agent 不同**。子 Agent 能读文档，主 Agent 只有 `delegate_research` 一个工具。限制每个 Agent 能用哪些工具，也是分工的一部分。

### 主 Agent：只能委派

```python
main_agent = AgentLoop(
    tools=tools,                 # 只有 delegate_research
    functions=FUNCTIONS,
    system_prompt=MAIN_AGENT_PROMPT,
    verbose=True
)
```

主 Agent 没有 `read_doc`，想查文档只能委派。这是为了让演示的效果更清楚。实际使用时，主 Agent 可以同时拥有普通工具和委派工具，由模型自己决定是直接做，还是交给子 Agent。

---

## 5. 运行演示

演示问主 Agent："第 2、3、7 章分别解决了什么问题？请用表格对比。"

实测输出（节选）：

```text
[AgentLoop] 迭代 1: 调用 delegate_research({'task': '请查找项目文档中第2章、第3章和第7章的内容，分别总结这三章解决了什么问题，并返回清晰的对比信息。'})
  [子 Agent] 收到任务：请查找项目文档中第2章、第3章和第7章的内容，...
  [子 Agent] 读取 02-function-calling.md（3022 字符）
  [子 Agent] 读取 03-agent-loop.md（3022 字符）
  [子 Agent] 读取 07-context-management.md（3022 字符）
  [子 Agent] 完成：读取原文 9066 字符，交回主 Agent 430 字符
```

子 Agent 读了 9000 多字符的原文，交回主 Agent 的只有 430 字符。主 Agent 据此给出了对比表格。

如果没有子 Agent，这 9000 多字符会全部进入主 Agent 的历史，并在之后的每一次请求中重复发送。

> 主 Agent 写的任务描述、子 Agent 返回的字数，每次运行都会不一样。

---

## 6. 和 v7 的关系：两种控制上下文的方法

| | v7 上下文压缩 | v8 子 Agent |
|------|------|------|
| 时机 | 事后：历史超出预算后再处理 | 事前：中间内容一开始就不进入主 Agent 的历史 |
| 做法 | 把旧对话总结成摘要 | 让子 Agent 完成任务，只交回结论 |
| 额外开销 | 每次压缩多一次摘要请求 | 委派和交回结论的请求 |
| 适用场景 | 长时间连续对话 | 中间过程很长、只需要结论的子任务 |

两者可以同时使用：主 Agent 用 v7 的 `ContextManagedAgentLoop` 管理自己的长对话，遇到需要大量阅读的子任务时委派给子 Agent。

---

## 7. 子 Agent 是更省还是更贵

直觉上，子 Agent 读原文的 token 一个都不少，还多了"写任务描述、写结论"的开销，总量应该更多。只看一次任务确实如此，但对话不会只有一轮。

### 对照实验

同样两轮对话，分别用两种方式运行：

- **第 1 轮**："第 2、3、7 章分别解决了什么问题？请用表格对比。"
- **第 2 轮**："根据刚才的结论，这三章里哪一章是另外两章的基础？一句话回答。"

两种方式的区别只在主 Agent 的工具：

- **主 Agent 自己读**：主 Agent 直接拥有 `read_doc` 工具
- **委派给子 Agent**：主 Agent 只有 `delegate_research` 工具

为了让历史跨轮保留，主 Agent 用的是 v7 的 `ContextManagedAgentLoop`，并把预算设得足够大，不触发压缩。每种方式跑 2 次，下表是 API 返回的输入 token。

这个实验的脚本没有放进仓库。想自己复现，可以在 v8 的基础上改三处：主 Agent 换成 `ContextManagedAgentLoop(context_budget=10**9, ...)`；"自己读"时把 `read_doc` 和 `list_docs` 给主 Agent，"委派"时只给 `delegate_research`；连续调用两次 `run()`。打开 `verbose=True` 后，主 Agent 每次请求的输入 token 会打印出来；子 Agent 用的是 v3 的 `AgentLoop`，不打印 token，要统计它的用量，可以把子 Agent 也换成 `ContextManagedAgentLoop` 并打开 `verbose`。

| | 主 Agent 自己读 | 委派给子 Agent |
|------|------|------|
| 第 1 轮输入 | 10093 ~ 11601 | 13243 ~ 13390（其中子 Agent 约 12400） |
| 第 2 轮输入 | 4935 ~ 5391 | 733 ~ 860 |
| 两轮合计输入 | 15028 ~ 16992 | 13976 ~ 14250 |

> 模型写的任务描述、读文档的次数每次都不完全一样，所以数字有波动，但两种方式之间的差距是稳定的。

从表里能看出三点：

- **第 1 轮，委派更贵**，输入多了 15% ~ 30%
- **第 2 轮，委派便宜得多**：只是追问一句话，自己读的输入约 5000，委派不到 900
- **只追问一轮，两轮合计就反过来了**

### 为什么第 2 轮差这么多

第 2 轮用户只追问了一句话，但两种方式发给模型的内容完全不同。

**主 Agent 自己读：**

```mermaid
sequenceDiagram
    participant U as 用户
    participant M as 主 Agent
    participant L as 模型
    participant D as read_doc 工具

    Note over U,D: 第 1 轮
    U->>M: 第 2、3、7 章分别解决了什么问题？
    loop 读第 2、3、7 章，共 3 次
        M->>L: 请求（每次都带上之前读到的原文）
        L-->>M: 调用 read_doc
        M->>D: read_doc(...)
        D-->>M: 约 3000 字符原文
        Note over M: 原文追加进主 Agent 的历史
    end
    M->>L: 请求（带着 3 篇原文）
    L-->>M: 对比表格
    M-->>U: 对比表格
    Note over U,D: 第 1 轮输入约 10000 token

    Note over U,D: 第 2 轮
    U->>M: 哪一章是另外两章的基础？
    rect rgb(254, 226, 226)
        M->>L: system + 第 1 轮提问 + 3 篇原文 + 第 1 轮回答 + 第 2 轮提问
        Note over M,L: 约 4900 token：3 篇原文又发了一遍
    end
    L-->>M: 第 2 章
    M-->>U: 第 2 章
```

**委派给子 Agent：**

```mermaid
sequenceDiagram
    participant U as 用户
    participant M as 主 Agent
    participant L as 模型
    participant S as 子 Agent

    Note over U,S: 第 1 轮
    U->>M: 第 2、3、7 章分别解决了什么问题？
    M->>L: 请求
    L-->>M: 调用 delegate_research
    M->>S: delegate_research(task)
    Note over S: 读 3 篇文档（过程见第 2 节）<br/>原文只留在子 Agent 的历史里
    S-->>M: 结论（约 430 字符）
    M->>L: 请求（带着结论）
    L-->>M: 对比表格
    M-->>U: 对比表格
    Note over U,S: 第 1 轮输入约 13200 token（其中子 Agent 约 12400）

    Note over U,S: 第 2 轮
    U->>M: 哪一章是另外两章的基础？
    rect rgb(220, 252, 231)
        M->>L: system + 第 1 轮提问 + 结论 + 第 1 轮回答 + 第 2 轮提问
        Note over M,L: 约 700 token：历史里没有原文
    end
    L-->>M: 第 2 章
    M-->>U: 第 2 章
```

对比两张图里有底色的那次请求：自己读的方式，3 篇原文留在主 Agent 的历史里，第 2 轮要连同第 1 轮的全部内容再发一遍；委派的方式，主 Agent 的历史里只有子 Agent 交回的结论。

### 结论

子 Agent 的成本优势来自：**中间内容只付一次费，任务结束就丢掉，不会在主对话之后的每一轮重复付费。** 所以对话越长，省得越多；只问一次就结束的任务，子 Agent 反而更贵。

另外有两个因素会缩小这个优势：

- **输出 token 更多**。委派时子 Agent 要写一份结论，主 Agent 再基于结论写一遍回答。实验中两轮合计的输出 token，委派是 1364 ~ 1639，自己读只有 384 ~ 841。多数厂商的输出 token 单价比输入高好几倍，所以按费用算，优势会比表中小一些
- **缓存会让重复发送变便宜**。自己读的方式里，重复发送的历史如果命中缓存，会按折扣计费（见 [附录：为什么缓存命中这么便宜？](appendix/prompt-caching.md)）

### 成本之外的好处

缓存能省钱，却不能把原文从上下文里拿掉。子 Agent 更重要的作用正在这里：

- **主 Agent 的上下文窗口留给真正需要的内容**。窗口越早被原文占满，就越早触发 v7 的压缩，而压缩会丢信息
- **回答质量**。输入越长，模型越容易漏掉夹在中间的信息，业界称为 "lost in the middle"。主 Agent 只看结论，干扰更少；子 Agent 只做一件事，system prompt 和工具也可以专门为它定制

---

## 8. 和业界做法的关系

本项目的实现是最小版本，但和业界做法是同一个思路：

- **Claude Code 的 subagent**：主 Agent 通过一个名为 `Agent` 的工具调用 subagent（早期版本叫 `Task`）。官方文档说明，每个 subagent 默认从一个全新的、隔离的上下文窗口开始，看不到主对话的历史；工作在 subagent 自己的上下文中完成，只把摘要交回主对话。文档列出的好处里，第一条就是保护主对话的上下文，另外还有限制工具、专用的 system prompt、改用更便宜的模型等
- **OpenAI Agents SDK**：提供两种多 Agent 模式。一种是 agents as tools（`Agent.as_tool()`）：主 Agent 把子 Agent 当工具调用，**控制权始终留在主 Agent**，这就是本章的做法。另一种是 handoffs：把对话**交接**给另一个 Agent，由它接管本轮剩下的对话，并且它能看到之前的完整对话历史。官方文档的建议是：子任务边界清楚、不需要接管和用户的对话时用 agents as tools；路由本身就是流程的一部分时用 handoffs
- **Anthropic 的多 Agent 调研系统**：Anthropic 的工程文章介绍过一个 orchestrator-worker（主管-执行者）结构：一个主 Agent 负责拆分任务，多个子 Agent 各自在独立的上下文窗口中并行调研，再把最重要的内容压缩后交回主 Agent。文章也给出了成本：普通 Agent 的 token 消耗大约是聊天的 4 倍，多 Agent 系统大约是 15 倍

本项目没有实现的部分：并行运行多个子 Agent，以及 handoff 模式。

---

## 9. 常见问题

**Q: 子 Agent 能再派生子 Agent 吗？**
A: 技术上可以：把 `delegate_research` 也放进子 Agent 的工具列表就行。但层级越深，任务描述在传递中丢失信息的可能越大，成本也越高。Claude Code 的做法是默认最多允许嵌套三层，并且可以通过配置关闭嵌套。

**Q: 子 Agent 能并行运行吗？**
A: 本项目是串行的：`sub_agent.run(task)` 返回之前，主 Agent 一直在等。要并行，需要同时发起多个子 Agent 的请求，这需要线程或异步编程，超出了本项目的范围。

**Q: 子 Agent 出错了怎么办？**
A: 和普通工具一样。子 Agent 达到最大迭代次数时，v3 的 `AgentLoop.run()` 会返回一段错误文本，这段文本作为工具结果交回主 Agent，由主 Agent 决定重试、换个方式描述任务，还是告诉用户。

**Q: 用了子 Agent，总 token 不是更多了吗？**
A: 只看一次任务是更多，但之后每一轮都更少。详细的实验和分析见第 7 节。

**Q: 什么时候不该用子 Agent？**
A: 任务很简单、中间过程很短时，直接用普通工具更好。子 Agent 要额外运行一整个 Agent 循环，还要求主 Agent 把任务描述写完整，这些都是额外的成本和出错点。

---

## 10. 总结

| 版本 | 核心概念 | 本质 |
|------|----------|------|
| v2 | Function Calling | 模型输出约定格式的文本，程序解析并执行 |
| v3 | Agent 循环 | 只要模型还在请求工具，就继续循环 |
| v5 | MCP | 用统一协议从外部进程获取工具 |
| v6 | Skill | 按需注入 system prompt 的一段指令 |
| v7 | 上下文管理 | 把旧历史压缩成摘要，放回 system prompt |
| v8 | Sub-agent | 一个 `AgentLoop` 被包装成另一个 `AgentLoop` 的工具 |

下一章是最后一章：用前面学过的东西拼出一个最小的**编码 Agent**，让它读代码、改代码、跑测试，并在有风险的操作之前先让你确认。

继续：[第九章：最小编码 Agent →](./09-coding-agent.md)
