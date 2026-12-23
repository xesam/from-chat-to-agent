# Chapter 8: Sub-agents

English | [简体中文](../zh-CN/08-sub-agent.md)

## Goals

- [ ] Understand what a sub-agent is in this project.
- [ ] Understand context isolation between parent and child agents.
- [ ] Understand why delegated task descriptions must be self-contained.
- [ ] Compare delegation with history compression.

## Why v8 Exists

v7 manages context after conversation history has already grown. Some tasks create large intermediate context that the parent agent never needs to see in full.

For example, a research task may require reading several long documents. The parent agent may only need the conclusion.

v8 introduces delegation so that this intermediate material lives in another agent's context.

## A Sub-agent Is Another Agent Loop

In this project, a sub-agent is another `AgentLoop` instance with its own system prompt, tools, and message history. The parent agent accesses it through a normal tool function.

```mermaid
graph LR
    U[User] --> P[Parent AgentLoop]
    P -->|delegate_research| S[Sub-agent AgentLoop]
    S --> D[Read project docs]
    D --> S
    S -->|final conclusion only| P
    P --> U
```

From the parent's point of view, delegation looks like any other tool call.

## Context Isolation

The parent does not receive every document the sub-agent reads. Only the final result crosses the boundary, reducing the amount of intermediate material that accumulates in the parent history.

## Delegated Tasks Must Be Self-Contained

The sub-agent does not automatically see the parent's conversation. The parent therefore needs to include enough context in the delegated task.

A weak task description might be:

> Compare those chapters for me.

A better task description names the material and expected result:

> Read chapters 2, 3, and 7. Compare the problem each chapter solves, the mechanism it introduces, and how it relates to the previous version. Return a concise table.

## v8 Implementation

Run:

```bash
python code/v8_sub_agent.py
```

The delegation function creates a fresh child agent for each research task and returns only its final answer. That function is then registered as a tool for the parent agent.

## v7 and v8 Solve Different Context Problems

| v7 Context Management | v8 Sub-agent |
|---|---|
| Reduces history that already exists | Prevents intermediate work from entering parent history |
| Uses truncation or summarization | Uses a separate agent context |
| Preserves one conversation | Splits work across conversations |
| Useful for long-running dialogue | Useful for large delegated subtasks |

They can be combined. A parent agent and each sub-agent can all use their own context-management policy.

## Cost Considerations

Delegation is not automatically cheaper. A sub-agent still makes model calls and may read substantial input.

Its value comes from controlling where context accumulates. In long tasks, keeping research material out of the parent context can reduce repeated transmission of that material on later parent turns.

## Common Questions

**Does the sub-agent share the parent's memory?**

No. The v8 example creates a separate message history. The task description must include the information the child needs.

**Can sub-agents use tools?**

Yes. They are normal `AgentLoop` instances and can receive any tool set appropriate to their role.

## Summary

The v8 mechanism is simple: **wrap one agent loop as a tool that another agent loop can call.**

Continue with [Chapter 9: Minimal Coding Agent](09-coding-agent.md).
