"""
v5 supplement: pure-Python mock MCP server

A minimal teaching implementation of an MCP server that demonstrates the protocol itself.
It uses only Python and requires no external runtime.

Available tools:
- echo: echo text
- add: add two numbers
- greet: generate a greeting
- read_file: read file contents
- list_directory: list directory entries
- write_file: write file contents

Usage:
1. Start the mock server in one terminal:
   python code/v5_mcp_mock_server.py

2. Connect v5_mcp_agent.py to this mock server from another terminal:
   # Set the command argument in mcp.connect() to:
   command=["python", "code/v5_mcp_mock_server.py"]
"""

import sys
import json
import os


class MockMCPServer:
    """Minimal MCP server implementation using stdio."""

    def __init__(self):
        self.tools = [
            {
                "name": "echo",
                "description": "Echo the input text",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "text": {
                            "type": "string",
                            "description": "Text to echo"
                        }
                    },
                    "required": ["text"]
                }
            },
            {
                "name": "add",
                "description": "Add two numbers",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "a": {
                            "type": "number",
                            "description": "First number"
                        },
                        "b": {
                            "type": "number",
                            "description": "Second number"
                        }
                    },
                    "required": ["a", "b"]
                }
            },
            {
                "name": "greet",
                "description": "Generate a greeting",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "Name to greet"
                        }
                    },
                    "required": ["name"]
                }
            },
            {
                "name": "read_file",
                "description": "Read the contents of a file at a path",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "File path to read"
                        }
                    },
                    "required": ["path"]
                }
            },
            {
                "name": "list_directory",
                "description": "List files and subdirectories in a directory",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Directory path to list"
                        }
                    },
                    "required": ["path"]
                }
            },
            {
                "name": "write_file",
                "description": "Write content to a file at a path",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "File path to write"
                        },
                        "content": {
                            "type": "string",
                            "description": "Content to write"
                        }
                    },
                    "required": ["path", "content"]
                }
            }
        ]

    def handle_initialize(self, params):
        """Handle the initialize request."""
        return {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "tools": {}
            },
            "serverInfo": {
                "name": "mock-mcp-server",
                "version": "1.0.0"
            }
        }

    def handle_tools_list(self, params):
        """Handle the tools/list request."""
        return {"tools": self.tools}

    def handle_tools_call(self, params):
        """Handle the tools/call request."""
        tool_name = params["name"]
        arguments = params["arguments"]

        if tool_name == "echo":
            result_text = arguments["text"]
        elif tool_name == "add":
            result_text = str(arguments["a"] + arguments["b"])
        elif tool_name == "greet":
            result_text = f"Hello, {arguments['name']}！"
        elif tool_name == "read_file":
            try:
                with open(arguments["path"], "r", encoding="utf-8") as f:
                    result_text = f.read()
            except Exception as e:
                result_text = f"Failed to read file: {e}"
        elif tool_name == "list_directory":
            try:
                entries = os.listdir(arguments["path"])
                result_text = "\n".join(entries)
            except Exception as e:
                result_text = f"Failed to list directory: {e}"
        elif tool_name == "write_file":
            try:
                with open(arguments["path"], "w", encoding="utf-8") as f:
                    f.write(arguments["content"])
                result_text = f"File written: {arguments['path']}"
            except Exception as e:
                result_text = f"Failed to write file: {e}"
        else:
            result_text = f"Unknown tool: {tool_name}"

        return {
            "content": [
                {
                    "type": "text",
                    "text": result_text
                }
            ]
        }

    def run(self):
        """Run the server and respond to requests from stdin."""
        for line in sys.stdin:
            try:
                request = json.loads(line.strip())
                method = request.get("method")
                params = request.get("params", {})
                request_id = request.get("id")

                # Dispatch the method.
                if method == "initialize":
                    result = self.handle_initialize(params)
                elif method == "tools/list":
                    result = self.handle_tools_list(params)
                elif method == "tools/call":
                    result = self.handle_tools_call(params)
                elif method == "notifications/initialized":
                    # Notifications do not receive responses.
                    continue
                else:
                    result = {"error": f"Unknown method: {method}"}

                # Requests receive responses; notifications do not.
                if request_id is not None:
                    response = {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "result": result
                    }
                    print(json.dumps(response), flush=True)

            except Exception as e:
                if request_id is not None:
                    error_response = {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "error": {
                            "code": -1,
                            "message": str(e)
                        }
                    }
                    print(json.dumps(error_response), flush=True)


if __name__ == "__main__":
    server = MockMCPServer()
    server.run()
