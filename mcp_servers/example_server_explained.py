"""
MCP Server Example - Line by Line Explanation

This is a minimal MCP server that demonstrates the core concepts.
Run with: python example_server_explained.py
"""

# ============================================================================
# IMPORTS
# ============================================================================

import asyncio                          # For async/await - MCP is async
import json                             # For JSON serialization
from typing import List, Dict, Any      # Type hints

# MCP SDK imports
from mcp.server import Server           # The main server class
from mcp.server.stdio import stdio_server  # Communication via stdin/stdout
from mcp.types import (
    Tool,                               # Represents a tool definition
    TextContent,                        # Text response content
    CallToolResult,                     # Result of a tool call
)

# ============================================================================
# CREATE SERVER INSTANCE
# ============================================================================

# Create a Server instance with a unique name
# This name identifies your server in the MCP ecosystem
server = Server("example-calculator-server")

# The server object will:
# - Handle incoming JSON-RPC messages
# - Route them to appropriate handlers
# - Send responses back


# ============================================================================
# DEFINE TOOLS - Using Decorators
# ============================================================================

@server.list_tools()
async def list_tools() -> List[Tool]:
    """
    This decorator registers a handler for the 'tools/list' request.

    When a client connects and asks "what tools do you have?",
    this function is called and returns the tool definitions.

    Each tool has:
    - name: Unique identifier for the tool
    - description: Human-readable description (used by LLM to decide when to use it)
    - inputSchema: JSON Schema defining the expected parameters
    """
    return [
        Tool(
            name="add",                           # Tool name - used in tool/call
            description="Add two numbers together",  # LLM reads this!
            inputSchema={                         # JSON Schema for parameters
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
                "required": ["a", "b"]            # Both parameters required
            }
        ),
        Tool(
            name="multiply",
            description="Multiply two numbers together",
            inputSchema={
                "type": "object",
                "properties": {
                    "a": {"type": "number", "description": "First number"},
                    "b": {"type": "number", "description": "Second number"}
                },
                "required": ["a", "b"]
            }
        ),
        Tool(
            name="get_weather",
            description="Get current weather for a city (simulated)",
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "City name"
                    }
                },
                "required": ["city"]
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """
    This decorator registers a handler for the 'tools/call' request.

    When a client wants to execute a tool, this function is called with:
    - name: The tool name (e.g., "add", "multiply")
    - arguments: A dictionary of the parameters

    This is where the actual logic happens!

    Returns: List of TextContent objects containing the result
    """

    # Route to the appropriate tool implementation
    if name == "add":
        # Extract parameters from arguments dict
        a = arguments.get("a", 0)
        b = arguments.get("b", 0)

        # Perform the operation
        result = a + b

        # Return result as TextContent
        # The result is JSON-encoded for consistency
        return [TextContent(
            type="text",
            text=json.dumps({
                "operation": "add",
                "a": a,
                "b": b,
                "result": result
            })
        )]

    elif name == "multiply":
        a = arguments.get("a", 0)
        b = arguments.get("b", 0)
        result = a * b

        return [TextContent(
            type="text",
            text=json.dumps({
                "operation": "multiply",
                "a": a,
                "b": b,
                "result": result
            })
        )]

    elif name == "get_weather":
        city = arguments.get("city", "Unknown")

        # Simulated weather data
        # In real server, you'd call an API here
        weather_data = {
            "city": city,
            "temperature": 72,
            "unit": "fahrenheit",
            "condition": "sunny",
            "humidity": 45
        }

        return [TextContent(
            type="text",
            text=json.dumps(weather_data)
        )]

    else:
        # Unknown tool - return error
        return [TextContent(
            type="text",
            text=json.dumps({"error": f"Unknown tool: {name}"})
        )]


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

async def main():
    """
    Main function that starts the MCP server.

    stdio_server() sets up communication over stdin/stdout.
    This is the standard way MCP servers communicate with hosts.

    The host (like Claude Desktop) spawns this script as a subprocess
    and communicates via stdin/stdout using JSON-RPC messages.
    """

    # stdio_server is a context manager that:
    # 1. Sets up stdin for reading requests
    # 2. Sets up stdout for sending responses
    # 3. Handles the low-level protocol details
    async with stdio_server() as (read_stream, write_stream):

        # server.run() starts the main event loop:
        # 1. Reads JSON-RPC messages from read_stream
        # 2. Parses and validates them
        # 3. Dispatches to registered handlers (@server.list_tools, @server.call_tool)
        # 4. Sends responses to write_stream
        await server.run(
            read_stream,                              # Input stream (stdin)
            write_stream,                             # Output stream (stdout)
            server.create_initialization_options()    # Server capabilities
        )


# Standard Python entry point
if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())


# ============================================================================
# HOW IT WORKS - THE FLOW
# ============================================================================
"""
1. HOST SPAWNS SERVER:
   Claude Desktop runs: python example_server_explained.py

2. INITIALIZATION (JSON-RPC over stdio):

   Client -> Server:
   {
     "jsonrpc": "2.0",
     "id": 1,
     "method": "initialize",
     "params": {
       "protocolVersion": "2024-11-05",
       "clientInfo": {"name": "claude-desktop", "version": "1.0"}
     }
   }

   Server -> Client:
   {
     "jsonrpc": "2.0",
     "id": 1,
     "result": {
       "protocolVersion": "2024-11-05",
       "serverInfo": {"name": "example-calculator-server"},
       "capabilities": {"tools": {}}
     }
   }

3. LIST TOOLS:

   Client -> Server:
   {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}

   Server -> Client:
   {
     "jsonrpc": "2.0",
     "id": 2,
     "result": {
       "tools": [
         {"name": "add", "description": "Add two numbers", ...},
         {"name": "multiply", "description": "Multiply two numbers", ...}
       ]
     }
   }

4. TOOL CALL (when LLM decides to use a tool):

   Client -> Server:
   {
     "jsonrpc": "2.0",
     "id": 3,
     "method": "tools/call",
     "params": {
       "name": "add",
       "arguments": {"a": 5, "b": 3}
     }
   }

   Server -> Client:
   {
     "jsonrpc": "2.0",
     "id": 3,
     "result": {
       "content": [
         {"type": "text", "text": "{\"operation\":\"add\",\"a\":5,\"b\":3,\"result\":8}"}
       ]
     }
   }
"""
