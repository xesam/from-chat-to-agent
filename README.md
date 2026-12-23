简体中文 | [English](README.en.md)

# 从零理解 AI Agent：一个给初学者的教学项目

这个项目里，我们将**一步一步搭出一个最小可用的 AI Agent**，从最简单的"调一次模型 API"，到能自主多步推理、能动态接入外部工具、能加载可复用行为模块，再到能压缩过长的对话历史、能把任务委派给子 Agent，最后拼出一个读代码、改代码、跑测试的编码 Agent。整个过程不借助任何 Agent 框架，全部用 Python 手搓。祛魅`AI Agent`：

- 模型只是在吐文本，不是真的在调函数；
- 模型无状态，记忆来自每次请求都带上完整历史；
- Skill 是"被命名、被按需注入的 system prompt 片段"；
- Agent 只是一个 While 循环；
- 子 Agent 只是被包装成工具的另一个 Agent 循环；

## 项目特点

**只靠最基础的对话 API，手动实现 tool、agent loop、MCP、Skill。**

这意味着：

- 不依赖厂商提供的原生 `tools` / `function calling` / `agents` / `skills` 特性
- 全部能力都通过 **system prompt + 消息历史 + Python 代码 + 循环控制** 拼出来

为什么这样做？因为很多人用 Agent 框架做出过东西，但说不清这些热门词汇背后到底是什么机制。这个项目的目标，就是从代码层面把这些机制看清楚——通过 v1.2 拆记忆、v2 拆 tool、v3 拆 loop、v5 拆 MCP、v6 拆 Skill、v8 拆子 Agent、v9 拆编码 Agent，逐步把这些机制落实到代码里。

整个项目像一张"教学版剖面图"。完整路径如下：

![从 Chat API 到 Coding Agent 的学习路线图](assets/agent-learning-path.svg)

### 和生产环境写法的关系

有一点需要提前说清楚，避免误解：

**本项目手搓这些机制是为了教学，不是在推荐生产写法。**

比如项目里的工具调用，是靠"在 system prompt 里描述工具 + 用正则从模型输出里抠 JSON"实现的。真实做产品时，应该直接用厂商提供的原生 `tools` / function calling 参数 —— 更稳定，不会因为模型偶尔不按格式输出就失败，也不用自己写解析和容错。

那为什么这里要绕远路？因为原生参数把过程封装掉了，中间过程就看不到了。绕一遍之后我们会清楚：所谓"模型调用工具"，从头到尾只是**模型输出文本、程序解析文本**。理解了这层，再用原生参数时就知道它替我们做了什么。

同理，v5 的 MCP 客户端、v6 的 Skill 机制、v7 的上下文压缩、v8 的子 Agent、v9 的编码 Agent 也都是手写的最小实现，用来看清协议和机制本身，而不是用来替代成熟的 SDK、框架，或者 Claude Code、Cursor 这类成熟产品。

## 适合谁

如果你符合下面这些情况，这个项目会比较合适：

- 会 Python 基础语法，看得懂函数、类、循环、字典
- 用过 ChatGPT / Cursor 这类工具，但想搞懂背后的 Agent 机制
- 不满足于"调 LangChain 跑一个 demo"，想从零搭一遍
- 愿意边读文档、边运行代码、边自己思考

## 快速开始

只需要 4 步就能从零跑通第一版。

### 1. 创建并激活 Python 虚拟环境

需要 Python 3.10+。先确认版本：

```bash
python3 --version   # 需要 3.10 或更高
```

