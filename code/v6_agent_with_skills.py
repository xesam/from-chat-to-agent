"""
v6: Agent with Skills

Add a Skill mechanism on top of the v3 AgentLoop:
- Skill packages a reusable behavior pattern: instructions, tools, and execution strategy
- Skills can be activated dynamically during a conversation
- Skills are Markdown files with frontmatter metadata and instructions

Architecture: AgentLoop (v3) + SkillManager (dynamic loading) → Function Calling (v2)
"""

import os
import json
import yaml
from pathlib import Path
from typing import Dict, List, Optional
from dotenv import load_dotenv
from openai import OpenAI
from v3_agent_loop import AgentLoop

load_dotenv()


class Skill:
    """
    A Skill packages a reusable behavior pattern.

    Fields:
    - name: Skill name
    - description: short description used by the agent to decide whether to activate it
    - instructions: detailed instructions injected into the system prompt after activation
    - tools: optional list of tools required by the Skill
    - examples: optional usage examples
    """

    def __init__(self, name: str, description: str, instructions: str,
                 tools: List[str] = None, examples: List[str] = None):
        self.name = name
        self.description = description
        self.instructions = instructions
        self.tools = tools or []
        self.examples = examples or []

    @classmethod
    def from_file(cls, file_path: str) -> 'Skill':
        """Load a Skill from a Markdown file."""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Parse frontmatter.
        if content.startswith('---'):
            parts = content.split('---', 2)
            if len(parts) >= 3:
                frontmatter = yaml.safe_load(parts[1])
                instructions = parts[2].strip()
            else:
                raise ValueError(f"Invalid skill file format: {file_path}")
        else:
            raise ValueError(f"Skill file must start with frontmatter: {file_path}")

        return cls(
            name=frontmatter.get('name'),
            description=frontmatter.get('description'),
            instructions=instructions,
            tools=frontmatter.get('tools', []),
            examples=frontmatter.get('examples', [])
        )


class SkillManager:
    """
    Skill manager responsibilities:
    1. Discover and load Skill definitions
    2. Expose the Skill list to AgentLoop
    3. Activate Skills on demand and inject their instructions
    """

    def __init__(self, skills_dir: str = None):
        if skills_dir is None:
            skills_dir = str(Path(__file__).parent.parent / "skills" / "en")
        self.skills_dir = Path(skills_dir)
        self.skills: Dict[str, Skill] = {}
        self.active_skills: List[str] = []

        # Discover and load all Skills automatically.
        self._discover_skills()

    def _discover_skills(self):
        """Scan the skills directory and load all Markdown files."""
        if not self.skills_dir.exists():
            print(f"[SkillManager] Skills directory does not exist: {self.skills_dir}")
            return

        for skill_file in self.skills_dir.glob("*.md"):
            try:
                skill = Skill.from_file(str(skill_file))
                self.skills[skill.name] = skill
                print(f"[SkillManager] Loaded Skill: {skill.name}")
            except Exception as e:
                print(f"[SkillManager] Failed to load {skill_file}: {e}")

    def list_skills(self) -> List[Dict[str, str]]:
        """Return all available Skills."""
        return [
            {"name": skill.name, "description": skill.description}
            for skill in self.skills.values()
        ]

    def activate_skill(self, skill_name: str) -> bool:
        """Activate a Skill."""
        if skill_name not in self.skills:
            print(f"[SkillManager] Skill not found: {skill_name}")
            return False

        if skill_name not in self.active_skills:
            self.active_skills.append(skill_name)
            print(f"[SkillManager] Activated Skill: {skill_name}")

        return True

    def deactivate_skill(self, skill_name: str):
        """Deactivate a Skill."""
        if skill_name in self.active_skills:
            self.active_skills.remove(skill_name)
            print(f"[SkillManager] Deactivated Skill: {skill_name}")

    def get_active_instructions(self) -> str:
        """Return instructions for all active Skills."""
        if not self.active_skills:
            return ""

        instructions = []
        for skill_name in self.active_skills:
            skill = self.skills[skill_name]
            instructions.append(f"# Skill: {skill.name}\n\n{skill.instructions}")

        return "\n\n---\n\n".join(instructions)

    def get_required_tools(self) -> List[str]:
        """Return the tools required by all active Skills."""
        tools = set()
        for skill_name in self.active_skills:
            skill = self.skills[skill_name]
            tools.update(skill.tools)
        return list(tools)


