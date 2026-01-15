"""
MCP Client Example - Line by Line Explanation

This shows how to connect to an MCP server and call tools.
This is what Claude Desktop / your app does internally.
"""

# ============================================================================
# IMPORTS
# ============================================================================

import asyncio
import json
import sys
from typing import Dict, Any, List

# MCP Client SDK
from mcp import ClientSession              # Manages the client-server session
from mcp.client.stdio import stdio_client  # For stdio communication
from mcp import StdioServerParameters      # Config for spawning server


# ============================================================================
# MCP CLIENT CLASS
# ============================================================================

class MCPClientExample:
    """
    A simple MCP client that demonstrates how to:
    1. Connect to an MCP server
    2. List available tools
    3. Call tools and get results
    """

    def __init__(self):
        self.session: ClientSession = None  # Will hold the active session
        self.tools: Dict[str, Any] = {}     # Cache of available tools

    async def connect(self, server_script: str):
        """
        Connect to an MCP server by spawning it as a subprocess.

        Args:
            server_script: Path to the Python server script
        """

        # StdioServerParameters tells the client how to spawn the server
        server_params = StdioServerParameters(
            command=sys.executable,    # Python interpreter path
            args=[server_script],      # The server script to run
            env=None                   # Optional environment variables
        )

        # stdio_client creates the transport layer:
        # - Spawns the server as a subprocess
        # - Connects stdin/stdout for communication
        # - Returns read/write streams
        read_stream, write_stream = await stdio_client(server_params).__aenter__()

        # ClientSession handles the MCP protocol:
        # - Sends/receives JSON-RPC messages
        # - Manages request/response correlation
        # - Handles notifications
        self.session = ClientSession(read_stream, write_stream)

        # Initialize the connection
        # This sends the 'initialize' request and waits for response
        await self.session.initialize()

        print("Connected to MCP server!")

    async def list_tools(self) -> List[Dict]:
        """
        Ask the server what tools it provides.

        This sends: {"method": "tools/list"}
        And receives the list of tool definitions.
        """

        # list_tools() sends the request and parses the response
        result = await self.session.list_tools()

        # Cache the tools for later lookup
        for tool in result.tools:
            self.tools[tool.name] = {
                "name": tool.name,
                "description": tool.description,
                "schema": tool.inputSchema
            }

        return list(self.tools.values())

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """
        Execute a tool on the server.

        This sends:
        {
            "method": "tools/call",
            "params": {"name": "add", "arguments": {"a": 1, "b": 2}}
        }

        Args:
            tool_name: Name of the tool to call
            arguments: Dictionary of arguments matching the tool's schema

        Returns:
            The tool's result (parsed from JSON)
        """

        # call_tool sends the request and waits for response
        result = await self.session.call_tool(tool_name, arguments)

        # Parse the result
        # Results come back as a list of content blocks
        if result.content:
            content = result.content[0]
            if hasattr(content, 'text'):
                return json.loads(content.text)

        return None

    async def disconnect(self):
        """Close the connection to the server."""
        if self.session:
            await self.session.__aexit__(None, None, None)
            print("Disconnected from MCP server")


# ============================================================================
# DEMONSTRATION
# ============================================================================

async def main():
    """
    Demonstrate the full MCP client flow.
    """

    print("=" * 60)
    print("MCP CLIENT DEMONSTRATION")
    print("=" * 60)

    # Create client
    client = MCPClientExample()

    # Connect to our example server
    # In real use, this would be the path to any MCP server
    server_path = "example_server_explained.py"

    try:
        # Step 1: Connect
        print("\n1. Connecting to server...")
        await client.connect(server_path)

        # Step 2: List tools
        print("\n2. Listing available tools...")
        tools = await client.list_tools()

        print(f"\n   Found {len(tools)} tools:")
        for tool in tools:
            print(f"   - {tool['name']}: {tool['description']}")

        # Step 3: Call tools
        print("\n3. Calling tools...")

        # Call 'add' tool
        print("\n   Calling add(5, 3)...")
        result = await client.call_tool("add", {"a": 5, "b": 3})
        print(f"   Result: {result}")

        # Call 'multiply' tool
        print("\n   Calling multiply(4, 7)...")
        result = await client.call_tool("multiply", {"a": 4, "b": 7})
        print(f"   Result: {result}")

        # Call 'get_weather' tool
        print("\n   Calling get_weather('New York')...")
        result = await client.call_tool("get_weather", {"city": "New York"})
        print(f"   Result: {result}")

    finally:
        # Step 4: Disconnect
        print("\n4. Disconnecting...")
        await client.disconnect()

    print("\n" + "=" * 60)
    print("DEMONSTRATION COMPLETE")
    print("=" * 60)


# ============================================================================
# THE COMPLETE FLOW WITH JSON-RPC MESSAGES
# ============================================================================
"""
Here's what happens at the protocol level:

1. CLIENT SPAWNS SERVER:
   subprocess.Popen(["python", "example_server_explained.py"])

2. CLIENT SENDS INITIALIZE:
   stdin -> {
     "jsonrpc": "2.0",
     "id": 1,
     "method": "initialize",
     "params": {
       "protocolVersion": "2024-11-05",
       "capabilities": {},
       "clientInfo": {"name": "example-client"}
     }
   }

3. SERVER RESPONDS:
   stdout <- {
     "jsonrpc": "2.0",
     "id": 1,
     "result": {
       "protocolVersion": "2024-11-05",
       "capabilities": {"tools": {}},
       "serverInfo": {"name": "example-calculator-server"}
     }
   }

4. CLIENT REQUESTS TOOL LIST:
   stdin -> {
     "jsonrpc": "2.0",
     "id": 2,
     "method": "tools/list"
   }

5. SERVER SENDS TOOLS:
   stdout <- {
     "jsonrpc": "2.0",
     "id": 2,
     "result": {
       "tools": [
         {
           "name": "add",
           "description": "Add two numbers together",
           "inputSchema": {"type": "object", "properties": {...}}
         },
         ...
       ]
     }
   }

6. CLIENT CALLS TOOL:
   stdin -> {
     "jsonrpc": "2.0",
     "id": 3,
     "method": "tools/call",
     "params": {
       "name": "add",
       "arguments": {"a": 5, "b": 3}
     }
   }

7. SERVER EXECUTES AND RESPONDS:
   stdout <- {
     "jsonrpc": "2.0",
     "id": 3,
     "result": {
       "content": [{
         "type": "text",
         "text": "{\"operation\":\"add\",\"result\":8}"
       }]
     }
   }
"""


if __name__ == "__main__":
    asyncio.run(main())
