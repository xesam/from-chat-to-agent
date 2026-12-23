# Chapter 2: Function Calling

English | [简体中文](../zh-CN/02-function-calling.md)

## Goals

- [ ] Understand what function calling actually does.
- [ ] Understand the simplified tool-definition format used in this project.
- [ ] Detect and execute tool requests from model output.
- [ ] Understand why a tool-assisted answer usually needs at least two model calls.

## Function Calling Does Not Mean the Model Executes Python

A common misunderstanding is that the model somehow runs your Python function directly.

The actual sequence is:

1. The model decides that it needs a tool.
2. It emits structured information describing the requested tool call.
3. Your program parses that request.
4. Python executes the real function.
5. The function result is added to the conversation.
6. The model uses the result to continue or answer.

The division of responsibility is simple:

**The model requests an action. Your program performs the action.**

## The Limitation in v1.2

The conversation system in v1.2 can generate text, but it cannot directly access current time, files, databases, or network resources.

```mermaid
graph LR
    A[User: What time is it?] --> B[LLM]
    B --> C[Cannot know current time from text alone]
```

Function calling gives the model a way to ask the host program for information or actions it cannot obtain by itself.

## How the Mechanism Works

You provide the model with descriptions of available tools. The model sees each tool's name, purpose, and arguments. It does not need to see the implementation.

If a tool is needed, the model emits a structured request such as:

```json
{
  "tool": "get_current_time",
  "args": {}
}
```

Python parses the request and executes:

```python
get_current_time()
```

The returned value is then sent back to the model.

### Responsibilities

The model is responsible for:

- Deciding whether a tool is needed.
- Selecting the tool.
- Producing arguments.

Python is responsible for:

- Looking up the function.
- Executing it.
- Handling errors.
- Returning the result to the model.

### Two Implementation Styles

Production APIs often provide structured tool-calling support directly. Tool definitions are passed in dedicated request fields and tool requests are returned in structured response fields.

This tutorial intentionally implements the mechanism manually:

- Tool descriptions are placed in the system prompt.
- The model is instructed to output JSON.
- A regular expression extracts the JSON block.
- Python executes the requested function.

The manual approach exposes the mechanism clearly and works with basic OpenAI-compatible chat endpoints.

```mermaid
sequenceDiagram
    participant Code as Python program
    participant LLM as LLM

    Code->>LLM: System prompt with tool descriptions + user message
    LLM-->>Code: JSON tool request
    Code->>Code: Parse JSON and execute Python function
    Code->>LLM: Tool result
    LLM-->>Code: Final natural-language answer
```

### Why Two Model Calls Are Usually Needed

Suppose the user asks:

> What time is it now?

The first model call can only decide that `get_current_time` is required. It does not yet know the result.

After Python executes the tool, the program might receive:

```text
2026-04-30 15:20:10
```

That result is added to the conversation and sent to the model again. The second call can now produce an answer grounded in the actual value.

The first call answers:

- Do I need a tool?
- Which tool?
- What arguments?

The second call answers:

- Given the tool result, what should I tell the user?

## Tool Definition Format

This project uses a simplified definition format:

```python
tools = [
    {
        "name": "get_current_time",
        "description": "Get the current date and time",
        "parameters": {}
    },
    {
        "name": "calculate",
        "description": "Evaluate a basic mathematical expression",
        "parameters": {
            "expression": {
                "type": "str",
                "description": "Expression such as '(3 + 5) * 2'",
                "required": True
            }
        }
    }
]
```

The description matters because the model relies on it when deciding when and how to use the tool.

## v2 Implementation

Run:

```bash
python code/v2_with_functions.py
```

The implementation has three important parts.

### Build the Tool Prompt

`build_tools_prompt()` converts the Python definitions into natural-language instructions that are placed in the system prompt.

Conceptually:

```python
def build_tools_prompt(tools: list) -> str:
    prompt = "You have the following tools available:\n\n"

    for tool in tools:
        prompt += f"{tool['name']}(...)\n"
        prompt += f"Description: {tool['description']}\n"

    prompt += """When a tool is required, respond with JSON:
```json
{
  "tool": "tool_name",
  "args": {"argument": "value"}
}
```"""
    return prompt
```

### Extract a Tool Request

`extract_tool_call()` scans model output for the expected JSON block and parses it.

```python
def extract_tool_call(content: str) -> dict | None:
    json_pattern = r'```json\s*\n(.*?)\n```'
    matches = re.findall(json_pattern, content, re.DOTALL)

    if matches:
        return json.loads(matches[0])

    return None
```

A return value of `None` means the model produced a normal answer instead of a tool request.

### Execute a Single Tool-Assisted Turn

`execute_single_call()` performs the complete v2 sequence:

1. Build the system prompt.
2. Ask the model what to do.
3. Parse a tool request if present.
4. Execute the Python function.
5. Add the result to the messages.
6. Call the model again for the final answer.

This sequence is the direct predecessor of the agent loop in v3.

## Common Questions

**Will the model always use a tool when one exists?**

No. It decides based on the request and the tool descriptions.

**Can the model see the implementation of the Python function?**

No. In this tutorial it only sees the name, description, and argument schema.

**Can there be multiple tools?**

Yes. Add them to the `tools` list and register the corresponding Python functions.

**Is JSON output guaranteed to be valid?**

No. That is one limitation of implementing tool calling through plain text. Production APIs with structured tool-call fields are more robust.

**Why implement this manually at all?**

Because the purpose of the project is to expose the underlying mechanism before using an API abstraction that hides it.

## Next

v2 can perform one tool call. Real tasks often require several tool calls in sequence.

Continue with [Chapter 3: Agent Loop](03-agent-loop.md).