class SkillEnabledAgentLoop(AgentLoop):
    """
    AgentLoop with Skill support

    Extend the v3 AgentLoop with:
    1. SkillManager integration
    2. Built-in activate_skill and list_skills tools
    3. A dynamic system prompt containing active Skill instructions
    """

    def __init__(self, tools: list, functions: dict, skills_dir: str = None,
                 max_iterations: int = 10, verbose: bool = False):
        # Default to the project-level skills directory.
        if skills_dir is None:
            skills_dir = str(Path(__file__).parent.parent / "skills" / "en")

        # Initialize SkillManager.
        self.skill_manager = SkillManager(skills_dir)

        # Add Skill management tools.
        skill_tools = [
            {
                "name": "list_skills",
                "description": "List all available Skills",
                "parameters": {}
            },
            {
                "name": "activate_skill",
                "description": "Activate a Skill to gain its domain-specific behavior",
                "parameters": {
                    "skill_name": {
                        "type": "str",
                        "description": "Name of the Skill to activate",
                        "required": True
                    }
                }
            }
        ]

        skill_functions = {
            "list_skills": lambda: json.dumps(
                self.skill_manager.list_skills(),
                ensure_ascii=False,
                indent=2
            ),
            "activate_skill": lambda skill_name: (
                "Skill activated. Its instructions are now available."
                if self.skill_manager.activate_skill(skill_name)
                else f"Skill not found: {skill_name}"
            )
        }

        # Merge tool definitions and functions.
        all_tools = tools + skill_tools
        all_functions = {**functions, **skill_functions}

        # Initialize the parent AgentLoop.
        super().__init__(
            tools=all_tools,
            functions=all_functions,
            max_iterations=max_iterations,
            verbose=verbose
        )

    def _build_system_prompt(self, base_prompt: str = None) -> str:
        """Build the system prompt for the current active Skills."""
        parts = []
        if base_prompt:
            parts.append(base_prompt)
        skill_instructions = self.skill_manager.get_active_instructions()
        if skill_instructions:
            parts.append("# Active Skills\n\n" + skill_instructions)
        parts.append(self.tools_prompt)
        return "\n\n".join(parts)

    def run(self, user_message: str, system_prompt: str = None) -> str:
        """
        Run the agent with a dynamically updated system prompt.

        The system prompt combines the base prompt, active Skill instructions, and tool descriptions.
        When a Skill is activated, update the system prompt immediately within the same loop.
        """
        self._base_prompt = system_prompt  # Keep the base prompt for rebuilding.
        messages = [
            {"role": "system", "content": self._build_system_prompt(system_prompt)},
            {"role": "user", "content": user_message}
        ]

        # Run the agent loop.
        for iteration in range(self.max_iterations):
            if self.verbose:
                print(f"\n[Iteration {iteration + 1}]")

            # Call the model.
            response = self.client.chat.completions.create(
                model=self.model,
                max_tokens=2048,
                messages=messages
            )

            content = response.choices[0].message.content

            # Extract the tool call.
            from v2_with_functions import extract_tool_call
            tool_call = extract_tool_call(content)

            if tool_call is None:
                # No tool call means the task is complete.
                return content

            # Execute the tool.
            tool_name = tool_call["tool"]
            tool_args = tool_call["args"]

            if self.verbose:
                print(f"  [Calling tool: {tool_name}, args: {tool_args}]")

            if tool_name not in self.functions:
                result = f"Error: tool not found: {tool_name}"
            else:
                try:
                    result = self.functions[tool_name](**tool_args)
                except Exception as e:
                    result = f"Error: tool execution failed - {str(e)}"

            if self.verbose:
                print(f"  [Result: {result}]")

            # If a Skill was just activated, rebuild the system message immediately.
            if tool_name == "activate_skill":
                messages[0] = {
                    "role": "system",
                    "content": self._build_system_prompt(self._base_prompt)
                }
                if self.verbose:
                    print(f"  [System prompt updated with the newly activated Skill]")

            # Add the tool result to message history.
            messages.append({"role": "assistant", "content": content})
            messages.append({
                "role": "user",
                "content": f"Tool {tool_name} returned:\n{result}\n\nContinue."
            })

        return "Error: maximum iterations exceeded"


# ── Example: use Skills ────────────────────────────────────────────────


if __name__ == "__main__":
    import httpx
    from bs4 import BeautifulSoup

    # ── Define the tool function ───────────────────────────────────────────────────

    def fetch_webpage(url: str) -> str:
        """Fetch a web page and extract readable text."""
        try:
            headers = {"User-Agent": "Mozilla/5.0 (compatible; summarizer-bot/1.0)"}
            resp = httpx.get(url, timeout=15, follow_redirects=True, headers=headers)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
                tag.decompose()
            title = soup.title.string.strip() if soup.title else "(untitled)"
            body = soup.get_text(separator="\n", strip=True)
            content = f"Page title: {title}\n\n{body}"
            return content[:8000] + "\n...[truncated]" if len(content) > 8000 else content
        except Exception as e:
            return f"Error: {str(e)}"

    tools = [
        {
            "name": "fetch_webpage",
            "description": "Fetch a URL and return its title and body text",
            "parameters": {
                "url": {
                    "type": "str",
                    "description": "URL to fetch",
                    "required": True
                }
            }
        }
    ]

    functions = {"fetch_webpage": fetch_webpage}

    # ── Create AgentLoop ──────────────────────────────────────────────────
    agent = SkillEnabledAgentLoop(
        tools=tools,
        functions=functions,
        verbose=True
    )

    # ── Test 1: list available Skills ────────────────────────────────────────
    print("=" * 60)
    print("Test 1: List available Skills")
    print("=" * 60)
    response = agent.run("List all available Skillss")
    print(f"\nAnswer: {response}\n")

    # ── Test 2: activate and use a Skill ─────────────────────────────────────
    print("=" * 60)
    print("Test 2: Activate web_summarizer and summarize a page")
    print("=" * 60)
    response = agent.run(
        "Activate the web_summarizer skill, then summarize https://example.com."
    )
    print(f"\nAnswer: {response}\n")

    # ── Test 3: activate another Skill in the same agent instance ────────────────────────
    print("=" * 60)
    print("Test 3: Activate code_explainer and explain code")
    print("=" * 60)
    response = agent.run(
        "Activate the code_explainer skill, then explain this code:\n"
        "def fib(n):\n    return n if n <= 1 else fib(n-1) + fib(n-2)"
    )
    print(f"\nAnswer: {response}\n")
