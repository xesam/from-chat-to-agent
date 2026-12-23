# Chapter 9: A Minimal Coding Agent

English | [简体中文](../zh-CN/09-coding-agent.md)

## Goals

- [ ] Understand the components of a coding agent.
- [ ] Understand why the example edits files with targeted string replacement.
- [ ] Understand how human approval is enforced in the host program.
- [ ] Understand what should happen after the user rejects an operation.

## What v9 Adds

By this point the project already has an agent loop. A minimal coding assistant needs a suitable set of tools and an approval boundary around operations that modify state.

The example combines `list_files`, `read_file`, `edit_file`, `run_command`, and human confirmation before edits and commands.

## The Tool Set

| Tool | Purpose | Approval |
|---|---|---|
| `list_files` | Inspect project files | No |
| `read_file` | Read source code | No |
| `edit_file` | Replace a specific block of text | Yes |
| `run_command` | Run tests or another command | Yes |

The program decides which operations require confirmation.

## Why Use Targeted String Replacement

A model could rewrite an entire file to change one line. That produces unnecessary output and increases the chance of unrelated edits.

v9 asks for `old_str`, the exact existing text, and `new_str`, the replacement text. Requiring exactly one match makes the requested edit easier to review and reduces ambiguity.

## Human Approval Is Enforced in the Tool

The approval mechanism is ordinary program control flow. A mutating tool checks the user's confirmation before it performs an edit or runs a command.

The model can request an operation. The host program decides whether that request is executed.

## What Happens After Rejection

A short rejection message can be interpreted by the model as a normal failure and cause a retry. The example therefore returns a more explicit result instructing the model to stop retrying and explain what it intended to do.

Text instructions improve behavior but do not create a hard control-flow guarantee. A stronger implementation can make the loop itself terminate or yield control when approval is rejected.

## Safety Boundaries in the Example

The file tools resolve paths under `examples/buggy_project/` and reject paths outside that workspace. The command tool includes a timeout and truncates long output.

These controls demonstrate program-enforced boundaries. A production coding agent generally needs stronger process isolation, filesystem policies, network controls, and persistent authorization rules.

## The Example Bug

The correct leap-year rule is divisible by 4 and not divisible by 100, or divisible by 400.

The buggy function only implements the first condition:

```python
def is_leap_year(year: int) -> bool:
    return year % 4 == 0 and year % 100 != 0
```

As a result, the year 2000 is incorrectly classified.

## Run the Coding Agent

```bash
python code/v9_coding_agent.py
```

A typical sequence is:

1. Run the tests.
2. Read the failing code.
3. Propose a minimal edit.
4. Ask for confirmation.
5. Apply the edit.
6. Run the tests again.
7. Report the result.

## Project Summary

| Version | Core idea | Mechanism |
|---|---|---|
| v1.1 | Model API | Send messages and receive text |
| v1.2 | Conversation | Resend message history |
| v2 | Function calling | Model emits a tool request, Python executes it |
| v3 | Agent loop | Continue while the model requests tools |
| v4 | Application | Combine the loop with a web-fetch tool |
| v5 | MCP | Discover external tools through a protocol |
| v6 | Skills | Inject reusable behavior instructions on demand |
| v7 | Context management | Compress older history |
| v8 | Sub-agent | Wrap another agent loop as a tool |
| v9 | Coding agent | Add file and command tools with approval boundaries |

Return to the [Project Overview](00-overview.md) or see the [appendices](../../README.en.md#further-reading).
