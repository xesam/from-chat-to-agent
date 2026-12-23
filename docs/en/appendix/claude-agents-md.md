# Appendix A: What Are CLAUDE.md and AGENTS.md For?

English | [简体中文](../../zh-CN/appendix/claude-agents-md.md)

CLAUDE.md and AGENTS.md are instruction files that coding agents read when they work in a project. They are not executable code. Their content is incorporated into the agent's instructions.

A typical flow looks like this:

```mermaid
sequenceDiagram
    participant U as User
    participant CLI as Coding-agent CLI
    participant M as Model API

    U->>CLI: Open a project session
    CLI->>CLI: Read instruction files
    CLI->>M: system prompt + user request
    M-->>CLI: Response
    CLI-->>U: Display result
```

The important mechanism is the same as v6 Skills. Text from the file becomes part of the system prompt. The difference is who performs the loading.

| Mechanism | Who loads and injects the instructions |
|---|---|
| v6 Skill | `SkillEnabledAgentLoop` |
| AGENTS.md / CLAUDE.md | The coding-agent CLI |
| MCP tool descriptions | The MCP client |

These files are commonly read at session startup. If the file changes, restart the session to ensure the new content is included. Longer instruction files also increase input tokens and can make the most important rules harder for the model to focus on.

The unified view is simple: the model only receives text. Skills, project instruction files, and MCP tool descriptions all affect behavior by changing the text sent to the model.
