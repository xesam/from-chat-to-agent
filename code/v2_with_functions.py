"""
v2: Function Calling core implementation

Reusable building blocks for Function Calling:
- extract_tool_call: extract a tool request from model output
- build_tools_prompt: build the tool-definition prompt
- execute_single_call: run one tool-calling cycle

These helpers are reused by the agent loop in v3.
"""

import json
import re
from datetime import datetime
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


# ── Core helpers shared by later examples ─────────────────────────────────────


def build_tools_prompt(tools: list) -> str:
    """Build the system-prompt section that describes available tools.

    Args:
        tools: Tool definitions in the documented dictionary format.

    Returns:
        A complete prompt section describing the tools and call format.
    """
    prompt = "You have the following tools available:\n\n"

    for i, tool in enumerate(tools, 1):
        name = tool["name"]
        desc = tool["description"]
        params = tool.get("parameters", {})

        prompt += f"{i}. {name}("

        # Build the parameter list.
        if params:
            param_strs = []
            for param_name, param_info in params.items():
                param_type = param_info.get("type", "any")
                param_strs.append(f"{param_name}: {param_type}")
            prompt += ", ".join(param_strs)

        prompt += ")\n"
        prompt += f"   Description: {desc}\n"

        # Add parameter details.
        if params:
            prompt += "   Parameters:\n"
            for param_name, param_info in params.items():
                param_desc = param_info.get("description", "")
                required = param_info.get("required", False)
                req_str = "(required)" if required else "(optional)"
                prompt += f"   - {param_name}: {param_desc} {req_str}\n"
        else:
            prompt += "   Parameters: none\n"

        prompt += "\n"

    prompt += """## Tool-calling rules

**You must** use the following JSON format inside a ```json code block:

```json
{
  "tool": "tool_name",
  "args": {"argument_name": "argument_value"}
}
```

Use an empty object for args when there are no arguments:
```json
{
  "tool": "list_skills",
  "args": {}
}
```

If no tool is needed, answer in natural language. Do not use function-call syntax such as `tool_name()`.
"""
    return prompt


def extract_tool_call(content: str) -> dict | None:
    """Extract a tool call from model output.

    Returns {"tool": "...", "args": {...}} when present, otherwise None.
    """
    # Find a JSON code block.
    json_pattern = r'```json\s*\n(.*?)\n```'
    matches = re.findall(json_pattern, content, re.DOTALL)

    if not matches:
        # Fallback: find a JSON object containing "tool", with one level of nesting.
        json_pattern2 = r'\{(?:[^{}]|\{[^{}]*\})*"tool"(?:[^{}]|\{[^{}]*\})*\}'
        matches = re.findall(json_pattern2, content, re.DOTALL)

    if not matches:
        return None

    try:
        tool_call = json.loads(matches[0])

        # Validate the parsed object.
        if "tool" not in tool_call:
            return None

        if "args" not in tool_call:
            tool_call["args"] = {}

        return tool_call
    except json.JSONDecodeError:
        return None


def execute_single_call(
    client,
    user_message: str,
    tools: list,
    functions: dict,
    system_prompt: str = None,
    model: str = None,
    verbose: bool = False
) -> str:
    """Run one Function Calling cycle and return the model's final response."""
    model = model or os.getenv("LLM_MODEL")

    # Build the complete system prompt.
    tools_prompt = build_tools_prompt(tools)
    full_system_prompt = f"{system_prompt}\n\n{tools_prompt}" if system_prompt else tools_prompt

    messages = [
        {"role": "system", "content": full_system_prompt},
        {"role": "user", "content": user_message}
    ]

    # First call: let the model decide whether a tool is needed.
    response = client.chat.completions.create(
        model=model,
        max_tokens=1024,
        messages=messages
    )

    content = response.choices[0].message.content

    # Extract a tool call if present.
    tool_call = extract_tool_call(content)

    if tool_call is None:
        # No tool call means the model has finished.
        return content

    # tool call
    tool_name = tool_call["tool"]
    tool_args = tool_call["args"]

    if verbose:
        print(f"  [tool call: {tool_name}, args: {tool_args}]")

    # Execute the selected tool.
    if tool_name not in functions:
        result = f"Error: tool function not found: {tool_name}"
    else:
        try:
            result = functions[tool_name](**tool_args)
        except Exception as e:
            result = f"Error: tool execution failed - {str(e)}"

    if verbose:
        print(f"  [tool result: {result}]")

    # Add the tool call and result to the conversation history.
    messages.append({"role": "assistant", "content": content})
    messages.append({
        "role": "user",
        "content": f"Tool {tool_name} returned:\n{result}\n\nUse this result to answer the user's request."
    })

    # Second call: let the model produce the final answer from the tool result.
    response = client.chat.completions.create(
        model=model,
        max_tokens=1024,
        messages=messages
    )

    return response.choices[0].message.content


# ── Example: use the reusable helpers ─────────────────────────────────────────


if __name__ == "__main__":
    # Initialize the client.
    client = OpenAI(
        api_key=os.getenv("LLM_API_KEY"),
        base_url=os.getenv("LLM_BASE_URL")
    )

    # Define tool functions.
    def get_current_time() -> str:
        """Return the current local date and time."""
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def calculate(expression: str) -> str:
        """Safely evaluate a basic mathematical expression."""
        try:
            allowed = set("0123456789+-*/.() ")
            if not all(c in allowed for c in expression):
                return "Error: only basic arithmetic is supported"
            result = eval(expression)
            return str(result)
        except Exception as e:
            return f"Calculation error: {e}"

    # Register tools.
    tools = [
        {
            "name": "get_current_time",
            "description": "Get the current date and time",
            "parameters": {}
        },
        {
            "name": "calculate",
            "description": "Evaluate a mathematical expression",
            "parameters": {
                "expression": {
                    "type": "str",
                    "description": "Mathematical expression, such as '(3 + 5) * 2'",
                    "required": True
                }
            }
        }
    ]

    functions = {
        "get_current_time": get_current_time,
        "calculate": calculate,
    }

    # Demo questions.
    questions = [
        "What time is it?",
        "Calculate (123 + 456) * 2.",
        "Hello! How is the weather?",
    ]

    for q in questions:
        print(f"\nQuestion: {q}")
        answer = execute_single_call(
            client=client,
            user_message=q,
            tools=tools,
            functions=functions,
            verbose=True
        )
        print(f"Answer: {answer}")
