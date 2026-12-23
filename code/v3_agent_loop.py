"""
v3: Agent loop example

Define the core AgentLoop framework in one file and demonstrate autonomous multi-tool task execution.
"""

import os
from datetime import datetime
from typing import Dict, Callable, Optional, List
from dotenv import load_dotenv
from openai import OpenAI

from v2_with_functions import extract_tool_call, build_tools_prompt

load_dotenv()


class AgentLoop:
    """
    Core agent loop class

    Build on the single Function Calling cycle from v2 by adding loop control:
    - Reuse v2 tool-call parsing and prompt construction
    - Add multi-step loop logic
    - Add an iteration limit
    """

    def __init__(
        self,
        tools: List[dict],
        functions: Dict[str, Callable],
        system_prompt: Optional[str] = None,
        max_iterations: int = 10,
        model: Optional[str] = None,
        max_tokens: int = 1024,
        verbose: bool = False
    ):
        self.tools = tools
        self.functions = functions
        self.user_system_prompt = system_prompt
        self.max_iterations = max_iterations
        self.model = model or os.getenv("LLM_MODEL")
        self.max_tokens = max_tokens
        self.verbose = verbose

        self.client = OpenAI(
            api_key=os.getenv("LLM_API_KEY"),
            base_url=os.getenv("LLM_BASE_URL")
        )

        self.tools_prompt = build_tools_prompt(self.tools)

    def run(self, user_message: str) -> str:
        """Run AgentLoop with support for multiple tool calls."""
        full_system_prompt = (
            f"{self.user_system_prompt}\n\n{self.tools_prompt}"
            if self.user_system_prompt
            else self.tools_prompt
        )

        messages = [
            {"role": "system", "content": full_system_prompt},
            {"role": "user", "content": user_message}
        ]

        if self.verbose:
            print(f"\n[AgentLoop] User: {user_message}")

        for iteration in range(self.max_iterations):
            response = self.client.chat.completions.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=messages
            )

            content = response.choices[0].message.content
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

            if self.verbose:
                print(f"[AgentLoop] Iteration {iteration + 1}: Result = {result}")

            messages.append({"role": "assistant", "content": content})
            messages.append({
                "role": "user",
                "content": f"Tool {tool_name} returned:\n{result}\n\nUse this result to continue answering the user's request."
            })

        return f"Error: maximum iterations exceeded ({self.max_iterations}); task incomplete"


# ── 1. Define tool functions ────────────────────────────────────────────────────
def get_current_time() -> str:
    """Get the current date and time"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def calculate(expression: str) -> str:
    """Safely evaluate a basic mathematical expression"""
    try:
        allowed = set("0123456789+-*/.() ")
        if not all(c in allowed for c in expression):
            return "Error: only basic arithmetic is supported"
        return str(eval(expression))
    except Exception as e:
        return f"Calculation error: {e}"


def get_day_of_year(date_str: str) -> str:
    """Return the day of year for a date in YYYY-MM-DD format."""
    try:
        date = datetime.strptime(date_str, "%Y-%m-%d")
        day_of_year = date.timetuple().tm_yday
        return f"{date_str} is day {day_of_year} of {date.year}"
    except Exception as e:
        return f"Date parsing error: {e}"


# ── 2. Register tools ────────────────────────────────────────────────────────
# Function registry
FUNCTIONS = {
    "get_current_time": get_current_time,
    "calculate": calculate,
    "get_day_of_year": get_day_of_year,
}

# Simplified tool definitions used to build the prompt.
tools = [
    {
        "name": "get_current_time",
        "description": "Get the current date and time",
        "parameters": {}  # No parameters
    },
    {
        "name": "calculate",
        "description": "Evaluate a mathematical expression",
        "parameters": {
            "expression": {
                "type": "str",
                "description": "Mathematical expression, such as '365 - 120'",
                "required": True
            }
        }
    },
    {
        "name": "get_day_of_year",
        "description": "Get the day of year for a date",
        "parameters": {
            "date_str": {
                "type": "str",
                "description": "Date string in YYYY-MM-DD format",
                "required": True
            }
        }
    }
]


# ── 3. Create an AgentLoop instance ──────────────────────────────────────────────
agent = AgentLoop(
    tools=tools,
    functions=FUNCTIONS,
    max_iterations=10,
    verbose=True  # Print debug output
)


# ── 4. Demo multi-step tasks ────────────────────────────────────────────────
if __name__ == "__main__":
    tasks = [
        "What is today's date, and what day of the year is it?",
        "Approximately how many days is (2026 - 1990) * 365?",
    ]

    for task in tasks:
        result = agent.run(task)
        print(f"[Final answer] {result}")
        print("=" * 50)
