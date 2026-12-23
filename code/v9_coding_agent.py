"""
v9: Minimal coding agent

Build on v3 AgentLoop with coding tools and human confirmation before write or execution operations:
- Read operations list_files and read_file run directly
- edit_file and run_command show the planned action and require y before execution
- All operations are restricted to examples/buggy_project/

Usage:
  python code/v9_coding_agent.py

The demo may modify examples/buggy_project/calc.py. Restore it with:
  git checkout examples/buggy_project
"""

import shlex
import subprocess
import sys
from pathlib import Path

from v3_agent_loop import AgentLoop

WORKSPACE = Path(__file__).resolve().parent.parent / "examples" / "buggy_project"
MAX_OUTPUT_CHARS = 3000


# ── 1. Human confirmation ────────────────────────────────────────────────────────
# Tell the model explicitly to stop after rejection so it does not retry the same operation in another form.
REJECTED = "The user rejected this operation. Do not retry or attempt the same operation another way. Stop, explain what you intended to do and why, then wait for the user's instructions."


def confirm(action: str) -> bool:
    """Show the proposed operation and ask whether to allow it."""
    print(f"\n[Confirmation required] {action}")
    answer = input("Allow this operation? (y/n) ").strip().lower()
    return answer == "y"


def resolve_path(path: str) -> Path:
    """Resolve a relative path inside the workspace and reject paths outside it."""
    full_path = (WORKSPACE / path).resolve()
    if not full_path.is_relative_to(WORKSPACE):
        raise ValueError(f"Path is outside the workspace: {path}")
    return full_path


# ── 2. Read operations ────────────────────────────────────────────────
def list_files() -> str:
    """List all files in the workspace."""
    files = [
        str(p.relative_to(WORKSPACE))
        for p in sorted(WORKSPACE.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    ]
    return "\n".join(files)


def read_file(path: str) -> str:
    """Read the complete contents of a file."""
    return resolve_path(path).read_text(encoding="utf-8")


# ── 3. Write and command operations with confirmation ──────────────────────────────────
def edit_file(path: str, old_str: str, new_str: str) -> str:
    """Replace old_str with new_str. old_str must occur exactly once."""
    full_path = resolve_path(path)
    content = full_path.read_text(encoding="utf-8")

    count = content.count(old_str)
    if count == 0:
        return f"Error: in {path}, old_str was not found. Use read_file to inspect the exact contents."
    if count > 1:
        return f"Error: old_str in {path} appears {count} times. Include more context so it matches exactly once."

    if not confirm(f"Edit file {path}\n--- old content ---\n{old_str}\n--- new content ---\n{new_str}"):
        return REJECTED

    full_path.write_text(content.replace(old_str, new_str), encoding="utf-8")
    return f"Updated {path}"


def run_command(command: str) -> str:
    """Run a command in the workspace and return its exit code and output."""
    if not confirm(f"Run command: {command}"):
        return REJECTED

    args = shlex.split(command)
    # Replace python/python3 with the current interpreter so the command uses the same environment.
    if args and args[0] in ("python", "python3"):
        args[0] = sys.executable

    try:
        result = subprocess.run(args, cwd=WORKSPACE, capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        return "Error: command exceeded 30 seconds and was terminated"

    # Keep the end of long output because errors are usually reported there.
    output = result.stdout + result.stderr
    if len(output) > MAX_OUTPUT_CHARS:
        output = f"...[Earlier output truncated; showing the last {MAX_OUTPUT_CHARS} characters]\n" + output[-MAX_OUTPUT_CHARS:]
    return f"Exit code: {result.returncode}\n{output}"


# ── 4. Register tools ────────────────────────────────────────────────────────
FUNCTIONS = {
    "list_files": list_files,
    "read_file": read_file,
    "edit_file": edit_file,
    "run_command": run_command,
}

tools = [
    {
        "name": "list_files",
        "description": "List all files in the project",
        "parameters": {}
    },
    {
        "name": "read_file",
        "description": "Read the complete contents of a file.",
        "parameters": {
            "path": {"type": "str", "description": "Path relative to the project root, such as 'calc.py'", "required": True}
        }
    },
    {
        "name": "edit_file",
        "description": "Replace text in a file. old_str must exactly match the file contents, including indentation, and occur exactly once.",
        "parameters": {
            "path": {"type": "str", "description": "Path relative to the project root", "required": True},
            "old_str": {"type": "str", "description": "Original text to replace", "required": True},
            "new_str": {"type": "str", "description": "Replacement text", "required": True}
        }
    },
    {
        "name": "run_command",
        "description": "Run a command in the project root, such as a test command, and return its exit code and output",
        "parameters": {
            "command": {"type": "str", "description": "Command to run, such as 'python test_calc.py'", "required": True}
        }
    }
]

SYSTEM_PROMPT = """You are a coding assistant responsible for fixing an issue in a small Python project.
Follow this sequence when fixing the issue:
1. Run the tests and confirm the failure.
2. Read the relevant code and identify the cause.
3. Make the smallest necessary change with edit_file.
4. Run the tests again and confirm they pass.
Run the tests with: python test_calc.py"""


# ── 5. Demo ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    agent = AgentLoop(
        tools=tools,
        functions=FUNCTIONS,
        system_prompt=SYSTEM_PROMPT,
        max_iterations=15,
        verbose=True
    )

    print(f"Workspace: {WORKSPACE}")
    answer = agent.run("Run the tests, find the cause of the failure, and fix it.")
    print(f"\n[Final answer]\n{answer}")
