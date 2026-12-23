# 附录 A：CLAUDE.md / AGENTS.md 有什么用

简体中文 | [English](../../en/appendix/claude-agents-md.md)

这份文档解释的是"幕后发生了什么"——当你写下一个 CLAUDE.md 或 AGENTS.md，它是怎么影响 AI 行为的？当一个 MCP server 启动，它的工具是怎么让模型知道的？

这些内容和主线教程不直接相关，但理解它们能帮你解释"为什么有时候改了配置文件没生效"或者"为什么模型会知道某些行为规则"。

---

## 1. CLAUDE.md 和 AGENTS.md 是什么

CLAUDE.md 和 AGENTS.md 是 Code Agent（如 Claude Code）在处理某个项目时读取的**指令文件**。

它们不是代码，不是配置，也不会被程序直接执行。它们是**写给 AI 的说明书**：

- `AGENTS.md` —— 版本控制中的团队共识，告诉 Agent 这个项目的规则、风格、约定
- `CLAUDE.md` —— 通常是本地私有文件（不提交 git），存放你个人的使用习惯或临时说明

你在这个项目里看到的 `AGENTS.md` 只有几行，内容很简单：

```markdown
# AGENTS.md

这个文件提供了 Code Agent 在处理这个仓库中的内容时的指导。

## 核心原则

- 使用简体中文进行沟通
```

这几行文字，最终会成为 Agent 在每次请求时的**系统提示（system prompt）的一部分**。

---

## 2. 这些文件怎么进入模型

```mermaid
sequenceDiagram
    participant U as 你
    participant CLI as Claude Code CLI
    participant M as 模型 API

    U->>CLI: 在项目目录下打开会话
    CLI->>CLI: 扫描并读取 AGENTS.md / CLAUDE.md
    CLI->>M: system: [AGENTS.md 内容 + 其他规则]\nuser: 你的问题
    M-->>CLI: 回复
    CLI-->>U: 显示结果
```

关键点是：**你写在这些文件里的内容，会被拼接进每次请求的 system prompt**。

这和本项目里 v6 的 Skill 机制本质上是一样的。v6 里，Skill 被激活后注入到 `messages[0]`（系统消息）；CLAUDE.md / AGENTS.md 的加载也是同样的道理——只不过是由 CLI 工具帮你做了这件事，而不是你自己写 Python 代码。

所以用前面对 Skill 机制的理解，就可以直接解释这个问题。

---

## 3. 加载时机

CLAUDE.md / AGENTS.md 在**会话启动时**被读取。这意味着：

- **改了文件，重启会话才能生效**：文件内容在会话开始时就被固定进了 system prompt，中途改文件不会影响当前会话
- **文件越长，system prompt 越长**：这会直接影响每次请求消耗的 token 数量，也影响缓存命中（详见附录 B）

---

## 4. MCP 工具是怎么注入的

在 v5 里，我们看到了 MCP 协议：外部进程通过 JSON-RPC over stdio 把工具暴露给 Agent。

真实的 Claude Code 里，MCP server 的工具注入走的是同一条路——最终落在 system prompt 里：

```mermaid
graph TD
    S["MCP Server 启动<br/>（外部进程）"] -->|"list_tools 返回工具描述"| C["Claude Code CLI"]
    C -->|"拼接工具描述"| SP["system prompt"]
    SP -->|"发给模型"| M["模型"]
    M -->|"决定调用哪个工具"| C
    C -->|"call_tool"| S
```

模型"知道"有哪些工具可用，是因为工具描述已经被写进了请求的 system prompt。**模型看到的永远只是文字。**

这也呼应了主线教程里的核心结论：模型不是真的在运行函数，它只是在输出文字，程序解析这些文字再真正执行工具调用。

---

## 5. 一个统一的视角

走完这个项目，我们会发现一件有意思的事：

无论是 v6 的 Skill、还是 CLAUDE.md、还是 MCP 工具描述，**进入模型的方式都是一样的**：拼进系统消息，作为 `messages[0]` 的一部分发给 API。

区别只在于**谁来做这件拼接的事**：

| 机制 | 谁负责注入 |
|------|----------|
| v6 Skill | 你自己写的 `SkillEnabledAgentLoop._build_system_prompt()` |
| CLAUDE.md / AGENTS.md | Claude Code CLI 在会话启动时自动读取并拼接 |
| MCP 工具描述 | MCP Client 初始化时从 server 拿到工具列表并拼接 |

这就是为什么主线里反复强调：**Skill 不是新机制，它就是 system prompt 片段。** 理解了这一句，上面三行都说得通。
