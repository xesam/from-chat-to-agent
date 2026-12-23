# Chapter 7: Context Management

English | [简体中文](../zh-CN/07-context-management.md)

## Goals

- [ ] Understand why growing conversation history must be managed.
- [ ] Compare truncation and summarization.
- [ ] Understand when compression is triggered.
- [ ] Preserve recent context while reducing older history.

## Why v7 Exists

v1.2 creates memory by sending previous messages again. As a conversation grows, input tokens, latency, and cost grow with it. Eventually the history can approach the model context limit.

v7 adds context management to the existing agent loop.

## Two Compression Strategies

### Truncation

The simplest strategy removes older messages and keeps the most recent turns.

```text
Before
[system] [old turn 1] [old turn 2] [recent turn 1] [recent turn 2]

After
[system] [recent turn 1] [recent turn 2]
```

This is cheap and deterministic, but information from older turns is lost.

### Summarization

A second strategy asks the model to summarize older conversation content, then preserves that summary while keeping recent turns verbatim.

```text
Before
[system] [old turn 1] [old turn 2] [recent turn 1] [recent turn 2]

After
[system + summary of old turns] [recent turn 1] [recent turn 2]
```

Summarization costs another model call, but it can preserve useful facts that truncation would discard.

## Resulting Message Structure

After summarization, the context has three layers:

1. Stable system instructions.
2. A compact summary of older interaction.
3. Recent messages in their original form.

Recent messages remain unchanged because the latest details are usually the most relevant to the current task.

### Why Put the Summary in the System Message?

The teaching implementation appends the summary to the system message so it remains available on later calls until the next compression. The summary is still ordinary text sent back to the model.

## When to Compress

v7 uses token usage reported by the API as the trigger.

```python
if last_total_tokens > context_budget:
    self._compress()
```

The configured budget is deliberately smaller than the hard model limit so there is room for the next user message, tool results, and model output.

## v7 Implementation

Run either strategy:

```bash
python code/v7_context_management.py truncate
python code/v7_context_management.py summarize
```

Earlier `AgentLoop.run()` calls start with a fresh message list. v7 stores conversation state on the agent instance so multiple user turns share one history.

For truncation, old messages are discarded. For summarization, old messages are condensed and the resulting summary is kept with the system context while recent turns remain verbatim.

## Relationship to Production Systems

Production systems may combine sliding windows, structured memory, retrieval, hierarchical summaries, and per-message token budgets. v7 implements only enough to make the core mechanism visible.

## Common Questions

**Why not always summarize?**

Summarization adds latency and model cost. Truncation can be sufficient when old details are no longer useful.

**Can a summary be summarized again?**

Yes. Long-running systems can repeatedly compress state, although repeated summarization can lose detail over time.

## Next

v7 compresses history after it grows. v8 keeps large intermediate work out of the parent conversation from the beginning.

Continue with [Chapter 8: Sub-agents](08-sub-agent.md).
