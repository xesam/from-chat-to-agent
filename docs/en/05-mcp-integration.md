# Chapter 5: MCP Integration

English | [简体中文](../zh-CN/05-mcp-integration.md)

## Goals

- [ ] Understand the problem MCP solves.
- [ ] Understand the roles of MCP client, server, transport, and protocol.
- [ ] Follow the connection and tool-discovery lifecycle.
- [ ] Map MCP tools into the v2/v3 tool interface.
- [ ] Understand dynamic tool registration.

## MCP Does Not Replace the Agent Loop

v5 still uses the same agent built in earlier chapters. The chat API, tool-request mechanism, and `AgentLoop` remain under our control.

MCP is introduced as an **external tool protocol**. The new task is to translate capabilities exposed by an MCP server into the `tools` and `functions` structures our agent already understands.

## Why MCP Appears Here

From v2 through v4, every tool requires three pieces of manual work:

1. Implement a Python function.
2. Write a tool description and parameter schema.
3. Register both the description and the function.

That works for a few local tools. It becomes repetitive when capabilities come from filesystems, databases, source-control services, or other external systems.

MCP standardizes the boundary. An external server declares its capabilities, and the client discovers them at runtime.

```mermaid
graph LR
    A[AgentLoop] --> B[MCPClient]
    B -->|JSON-RPC over stdio| C[MCP Server]
    C --> D[Tool: read_file]
    C --> E[Tool: write_file]
    C --> F[Tool: search]
```

The agent does not need to know whether a tool was implemented locally or exposed by another process. It only needs the same name, description, arguments, and callable interface.

## The Four Pieces

| Piece | Role |
|---|---|
| MCP Server | Exposes capabilities and executes requests |
| MCP Client | Connects, discovers capabilities, and forwards calls |
| Transport | Carries messages between client and server |
| Protocol | Defines message structure and lifecycle |

This project uses stdio as the transport and JSON-RPC 2.0 messages for requests and notifications.

### Requests and Notifications

A JSON-RPC request has an `id` and expects a response. A notification has no `id` and expects no response.

That distinction matters during initialization because the final `notifications/initialized` message is a notification.

## MCP Capability Types

MCP servers can expose multiple capability types. This project focuses on tools.

| Capability | Meaning | Tutorial mapping |
|---|---|---|
| Tools | Callable operations | Convert to `tools` + `functions` |
| Resources | Readable data | Could be wrapped as a read tool |
| Prompts | Reusable prompt templates | Could be inserted into instructions |

A tool description from a server might look like:

```json
{
  "name": "search_files",
  "description": "Search for files in a directory",
  "inputSchema": {
    "type": "object",
    "properties": {
      "pattern": {"type": "string"}
    }
  }
}
```

The client converts this external representation into the simplified format already used by v2 and v3.

## Connection Lifecycle

The lifecycle has two phases.

### Startup: Connect and Discover

```mermaid
sequenceDiagram
    participant C as MCPClient
    participant S as MCP Server

    C->>S: Start server process
    C->>S: initialize request
    S-->>C: initialize response
    C->>S: notifications/initialized
    C->>S: tools/list request
    S-->>C: tool definitions
```

The client then converts those definitions and passes them to `AgentLoop`.

### Runtime: Execute a Discovered Tool

When the model requests one of those tools:

1. `AgentLoop` calls the corresponding function in `mcp.functions`.
2. That function sends `tools/call` to the server.
3. The server executes the operation.
4. The result is returned to the loop as text.
5. The loop sends the result back to the model.

From `AgentLoop`'s perspective, this looks just like a normal Python callable.

## v5 Implementation

Run:

```bash
python code/v5_mcp_agent.py
```

The example starts `code/v5_mcp_mock_server.py`, a small Python MCP server used for teaching.

### `connect()`

The connection method performs initialization and discovery:

```python
def connect(self, server_name: str, command: list):
    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )

    self._call_jsonrpc(process, "initialize", {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
    })

    self._send_notification(
        process,
        "notifications/initialized",
        {},
    )

    tools_result = self._call_jsonrpc(process, "tools/list", {})

    for mcp_tool in tools_result["tools"]:
        self._register_tool(server_name, mcp_tool, process)
```

### The Three-Step Handshake

Initialization is not a single request. The complete sequence is:

1. Client sends `initialize`.
2. Server returns version and capability information.
3. Client sends `notifications/initialized`.

A permissive demo server may tolerate missing step three. A stricter implementation may not accept normal requests before initialization is complete.

### `_register_tool()` as an Adapter

The important part of v5 is the conversion layer:

```python
def _register_tool(self, server_name, mcp_tool, process):
    full_name = f"{server_name}_{mcp_tool['name']}"

    self.tools.append({
        "name": full_name,
        "description": mcp_tool["description"],
        "parameters": self._convert_input_schema(
            mcp_tool["inputSchema"]
        ),
    })

    def execute(**kwargs):
        result = self._call_jsonrpc(process, "tools/call", {
            "name": mcp_tool["name"],
            "arguments": kwargs,
        })
        return result["content"][0]["text"]

    self.functions[full_name] = execute
```

The closure captures both the server process and the original MCP tool name. Later, when the agent calls the generated function, the closure forwards that call to the correct server.

### `_call_jsonrpc()`

The transport logic is intentionally small:

```python
def _call_jsonrpc(self, process, method, params):
    request = {
        "jsonrpc": "2.0",
        "id": self.request_id,
        "method": method,
        "params": params,
    }

    process.stdin.write(json.dumps(request) + "\n")
    process.stdin.flush()
    response = json.loads(process.stdout.readline())
    return response["result"]
```

The code is minimal because the teaching goal is to expose the protocol flow. A production client needs more robust framing, timeouts, error handling, cancellation, and lifecycle management.

## Dynamic Registration

Without MCP, tools are declared statically in application code. With MCP, tool definitions arrive at runtime.

```python
mcp = MCPClient()
mcp.connect("fs", ["python", "code/v5_mcp_mock_server.py"])

agent = AgentLoop(
    tools=mcp.tools,
    functions=mcp.functions,
)
```

Once the adapter has created `tools` and `functions`, the loop does not change.

## Common Questions

**How is MCP different from function calling?**

Function calling is the model-facing mechanism for requesting an action. MCP is a protocol for discovering and invoking capabilities exposed by another system. They operate at different layers and can be used together.

**Why use stdio?**

It keeps the example local and avoids network configuration. The protocol concepts remain similar with other transports.

**What happens when the server returns an error?**

A robust client should inspect JSON-RPC error responses and convert them into useful tool results or exceptions. The tutorial keeps this handling intentionally small.

## Next

MCP changes where tools come from. v6 addresses a different problem: reusable instructions that describe how the agent should behave.

Continue with [Chapter 6: Skills](06-skills.md).
