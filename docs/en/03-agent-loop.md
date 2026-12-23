# Chapter 3: The Agent Loop

English | [简体中文](../zh-CN/03-agent-loop.md)

## Goals

- [ ] Understand the complete agent-loop structure.
- [ ] Understand how several tools can cooperate across multiple iterations.
- [ ] Understand loop termination and iteration limits.
- [ ] Understand the ReAct pattern at a practical level.

## Why v3 Is Necessary

A single successful tool call is still not enough to complete many tasks.

v2 answers questions such as:

- Can the model choose a tool?
- Can it provide arguments?
- Can Python execute the tool and return a result?

It does not yet answer:

- What happens when another tool is needed afterward?
- How does the model continue from a previous tool result?
- When should the program stop?

v3 adds one essential capability:

**Put the tool-request mechanism inside a loop.**

## The Limitation of One Tool Call

Consider this request:

> What is today's date, and which day of the year is it?

A possible plan is:

1. Call `get_current_time`.
2. Extract the date.
3. Call `get_day_of_year` with that date.
4. Produce the final response.

The first tool result does not complete the task. The model must receive the result, decide the next action, and continue.

## The Agent Loop

The solution is to repeat the v2 sequence until the model stops requesting tools.

```mermaid
graph TD
    A[User request] --> B[Call LLM]
    B --> C{Tool request?}
    C -->|No| D[Return final answer]
    C -->|Yes| E[Execute tool]
    E --> F[Append result to messages]
    F --> B
```

The loop continues while the model requests actions. It terminates when the model returns a normal answer.

## ReAct in This Project

The same loop can be described using the ReAct vocabulary:

- **Reasoning:** determine the next useful step.
- **Acting:** execute a tool.
- **Observation:** return the tool result to the model.
- Repeat until the task is complete.

```mermaid
graph LR
    A[Reasoning] --> B[Acting]
    B --> C[Observation]
    C --> A
    A --> D{Done?}
    D -->|Yes| E[Final answer]
```

The project does not depend on the model exposing private reasoning text. The important observable behavior is the sequence of tool requests and results.

## v3 Implementation

Run:

```bash
python code/v3_agent_loop.py
```

v3 reuses the two core helpers from v2:

```python
from v2_with_functions import extract_tool_call, build_tools_prompt
```

The new component is `AgentLoop`.

```python
class AgentLoop:
    def __init__(self, tools, functions, max_iterations=10, verbose=False):
        self.tools = tools
        self.functions = functions
        self.max_iterations = max_iterations
        self.verbose = verbose
        self.tools_prompt = build_tools_prompt(tools)

    def run(self, user_message: str) -> str:
        messages = [
            {"role": "system", "content": self.tools_prompt},
            {"role": "user", "content": user_message}
        ]

        for iteration in range(self.max_iterations):
            response = client.chat.completions.create(
                model=os.getenv("LLM_MODEL"),
                messages=messages
            )

            content = response.choices[0].message.content
            tool_call = extract_tool_call(content)

            if tool_call is None:
                return content

            tool_name = tool_call["tool"]
            result = self.functions[tool_name](**tool_call["args"])

            messages.append({"role": "assistant", "content": content})
            messages.append({
                "role": "user",
                "content": f"Tool {tool_name} returned:\n{result}"
            })

        return "Error: maximum iterations exceeded"
```

### Reuse from v2

The relationship between the versions is intentionally simple:

- v2 demonstrates one tool-assisted interaction.
- v3 repeatedly executes the same mechanism.

The agent behavior emerges from composition rather than from a new model API.

### Iteration Limits

An agent can make a bad decision and keep requesting tools. `max_iterations` prevents an accidental infinite loop.

```python
agent = AgentLoop(
    tools=tools,
    functions=functions,
    max_iterations=10,
)
```

The limit is enforced by the host program. The model does not control it.

### Iterations, Model Calls, and Tool Calls

These are related but different quantities.

For a task that needs two tools:

1. Iteration 1 calls the model and receives tool request A.
2. Iteration 2 calls the model and receives tool request B.
3. Iteration 3 calls the model and receives the final answer.

That means three model requests and two tool executions.

If the model answers immediately, there is still one model request and zero tool executions.

## Common Questions

**Can the loop run forever?**

The model may repeatedly request actions, so the program should always enforce an iteration limit.

**Can the model request several tools at once?**

Some APIs support parallel or multiple tool calls. This teaching implementation handles one request per iteration to keep the control flow explicit.

**How can I inspect what the agent is doing?**

Set `verbose=True`. The program prints the selected tools, arguments, and results for each iteration.

**Why is v3 relatively small?**

Because it reuses v2. The new concept is loop control rather than another implementation of function calling.

## Next

Now that the loop works, v4 applies it to a concrete task: summarizing a web page.

Continue with [Chapter 4: Web Summarizer](04-web-summarizer.md).
