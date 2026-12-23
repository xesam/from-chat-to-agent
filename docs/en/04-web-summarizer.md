# Chapter 4: Web Summarizer

English | [简体中文](../zh-CN/04-web-summarizer.md)

## Goals

- [ ] Apply the agent loop to a real task.
- [ ] Fetch and clean web-page content.
- [ ] Handle network and content-size failures.
- [ ] See how tools and system instructions combine into an application.

## What This Chapter Tests

By v3 we already have an agent that can repeatedly call tools. v4 asks whether that mechanism is enough to build a small useful application.

The application is a web-page summarizer.

No new agent framework is introduced. v4 reuses:

- The chat API from v1.
- Tool requests from v2.
- The loop from v3.

## Break the Task into Two Responsibilities

Suppose the user asks:

> Summarize https://example.com/article

The model does not have the page contents in its input. The task therefore has two parts:

| Step | Who performs it? | Existing concept |
|---|---|---|
| Retrieve the page | `fetch_webpage` tool | v2 tool calling |
| Understand and summarize the text | LLM | normal text generation |

The tool obtains data. The model interprets the data.

```mermaid
graph LR
    A[User provides URL] --> B[Model requests fetch_webpage]
    B --> C[Python downloads and cleans HTML]
    C --> D[Text returned to model]
    D --> E[Model writes summary]
```

### How This Fits the v3 Loop

A typical run uses two iterations:

1. The model sees the URL and requests `fetch_webpage`.
2. Python returns the page text.
3. The next model call sees the text and returns a summary.
4. `extract_tool_call()` returns `None`, so the loop ends.

If the tool returns an error instead, the model sees the error on the next iteration and can explain the failure to the user.

### System Instructions Define the Application Behavior

The tool description tells the model what `fetch_webpage` can do. The system prompt tells the model what to do with the retrieved content.

Conceptually:

```text
You are a web-page summarization assistant.
When the user provides a URL, call fetch_webpage first.
Then produce a concise structured summary with:
1. Main topic
2. Key points
3. Important facts
```

This separation is important:

- Tool definitions describe capabilities.
- The system prompt describes behavior and output expectations.

## Fetching Web Pages

The implementation uses `httpx`:

```python
response = httpx.get(
    url,
    timeout=15,
    follow_redirects=True,
)
response.raise_for_status()
html = response.text
```

`BeautifulSoup` removes noisy elements and extracts readable text:

```python
soup = BeautifulSoup(html, "html.parser")

for tag in soup(["script", "style", "nav", "footer", "header"]):
    tag.decompose()

text = soup.get_text(separator="\n", strip=True)
```

## Keep Tool Output Bounded

A page can contain much more text than the model should receive in one tool result. The tool therefore limits returned content.

```python
MAX_CONTENT_CHARS = 8000

if len(text) > MAX_CONTENT_CHARS:
    text = text[:MAX_CONTENT_CHARS] + "\n...[content truncated]"
```

This is a useful design principle: tools should return bounded, usable results instead of pushing unbounded data into the agent loop.

## v4 Structure

Run:

```bash
python code/v4_web_summarizer.py
```

The file contains five familiar pieces:

| Part | Responsibility |
|---|---|
| `fetch_webpage` | Retrieve and clean HTML |
| `tools` | Describe the tool to the model |
| `FUNCTIONS` | Map a tool name to Python implementation |
| `SYSTEM_PROMPT` | Define summarization behavior |
| `AgentLoop` | Reuse the v3 control loop |

The loop itself is unchanged.

This is the main architectural lesson of v4: once the tool interface and loop are general enough, a new application can often be built by changing the tools and instructions instead of rewriting the control structure.

## Error Handling

Network operations fail. The tool should convert failures into descriptive results that the model can interpret.

```python
def fetch_webpage(url: str) -> str:
    try:
        response = httpx.get(url, timeout=15)
        response.raise_for_status()
        # process content
    except httpx.TimeoutException:
        return "Error: request timed out"
    except httpx.HTTPStatusError as exc:
        return f"Error: HTTP {exc.response.status_code}"
    except Exception as exc:
        return f"Error: {exc}"
```

Returning a useful error message lets the loop continue normally. The next model call can decide whether to retry, change strategy, or explain the failure.

## Common Questions

**Why do some sites fail to load?**

Sites may require JavaScript, authentication, bot checks, or browser-specific behavior. A simple HTTP client does not handle every page.

**Does the model automatically truncate oversized input?**

Do not rely on that behavior. Keep tool output within a deliberate size budget before sending it to the model.

**Can the summarizer handle pages in other languages?**

Yes, provided the selected model can understand the page language.

**Why keep using the agent loop when this task only needs one tool?**

Because the same loop handles successful execution, tool failures, and future multi-step extensions without changing the architecture.

## Next

v4 still registers tools directly in Python. v5 introduces MCP so tools can be discovered from an external process.

Continue with [Chapter 5: MCP Integration](05-mcp-integration.md).
