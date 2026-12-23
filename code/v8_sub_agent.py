"""
v8: Sub-agent

Add one capability to v3 AgentLoop: wrap one agent as a tool for another agent.
- A sub-agent is another AgentLoop instance with its own system prompt, tools, and history
- The parent delegates work through delegate_research and receives only the final answer
- Large intermediate document content stays out of the parent agent history

Usage:
  python code/v8_sub_agent.py
"""

from dotenv import load_dotenv

from v3_agent_loop import AgentLoop
from v7_context_management import list_docs, read_doc, tools as doc_tools

load_dotenv()


# ── 1. Sub-agent for documentation research ────────────────────────────────
SUB_AGENT_PROMPT = """You are a research assistant responsible for reading this project documentation and answering research questions.
Answer only from the documentation you read. The parent agent sees your final response, not the source text,
so state conclusions directly in 300 words or fewer."""


def delegate_research(task: str) -> str:
    """Delegate a research task to a fresh sub-agent and return only its final answer."""
    chars_read = 0  # Count source characters read so the demo can compare source size with returned result size.

    def read_doc_and_count(filename: str) -> str:
        nonlocal chars_read
        content = read_doc(filename)
        chars_read += len(content)
        print(f"  [sub-agent] Read {filename}({len(content)} characters)")
        return content

    # Create a fresh sub-agent for each delegation so it starts without parent conversation history.
    sub_agent = AgentLoop(
        tools=doc_tools,
        functions={"list_docs": list_docs, "read_doc": read_doc_and_count},
        system_prompt=SUB_AGENT_PROMPT
    )

    print(f"  [sub-agent] Task: {task}")
    result = sub_agent.run(task)
    print(f"  [sub-agent] Done: read {chars_read} characters and returned to the parent agent {len(result)} characters")
    return result


# ── 2. Parent agent with one delegation tool ─────────────────────
MAIN_AGENT_PROMPT = """You are a concise learning assistant for this AI agent tutorial project.
When project documentation research is needed, call delegate_research to delegate it to a sub-agent.
The sub-agent cannot see our conversation, so give it a complete task description with the material to inspect and the conclusions to return."""

FUNCTIONS = {
    "delegate_research": delegate_research,
}

tools = [
    {
        "name": "delegate_research",
        "description": "Delegate a project-documentation research task to a sub-agent that returns only its conclusions",
        "parameters": {
            "task": {
                "type": "str",
                "description": "Complete task description for the sub-agent, including what to inspect and what conclusions to return",
                "required": True
            }
        }
    }
]


# ── 3. Demo ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    main_agent = AgentLoop(
        tools=tools,
        functions=FUNCTIONS,
        system_prompt=MAIN_AGENT_PROMPT,
        verbose=True
    )

    question = "What problems do chapters 2, 3, and 7 solve? Compare them in a table."
    answer = main_agent.run(question)
    print(f"\n[Final answer]\n{answer}")
