"""
v5: MCP integration

Add MCP protocol support on top of the v3 AgentLoop:
- MCPClient connects to MCP servers and registers tools dynamically
- Reuse AgentLoop without modifying it
- Demo: connect to a pure-Python mock server for file-system operations

Architecture: MCP Server → MCPClient (adapter) → AgentLoop (v3) → Function Calling (v2)

Usage:
  python code/v5_mcp_agent.py

  This file automatically starts v5_mcp_mock_server.py as a Python subprocess,
  with no external runtime dependency.
"""

import json
import subprocess
import sys
import os
from pathlib import Path
from dotenv import load_dotenv
from v3_agent_loop import AgentLoop

load_dotenv()


class MCPClient:
    """
    MCP client responsibilities:
    1. Connect to an MCP server over stdio
    2. Retrieve the tools exposed by the server
    3. Convert them to the tools/functions format used by AgentLoop
    """

    def __init__(self):
        self.servers = {}  # server_name -> process
        self.tools = []    # Aggregated tool definitions
        self.functions = {}  # Tool name -> execution function
        self.request_id = 0

    def connect(self, server_name: str, command: list, description: str = "", cwd: str = None):
        """
        Connect to an MCP server.

        Args:
            server_name: Server name used as the tool-name prefix
            command: Command used to start the server, such as ["python", "code/v5_mcp_mock_server.py"]
            description: Optional server description
            cwd: Optional working directory for the server subprocess
        """
        print(f"[MCP] Connecting to {server_name}...")

        # 1. Start the MCP server process.
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            cwd=cwd
        )

        self.servers[server_name] = process

        # 2. Send the initialize request.
        init_result = self._call_jsonrpc(process, "initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "ai-agent-tutorial",
                "version": "1.0.0"
            }
        })

        print(f"[MCP] {server_name} initialized successfully")
        print(f"[MCP] Server info: {init_result.get('serverInfo', {})}")

        # 3. Complete the handshake with notifications/initialized.
        self._send_notification(process, "notifications/initialized", {})

        # 4. Fetch the tool list.
        tools_result = self._call_jsonrpc(process, "tools/list", {})
        mcp_tools = tools_result.get("tools", [])

        print(f"[MCP] Discovered {len(mcp_tools)} tools")

        # 5. Convert and register the tools.
        for mcp_tool in mcp_tools:
            self._register_tool(server_name, mcp_tool, process)

        print(f"[MCP] {server_name} connected\n")

    def _call_jsonrpc(self, process, method: str, params: dict) -> dict:
        """Send a JSON-RPC 2.0 request.

        Requests include an id and wait for the server response.
        """
        self.request_id += 1
        request = {
            "jsonrpc": "2.0",
            "id": self.request_id,
            "method": method,
            "params": params
        }

        # Send the request.
        request_line = json.dumps(request) + "\n"
        process.stdin.write(request_line)
        process.stdin.flush()

        # Read the response.
        response_line = process.stdout.readline()
        if not response_line:
            raise Exception(f"MCP server did not respond")

        response = json.loads(response_line)

        if "error" in response:
            raise Exception(f"MCP error: {response['error']}")

        return response.get("result", {})

    def _send_notification(self, process, method: str, params: dict) -> None:
        """Send a JSON-RPC 2.0 notification.

        Requests and notifications differ as follows:
        - Requests include an id and receive a response
        - Notifications have no id and receive no response

        After initialize, the MCP client sends notifications/initialized
        to tell the server the client is ready and complete the handshake.
        """
        notification = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params
        }
        process.stdin.write(json.dumps(notification) + "\n")
        process.stdin.flush()

    def _register_tool(self, server_name: str, mcp_tool: dict, process):
        """Convert an MCP tool to the AgentLoop format."""
        tool_name = mcp_tool["name"]
        full_name = f"{server_name}_{tool_name}"

        # Convert the tool definition.
        tool = {
            "name": full_name,
            "description": mcp_tool.get("description", ""),
            "parameters": self._convert_input_schema(
                mcp_tool.get("inputSchema", {})
            )
        }

        self.tools.append(tool)

        # Create the execution closure.
        def execute(**kwargs):
            result = self._call_jsonrpc(process, "tools/call", {
                "name": tool_name,
                "arguments": kwargs
            })

            # Extract text content.
            content = result.get("content", [])
            if content and len(content) > 0:
                return content[0].get("text", str(result))
            return str(result)

        self.functions[full_name] = execute

        print(f"  - {full_name}: {tool['description']}")

    def _convert_input_schema(self, input_schema: dict) -> dict:
        """Convert MCP inputSchema to the parameter format used by AgentLoop."""
        if not input_schema or input_schema.get("type") != "object":
            return {}

        properties = input_schema.get("properties", {})
        required = input_schema.get("required", [])

        params = {}
        for param_name, param_info in properties.items():
            params[param_name] = {
                "type": param_info.get("type", "string"),
                "description": param_info.get("description", ""),
                "required": param_name in required
            }

        return params

    def close_all(self):
        """Close all MCP server connections."""
        for server_name, process in self.servers.items():
            process.terminate()
            process.wait()
            print(f"[MCP] Closed {server_name}")


# ── Example: use the pure-Python mock MCP server ──────────────────────────────


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent

    # 1. Create the MCP client and connect to the server.
    mcp = MCPClient()

    try:
        # Connect to the pure-Python mock server.
        mcp.connect(
            server_name="fs",
            command=[
                sys.executable,
                str(Path(__file__).resolve().parent / "v5_mcp_mock_server.py")
            ],
            description="Pure-Python mock MCP server for file-system operations",
            cwd=str(project_root)
        )

        # 2. Create AgentLoop by reusing the v3 implementation.
        agent = AgentLoop(
            tools=mcp.tools,
            functions=mcp.functions,
            max_iterations=10,
            verbose=True
        )

        # 3. Demo tasks.
        print("=" * 60)
        print("Test 1: List the project code directory")
        print("=" * 60)
        response = agent.run("List the files in the code directory of the current project.")
        print(f"\nAnswer: {response}\n")

        print("=" * 60)
        print("Test 2: Create and read a file")
        print("=" * 60)
        response = agent.run(
            "Create a file named mcp_demo.txt in the current project root, "
            "write 'Hello from MCP AgentLoop!' to it, then read the file contents."
        )
        print(f"\nAnswer: {response}\n")

    finally:
        # 4. Clean up all MCP connections.
        mcp.close_all()
