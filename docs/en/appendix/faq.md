# Appendix C: Frequently Asked Questions

English | [简体中文](../../zh-CN/appendix/faq.md)

## CLAUDE.md and AGENTS.md

**Why does an agent ignore a change to AGENTS.md?**

The file may have been read only when the session started. Restart the session after changing it. Ambiguous instructions and conflicting higher-priority messages can also affect behavior.

**How long can these files be?**

There is no universal limit, but longer files consume more input tokens and can dilute attention. Put the most important rules early and keep the content focused.

## Prompt Caching

**How can I tell whether a request hit the cache?**

Some providers return cache usage fields such as `cache_read_input_tokens`. Field names and semantics vary by provider.

**Why did caching stop working?**

Common causes include an expired cache lifetime, a changed prefix, or a prefix shorter than the provider's minimum threshold.

## Tool Calling

**What if the model emits invalid JSON?**

Use a stronger instruction-following model, make the expected format explicit, and add parsing and error handling. Production code should prefer structured tool-calling responses when available.

**What if the agent loops forever?**

Set a maximum iteration count and return useful error information from failed tools. The model needs enough information to decide whether to retry or stop.

## Skills

**Why is a new Skill not available immediately?**

The example discovers Skill files when the agent starts. Restart the process after adding a file.

**What if two Skills conflict?**

Their instructions are combined in the system prompt. Avoid overlapping responsibilities or define explicit priority rules.

## MCP

**How do I replace the mock server with a real MCP server?**

Change the command used by `MCPClient.connect()`. The adapter should expose the discovered tools through the same interface consumed by `AgentLoop`.

**What happens if an MCP server stops responding?**

The minimal example has limited error handling. A production client needs timeouts, cancellation, retries, and a clear failure result for the agent.
