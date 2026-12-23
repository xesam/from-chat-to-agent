# Chapter 6: Skills

English | [简体中文](../zh-CN/06-skills.md)

## Goals

- [ ] Understand the problem the Skill mechanism solves.
- [ ] Understand the Markdown Skill format used by this project.
- [ ] Follow discovery, activation, and prompt injection.
- [ ] Distinguish a Skill from a Tool.

## Skills Are Implemented by This Project

The Skill system in this chapter is a small teaching abstraction built on top of the earlier agent loop.

It uses:

- Markdown files for reusable instructions.
- Frontmatter for metadata.
- `SkillManager` for discovery and activation.
- System-prompt injection to make active Skills affect model behavior.

The important idea is that behavior can be modularized just as tool capabilities can.

## Tool and Skill Solve Different Problems

| | Tool | Skill |
|---|---|---|
| Purpose | Perform an operation | Guide how a kind of task should be performed |
| Form | Function + arguments | Instructions + metadata |
| Granularity | Atomic action | Reusable behavior pattern |
| Example | `fetch_webpage(url)` | `web_summarizer` |

A tool answers **what can be done**. A Skill answers **how the agent should approach a class of tasks**.

For example, `fetch_webpage` only retrieves content. A web-summarization Skill may instruct the agent to retrieve the page, identify key points, retain important facts, and return a specific output structure.

## Skill File Format

A Skill is a Markdown file with YAML frontmatter:

```markdown
---
name: web_summarizer
description: Summarize web pages into a structured brief
tools:
  - fetch_webpage
---

# Web Summarizer

When the user asks for a web-page summary:

1. Call `fetch_webpage`.
2. Identify the main idea and important supporting facts.
3. Produce the requested structured summary.
```

The important metadata fields are:

- `name` for activation.
- `description` so the model can choose among available Skills.
- `tools` to document tool dependencies.

The Markdown body becomes the Skill's instruction text.

## Skill Lifecycle

A Skill moves through four stages.

```mermaid
flowchart TD
    F[skills/*.md] --> M[Loaded into SkillManager]
    M --> L[Expose names and descriptions]
    L --> A[activate_skill]
    A --> P[Inject instructions into system prompt]
    P --> R[Next LLM iteration sees the Skill]
```

### Discovery

When `SkillManager` starts, it scans the `skills/` directory for Markdown files.

### Loading

`Skill.from_file()` parses frontmatter and the instruction body. The Skill is stored in memory, but its full instructions are not yet placed in the model context.

### Activation

The model can inspect available Skill names and descriptions through `list_skills`, then call `activate_skill(name)`.

### Injection

After activation, the loop rebuilds the system prompt and inserts all active Skill instructions. The next model request sees the new behavior rules.

This distinction matters:

**Loaded into memory is not the same as injected into the prompt.**

## Architecture

```mermaid
graph TD
    U[User] --> A[SkillEnabledAgentLoop]
    A --> S[SkillManager]
    S --> W[web_summarizer.md]
    S --> C[code_explainer.md]
    A --> F[Function-calling helpers]
    F --> T1[list_skills]
    F --> T2[activate_skill]
    F --> T3[Domain tools]
```

`SkillEnabledAgentLoop` extends the earlier loop with three pieces:

1. A `SkillManager`.
2. Built-in Skill-management tools.
3. Logic to rebuild the system prompt after activation.

## v6 Implementation

Run:

```bash
python code/v6_agent_with_skills.py
```

### `Skill.from_file()`

```python
class Skill:
    @classmethod
    def from_file(cls, file_path: str) -> "Skill":
        content = Path(file_path).read_text(encoding="utf-8")
        parts = content.split("---", 2)
        frontmatter = yaml.safe_load(parts[1])
        instructions = parts[2].strip()

        return cls(
            name=frontmatter["name"],
            description=frontmatter["description"],
            instructions=instructions,
            tools=frontmatter.get("tools", []),
        )
```

### `SkillManager`

The manager owns discovered Skills and the active set.

```python
class SkillManager:
    def __init__(self, skills_dir):
        self.skills = {}
        self.active_skills = []
        self._discover_skills()

    def activate_skill(self, skill_name: str):
        self.active_skills.append(skill_name)
```

### Update the Prompt Immediately

The critical behavior in v6 occurs after `activate_skill` runs:

```python
if tool_name == "activate_skill":
    messages[0] = {
        "role": "system",
        "content": self._build_system_prompt(),
    }
```

Without this update, the Skill could be marked active in Python while the model continues seeing the previous system prompt. Rebuilding `messages[0]` makes the new instructions available on the next iteration of the same task.

### Why `run()` Is Reimplemented

Earlier versions can reuse v3 unchanged because they only replace tool sets. v6 needs to mutate the system message during the loop.

The original `AgentLoop.run()` does not expose a hook for replacing the system prompt mid-run, so the teaching implementation reimplements most of the loop.

This is an architectural lesson as well as a Skill lesson. Extensibility depends on where a framework exposes stable extension points.

## Adding a Skill

Add another Markdown file under `skills/`:

```markdown
---
name: translator
description: Translate text while preserving tone and terminology
tools: []
---

# Translator

Preserve the source meaning, tone, and domain terminology.
Return the translation in the format requested by the user.
```

Restart the example so discovery runs again.

## Skills and MCP Together

MCP and Skills operate at different layers:

| MCP | Skill |
|---|---|
| Provides external capabilities | Provides reusable behavior instructions |
| Comes from a server | Comes from Markdown files |
| Extends what the agent can do | Extends how the agent performs tasks |

A Skill can describe how to use tools that were discovered through MCP.

## Common Questions

**Do inactive Skills consume context?**

In this implementation, only active Skill instructions are injected. Names and descriptions may still be exposed through the Skill-management tool.

**Can several Skills be active?**

Yes. Their instruction bodies are concatenated into the system prompt.

**What if Skills conflict?**

The model receives conflicting instructions, so behavior can become unstable. A production system needs explicit priority, compatibility, or activation policies.

## Next

v6 can change behavior dynamically, but conversation history still grows without bound. v7 adds context management.

Continue with [Chapter 7: Context Management](07-context-management.md).