> **注意**：macOS 自带的 `python3`（来自 Xcode Command Line Tools）通常是 3.9，版本不够。可以用 `brew install python@3.12` 或从 [python.org](https://www.python.org/downloads/) 安装新版本，再用新版本创建虚拟环境（如 `python3.12 -m venv .venv`）。

版本确认无误后，在项目根目录下：

```bash
python3 -m venv .venv
source .venv/bin/activate   # macOS / Linux
# Windows PowerShell: .venv\Scripts\Activate.ps1
```

激活后命令行前面会多一个 `(.venv)`，表示后续 `python`、`pip` 都用的是虚拟环境里的版本。

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置大模型

本项目通过 3 个环境变量配置大模型，全部从 `.env` 读取，代码里不写死：

| 变量 | 作用 |
|------|------|
| `LLM_API_KEY` | 厂商 API Key |
| `LLM_BASE_URL` | OpenAI 兼容接口的 base URL |
| `LLM_MODEL` | 模型名 |

复制示例文件：

```bash
cp .env.example .env
```

然后编辑 `.env`，把 `LLM_API_KEY` 改成你自己的 key。`.env.example` 默认用智谱 GLM 作为开箱示例（注册一个智谱账户就能拿到免费 key）：

```
LLM_API_KEY=your-api-key-here
LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4/
LLM_MODEL=glm-4-plus
```

**换厂商怎么办？** 只要厂商提供 OpenAI 兼容的对话 API，把这 3 个值改掉就行 —— 这就是项目"不绑定某一家厂商"的真正含义。比如换成 DeepSeek、Moonshot、OpenAI 本家，只用改 base_url、key、模型名。

> **提示**：v2 之后会要求模型按特定 JSON 格式输出工具调用。如果你用的模型指令遵循能力较弱（比如 `glm-4-flash`），可能会偶尔不按格式输出导致工具调不起来。换成更强的模型（如 `glm-4-plus`）通常能解决。

### 4. 跑第一版

```bash
python code/v1_1_hello_gpt.py
```

看到模型回复 + token 数，说明环境通了。然后按学习路线一版一版往下走。

## 学习路线

整个项目按版本递进，**每一版只比上一版多一个关键能力**：

| 版本 | 文件 | 这一版只新增了什么 | 对应文档 |
|------|------|-------------------|---------|
| v1.1 | `code/v1_1_hello_gpt.py` | 让 Python 和大模型对话 | [01-api-basics.md](docs/zh-CN/01-api-basics.md) |
| v1.2 | `code/v1_2_conversation.py` | 记住前面的聊天记录 | [01-api-basics.md](docs/zh-CN/01-api-basics.md) |
| v2 | `code/v2_with_functions.py` | 让模型"使用工具" | [02-function-calling.md](docs/zh-CN/02-function-calling.md) |
| v3 | `code/v3_agent_loop.py` | 让模型连续多步完成任务 | [03-agent-loop.md](docs/zh-CN/03-agent-loop.md) |
| v4 | `code/v4_web_summarizer.py` | 把前面的能力组合成网页总结器 | [04-web-summarizer.md](docs/zh-CN/04-web-summarizer.md) |
| v5 | `code/v5_mcp_agent.py` | 用统一协议接入外部工具 | [05-mcp-integration.md](docs/zh-CN/05-mcp-integration.md) |
| v6 | `code/v6_agent_with_skills.py` | 给 Agent 增加可复用的行为模块 | [06-skills.md](docs/zh-CN/06-skills.md) |
| v7 | `code/v7_context_management.py` | 对话历史过长时自动压缩 | [07-context-management.md](docs/zh-CN/07-context-management.md) |
| v8 | `code/v8_sub_agent.py` | 把任务委派给子 Agent | [08-sub-agent.md](docs/zh-CN/08-sub-agent.md) |
| v9 | `code/v9_coding_agent.py` | 读代码、改代码、跑测试的编码 Agent | [09-coding-agent.md](docs/zh-CN/09-coding-agent.md) |

推荐顺序：

- **主线**：`v1.1 → v1.2 → v2 → v3 → v4` —— 走完这部分，就能理解 Agent 的核心原理
- **进阶扩展**：`v5 → v9` —— 走完这部分，就能理解工具接入和行为策略怎么模块化，对话历史变长后怎么管理，怎么把任务委派给子 Agent，以及编码 Agent 是由什么组成的

学完主线之前，推荐先读 [docs/00-overview.md](docs/zh-CN/00-overview.md) 把整体脉络打通。

## 建议学习方法

每一版都可以按下面的顺序来：

1. 先读对应章节的文档
2. 再运行代码，看实际输出
3. 再回头读代码
4. 最后回答这 3 个问题：
   - 这一版解决了什么问题？
   - 它只比上一版多了什么能力？
   - 如果没有这一版，下一版为什么做不出来？

## 项目结构

```
code/      # 每一版的代码实现（v1.1 ~ v9）
docs/      # 按语言组织的讲解文档（zh-CN、en，未来可增加 zh-TW）
skills/    # 按语言组织的 Skill 示例文件（zh-CN、en）
examples/  # v9 用到的示例项目
```

## 扩展阅读

完成主线教程之后，如果想了解一些相关的常见概念，可以看这三篇附录：

- [CLAUDE.md / AGENTS.md 有什么用](docs/zh-CN/appendix/claude-agents-md.md) —— 这些文件如何进入 system prompt、MCP 工具如何让模型感知
- [为什么缓存命中这么便宜？](docs/zh-CN/appendix/prompt-caching.md) —— 为什么 system prompt 稳定时请求变快、变便宜
- [常见问题](docs/zh-CN/appendix/faq.md) —— 配置不生效、工具调不起来、Skill 冲突等实际问题的解法

> 建议先跑通主线（v1.1 → v4），理解"怎么用"之后再看原理，会更有感觉。
