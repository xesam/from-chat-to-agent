"""
v7: Context management

Add one capability to v3 AgentLoop: automatically compress old messages when conversation history approaches the context budget.
- Preserve conversation history across multiple run() calls
- Use API token usage to decide when history exceeds the budget
- Summarize older turns into the system prompt while keeping recent turns verbatim

Usage:
  python code/v7_context_management.py            # Summarize old turns (default)
  python code/v7_context_management.py truncate   # Drop old turns for comparison
"""

import sys
from pathlib import Path
from typing import Dict, Callable, Optional, List
from dotenv import load_dotenv

from v2_with_functions import extract_tool_call
from v3_agent_loop import AgentLoop

load_dotenv()


SUMMARY_PROMPT = """Compress the conversation history below into a new summary for future turns. Merge any existing summary into the new one.

Preserve:
- User identity details, preferences, and explicit requirements
- Confirmed facts, data, and conclusions
- Tools used, their arguments, and conclusions, without copying full source text
- Outstanding work

Record only what actually happened. Do not infer. Output the summary directly."""


class ContextManagedAgentLoop(AgentLoop):
    """
    Agent loop with context management

    Extend v3 AgentLoop with:
    - self.turns: turn-based history preserved across run() calls
    - Record token usage and compress older turns after context_budget is exceeded
    - Two strategies: summarize and truncate
    """

    def __init__(
        self,
        tools: List[dict],
        functions: Dict[str, Callable],
        system_prompt: Optional[str] = None,
        context_budget: int = 3000,
        keep_recent_turns: int = 1,
        strategy: str = "summarize",
        **kwargs
    ):
        super().__init__(tools, functions, system_prompt=system_prompt, **kwargs)
        self.context_budget = context_budget  # Compress after history exceeds this token budget.
        self.keep_recent_turns = max(1, keep_recent_turns)  # Keep recent turns verbatim, including the current turn.
        self.strategy = strategy
        # Each turn contains one user request plus subsequent tool calls, results, and final answer.
        self.turns: List[List[dict]] = []
        self.summary = ""                     # Summary of compressed older turns
        self.last_total_tokens = 0            # Previous total_tokens, used as an approximate history size

    def _history(self) -> List[dict]:
        """Flatten turns into the message list sent to the model."""
        return [message for turn in self.turns for message in turn]

    def _build_system_prompt(self) -> str:
        """Build the system prompt from the base prompt, tool descriptions, and older summary."""
        parts = []
        if self.user_system_prompt:
            parts.append(self.user_system_prompt)
        parts.append(self.tools_prompt)
        if self.summary:
            parts.append(f"## Earlier conversation summary\n\nOlder turns were compressed into this summary:\n\n{self.summary}")
        return "\n\n".join(parts)

    def run(self, user_message: str) -> str:
        """Run one user turn while preserving history for the next run() call."""
        turn = [{"role": "user", "content": user_message}]
        self.turns.append(turn)

        for iteration in range(self.max_iterations):
            # Check the history budget before sending the request.
            if self.last_total_tokens > self.context_budget:
                self._compress()

            messages = [{"role": "system", "content": self._build_system_prompt()}] + self._history()

            response = self.client.chat.completions.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=messages
            )

            # Record token usage for this request.
            self.last_total_tokens = response.usage.total_tokens
            if self.verbose:
                print(f"[context] Request used {response.usage.prompt_tokens} input tokens, "
                      f"history {len(self.turns)} turns, budget {self.context_budget}")

            content = response.choices[0].message.content
            turn.append({"role": "assistant", "content": content})

            tool_call = extract_tool_call(content)
            if tool_call is None:
                return content

            tool_name = tool_call["tool"]
            tool_args = tool_call["args"]

            if self.verbose:
                print(f"[AgentLoop] Iteration {iteration + 1}: Calling {tool_name}({tool_args})")

            if tool_name not in self.functions:
                result = f"Error: tool function not found: {tool_name}"
            else:
                try:
                    result = self.functions[tool_name](**tool_args)
                except Exception as e:
                    result = f"Error: tool execution failed - {str(e)}"

            turn.append({
                "role": "user",
                "content": f"Tool {tool_name} returned:\n{result}\n\nUse this result to continue answering the user's request."
            })

        return f"Error: maximum iterations exceeded ({self.max_iterations}); task incomplete"

    def _compress(self):
        """
        Compress all turns older than keep_recent_turns.

        Turn boundaries keep each user request together with its tool calls, results, and answer.
        Keeping or compressing whole turns preserves message relationships.
        """
        old_turns = self.turns[:-self.keep_recent_turns]
        if not old_turns:
            if self.verbose:
                print("[context] Budget exceeded, but there are no older turns to compress")
            return

        self.turns = self.turns[-self.keep_recent_turns:]

        if self.strategy == "summarize":
            self.summary = self._summarize(old_turns)

        if self.verbose:
            action = "summarized" if self.strategy == "summarize" else "discarded"
            print(f"[context] Budget exceeded; {action} the oldest {len(old_turns)} turns")
            if self.strategy == "summarize":
                print(f"{self.summary}\n[context] End of summary")

    def _summarize(self, old_turns: List[List[dict]]) -> str:
        """Use a separate model call to merge older turns and any existing summary."""
        # Label message sources so the summarizer does not confuse tool results with user messages.
        lines = []
        for turn in old_turns:
            for i, message in enumerate(turn):
                if i == 0:
                    source = "user"
                elif message["role"] == "assistant":
                    source = "assistant"
                else:
                    source = "tool result"
                lines.append(f"[{source}] {message['content']}")
        transcript = "\n\n".join(lines)
        if self.summary:
            transcript = f"[existing summary]\n{self.summary}\n\n[older conversation to compress]\n{transcript}"

        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=self.max_tokens,
            messages=[
                {"role": "system", "content": SUMMARY_PROMPT},
                {"role": "user", "content": transcript}
            ]
        )
        return response.choices[0].message.content


