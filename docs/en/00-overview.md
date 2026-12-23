# Project Overview: From a Chat API to an Agent

English | [简体中文](../zh-CN/00-overview.md)

This guide continues from the [English README](../../README.en.md). It assumes you already understand the project's goal and setup.

The README explains what the project is and how to run it. This chapter explains two things:

- **Concepts:** What is an LLM, and what makes something an agent?
- **Evolution:** Why do the versions progress from v1.1 to v9, and what does each step add?

By the end, you should be able to trace a clear path from one chat API call to a system with tools, an agent loop, MCP integration, Skills, context management, sub-agents, and coding capabilities.

## The Two Concepts to Understand First

### What Is a Large Language Model?

For this project, a large language model can be thought of as a system that receives text and predicts a useful continuation based on patterns learned during training.

```mermaid
graph LR
    A["Input: 'The weather today'"] --> B[LLM]
    B --> C["Prediction: 'is nice' (higher probability)"]
    B --> D["Prediction: 'looks good' (lower probability)"]
    B --> E["Prediction: 'is terrible' (still lower)"]
```

Models such as GPT, Claude, and GLM are all LLMs. Applications usually access them through an API.

### What Is an AI Agent?

A plain LLM primarily generates output. An agent adds a program around the model so the model can request actions and then reason over the results.

A minimal agent loop looks like this:

1. The user gives the system a task.
2. The model decides whether it needs a tool.
3. If it does, the model identifies the tool and its arguments.
4. Python executes the actual function.
5. The result is sent back to the model.
6. The model either requests another tool or returns a final answer.

```mermaid
graph TD
    A[User request] --> B[LLM]
    B --> C{Need a tool?}
    C -->|Yes| D[Execute tool]
    D --> E[Get result]
    E --> B
    C -->|No| F[Generate answer]
    F --> G[Return to user]
```

That repeated sequence of **model decision → tool execution → model decision → final answer** is the agent loop. Understanding how that loop emerges from a normal chat API is the central goal of the project.

## The v1.1 to v9 Map

```mermaid
graph LR
    A[v1.1: Hello LLM<br/>API basics] --> B[v1.2: Conversation<br/>message history]
    B --> C[v2: Function Calling<br/>tool requests]
    C --> D[v3: Agent Loop<br/>multi-step decisions]
    D --> E[v4: Web Summarizer<br/>real application]
    D --> F[v5: MCP<br/>dynamic tools]
    D --> G[v6: Skills<br/>behavior modules]
    D --> H[v7: Context Management<br/>history compression]
    D --> I[v8: Sub-agent<br/>delegation]
    D --> J[v9: Coding Agent<br/>human approval]
```

The learning path has two layers:

- **Core path, v1.1 → v4:** Build the agent loop and verify that it can power a useful application.
- **Extensions, v5 → v9:** Explore dynamic tool integration, reusable behavior, long-context handling, delegation, and a minimal coding agent.

## What Each Version Adds

### v1.1: Call the Model API

Everything starts with understanding how to send messages to a model. If the request structure, response structure, and token usage are opaque, every later abstraction becomes harder to reason about.

**Mechanism:** Send a list of messages through an HTTP API and receive generated text.

### v1.2: Make a Conversation Continuous

An agent must be able to rely on previous interaction. The model itself does not retain your earlier API calls.

**Mechanism:** Preserve previous messages in your program and include them in each new request.

### v2: Let the Model Request a Tool

This is the first step from pure text generation toward action. The model still does not execute Python.

**Mechanism:** Describe available tools in the system prompt, let the model emit a structured JSON request, parse that request in Python, execute the corresponding function, and return the result to the model.

### v3: Turn One Tool Call into a Loop

A single tool request is not enough for many tasks. A realistic task may require retrieving one result, using it to decide the next action, and repeating several times.

v3 adds a loop around the v2 mechanism.

**Mechanism:** Continue while the model requests tools. Stop when it returns a normal answer or when a safety limit is reached.

This is the point where the program becomes an agent in the practical sense used throughout the tutorial.

### v4: Build a Real Application

v4 uses the same agent loop to implement a web summarizer. The goal is to confirm that the mechanisms from v1 through v3 compose into a useful application.

The model decides when to fetch a web page. Python retrieves and cleans the page content. The model summarizes the returned text.

### v5: Discover Tools Dynamically with MCP

Once tools work, the next question is whether they must be registered manually in the application.

v5 introduces the Model Context Protocol as a standard way to discover and call tools exposed by another process.

**Mechanism:** Communicate with an MCP server over JSON-RPC on stdio, retrieve its tool definitions, adapt them to the existing v2/v3 format, and keep the agent loop unchanged.

### v6: Make Behavior Reusable with Skills

Tools describe what the program can do. An agent also needs reusable guidance about how to perform a kind of task.

v6 packages such guidance in Markdown files and injects it into the system prompt when activated.

**Mechanism:** A Skill is a named instruction block discovered from disk and inserted into the system prompt on demand.

### v7: Manage a Growing Conversation

v1.2 preserves memory by sending history again, but the history cannot grow forever.

v7 implements two simple strategies for reducing old context:

- Drop older messages.
- Ask the model to summarize older messages and keep the summary.

**Mechanism:** Monitor token usage, compress older content when a budget is exceeded, preserve recent turns verbatim, and place the retained summary back into the prompt.

### v8: Delegate Work to a Sub-agent

Sometimes a task requires reading a large amount of material even though the parent agent only needs the conclusion.

v8 creates another `AgentLoop` with its own context and wraps it as a tool for the parent agent.

**Mechanism:** A sub-agent runs in a separate message history and returns only its final result to the parent.

### v9: Assemble a Minimal Coding Agent

A coding assistant needs to inspect files, edit code, and run commands. Those capabilities can be expressed as tools on top of the existing loop.

v9 adds file-reading, file-editing, and command-execution tools. Mutating operations ask the human for confirmation before they run.

**Mechanism:** Coding agent = agent loop + filesystem/command tools + program-enforced approval before risky actions.

## Check Your Understanding

After reading this overview, you should be able to answer these questions:

- Why should v1.1, v1.2, v2, and v3 be learned in that order?
- What is the essential difference between v2 and v3?
- How does MCP in v5 build on the earlier tool mechanism?
- What different roles do Tools and Skills play?
- How can v7 preserve early information after compressing history?
- From the parent agent's perspective, how is a sub-agent similar to a tool?
- In v9, who enforces approval before a file edit or command execution?

Continue with [Chapter 1: Chat API Basics](01-api-basics.md).
