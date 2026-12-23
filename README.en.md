# Understand AI Agents from Scratch: A Beginner-Friendly Teaching Project

English | [简体中文](README.md)

This project builds a **minimal but complete AI agent step by step**. We start with a single model API call, then add conversation memory, tool use, a multi-step agent loop, MCP integration, reusable Skills, context compression, sub-agents, and finally a coding agent that can read files, edit code, and run tests.

Everything is implemented in plain Python without an agent framework. The goal is to make the machinery behind AI agents visible:

- A model generates text. It does not literally execute your Python functions.
- Models are stateless. Conversation memory comes from sending previous messages again.
- A Skill is a named block of instructions injected into the system prompt when needed.
- An agent is, at its core, a loop around an LLM.
- A sub-agent is another agent loop wrapped as a tool.

## What Makes This Project Different

**We rebuild tool use, the agent loop, MCP integration, and Skills using only a basic chat API.**

That means the teaching implementation does not depend on provider-specific `tools`, function-calling APIs, agent SDKs, or hosted Skill systems. The capabilities are assembled from **system prompts, message history, Python code, and loop control**.

Many developers can build an application with an agent framework but still find it difficult to explain what the framework is doing. This project takes the opposite route. Each version isolates one mechanism so you can see it directly in code: v1.2 explains memory, v2 tool requests, v3 the loop, v5 MCP, v6 Skills, v8 sub-agents, and v9 a coding agent.

Think of the repository as an educational cross-section of an agent system. The complete learning path is shown below.

![AI Agent learning path from a chat API to a coding agent](assets/agent-learning-path.svg)

### How This Relates to Production Code

The manual implementations here are designed for learning. Production applications should normally use the structured tool-calling support provided by the model API or SDK they depend on.

For example, this project describes tools in the system prompt and extracts a JSON request from the model's text with a regular expression. Production code should normally use the provider's native `tools` or function-calling parameters, which provide structured responses and stronger format guarantees.

The manual path is useful because it exposes the underlying interaction. A "model calling a tool" is still a sequence in which the model produces a request, your program executes code, and the result is sent back to the model. Once you understand that sequence, the abstractions provided by native APIs become much easier to reason about.

The same principle applies to the minimal MCP client in v5, Skill mechanism in v6, context compression in v7, sub-agent design in v8, and coding agent in v9. They are deliberately small implementations for studying the mechanisms, rather than replacements for mature SDKs, frameworks, or products such as Claude Code and Cursor.

## Who This Is For

This project is a good fit if you:

- Know basic Python syntax, including functions, classes, loops, and dictionaries.
- Have used tools such as ChatGPT or Cursor and want to understand how agent systems work underneath.
- Want to build the core mechanisms yourself before adopting a framework.
- Prefer learning by reading documentation, running code, and comparing each version with the previous one.

## Quick Start

You can run the first version in four steps.

### Create and Activate a Virtual Environment

Python 3.10 or later is required.

```bash
python3 --version
```

> **Note:** The `python3` installed with macOS Xcode Command Line Tools may be older than 3.10. Install a newer version with Homebrew or from python.org, then create the environment with that interpreter, for example `python3.12 -m venv .venv`.

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate   # macOS / Linux
# Windows PowerShell: .venv\Scripts\Activate.ps1
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure a Model

The project reads three environment variables from `.env`:

| Variable | Purpose |
|---|---|
| `LLM_API_KEY` | Provider API key |
| `LLM_BASE_URL` | Base URL for an OpenAI-compatible chat API |
| `LLM_MODEL` | Model name |

Copy the example file:

```bash
cp .env.example .env
```

Then edit `.env` and set your API key. The example configuration uses Zhipu GLM:

```text
LLM_API_KEY=your-api-key-here
LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4/
LLM_MODEL=glm-4-plus
```

Any provider that exposes an OpenAI-compatible chat API can be used. Change the base URL, API key, and model name to switch providers.

> **Tip:** Starting with v2, the teaching implementation asks the model to emit tool requests in a specific JSON format. Models with weaker instruction-following may occasionally violate the format. A stronger instruction-following model usually makes the demos more reliable.

### Run the First Version

```bash
python code/v1_1_hello_gpt.py
```

If you see a model response and token usage, the environment is working. Continue through the versions in order.

## Learning Path

Each version adds **one important capability** to the previous one.

| Version | File | New capability | Guide |
|---|---|---|---|
| v1.1 | `code/v1_1_hello_gpt.py` | Call an LLM from Python | [API basics](docs/en/01-api-basics.md) |
| v1.2 | `code/v1_2_conversation.py` | Preserve conversation history | [API basics](docs/en/01-api-basics.md) |
| v2 | `code/v2_with_functions.py` | Let the model request tools | [Function calling](docs/en/02-function-calling.md) |
| v3 | `code/v3_agent_loop.py` | Complete multi-step tasks in a loop | [Agent loop](docs/en/03-agent-loop.md) |
| v4 | `code/v4_web_summarizer.py` | Combine the previous ideas into a web summarizer | [Web summarizer](docs/en/04-web-summarizer.md) |
| v5 | `code/v5_mcp_agent.py` | Discover tools through a common protocol | [MCP integration](docs/en/05-mcp-integration.md) |
| v6 | `code/v6_agent_with_skills.py` | Load reusable behavior modules | [Skills](docs/en/06-skills.md) |
| v7 | `code/v7_context_management.py` | Compress long conversation history | [Context management](docs/en/07-context-management.md) |
| v8 | `code/v8_sub_agent.py` | Delegate work to a sub-agent | [Sub-agents](docs/en/08-sub-agent.md) |
| v9 | `code/v9_coding_agent.py` | Read code, edit files, and run tests | [Coding agent](docs/en/09-coding-agent.md) |

Recommended order:

- **Core path:** `v1.1 → v1.2 → v2 → v3 → v4`. This is enough to understand the core mechanics of an agent.
- **Advanced path:** `v5 → v9`. This covers dynamic tool integration, reusable behavior, context management, delegation, and a minimal coding agent.

Read the [project overview](docs/en/00-overview.md) before starting the main path if you want the complete map first.

## Suggested Study Method

For each version:

1. Read the corresponding chapter.
2. Run the code and observe the output.
3. Read the source code again.
4. Answer three questions:
   - What problem does this version solve?
   - What capability does it add compared with the previous version?
   - Why would the next version be difficult without it?

## Repository Structure

```text
code/      # Implementations for v1.1 through v9
docs/zh-CN/ # Simplified Chinese guides
docs/en/    # English guides
skills/zh-CN/ # Simplified Chinese Skill examples
skills/en/    # English Skill examples
examples/  # Example project used by v9
```

## Further Reading

After the main tutorial, these appendices cover related concepts:

- [What are CLAUDE.md and AGENTS.md for?](docs/en/appendix/claude-agents-md.md)
- [Why are prompt cache hits so cheap?](docs/en/appendix/prompt-caching.md)
- [FAQ and troubleshooting](docs/en/appendix/faq.md)

> Complete the core path first. The appendices are easier to understand after you have seen the mechanisms in code.