# ── 1. Tool functions for reading project documentation ──────────────────────────────────
DOCS_DIR = Path(__file__).resolve().parent.parent / "docs" / "en"
MAX_DOC_CHARS = 3000


def list_docs() -> str:
    """List documents in the English docs directory."""
    return "\n".join(sorted(p.name for p in DOCS_DIR.glob("*.md")))


def read_doc(filename: str) -> str:
    """Read a document from the English docs directory."""
    path = (DOCS_DIR / filename).resolve()
    if path.parent != DOCS_DIR or not path.is_file():
        return f"Error: document not found: {filename}. Call list_docs to inspect available documents."
    text = path.read_text(encoding="utf-8")
    if len(text) > MAX_DOC_CHARS:
        text = text[:MAX_DOC_CHARS] + f"\n...[Content truncated; showing the first {MAX_DOC_CHARS} characters]"
    return text


# ── 2. Register tools ────────────────────────────────────────────────────────
FUNCTIONS = {
    "list_docs": list_docs,
    "read_doc": read_doc,
}

tools = [
    {
        "name": "list_docs",
        "description": "List all documents in the English documentation directory",
        "parameters": {}
    },
    {
        "name": "read_doc",
        "description": "Read one document from the English documentation directory",
        "parameters": {
            "filename": {
                "type": "str",
                "description": "Document filename, such as '01-api-basics.md'",
                "required": True
            }
        }
    }
]


# ── 3. Multi-turn conversation demo ────────────────────────────────────────────────────
if __name__ == "__main__":
    strategy = sys.argv[1] if len(sys.argv) > 1 else "summarize"
    if strategy not in ("summarize", "truncate"):
        print("Usage: python code/v7_context_management.py [summarize|truncate]")
        sys.exit(1)

    agent = ContextManagedAgentLoop(
        tools=tools,
        functions=FUNCTIONS,
        system_prompt="你是这个 AI Agent 教学项目的学习assistant，回答要简洁。",
        context_budget=3000,  # Deliberately small so the demo triggers compression quickly.
        keep_recent_turns=1,
        strategy=strategy,
        verbose=True
    )

    conversation = [
        "My name is Alex and I am learning this project. Use tables when possible.",
        "Read 01-api-basics.md and explain how v1.2 preserves conversation history.",
        "Read 02-function-calling.md and explain how the model calls tools.",
        "Read 03-agent-loop.md and explain when the agent loop stops.",
        "What is my name, what answer format do I prefer, and which documents have we read?",
    ]

    print(f"Compression strategy: {strategy}")
    for user_message in conversation:
        print("\n" + "=" * 50)
        print(f"user：{user_message}")
        reply = agent.run(user_message)
        print(f"\nassistant：{reply}")
