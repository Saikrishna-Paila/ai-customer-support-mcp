"""
Multi-Server MCP Client - Manages Multiple MCP Servers

This demonstrates how ONE client connects to MULTIPLE servers
and routes tool calls to the correct server.
"""

import asyncio
import json
import sys
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

from mcp import ClientSession
from mcp.client.stdio import stdio_client
from mcp import StdioServerParameters


# ============================================================================
# SERVER CONFIGURATION
# ============================================================================

@dataclass
class ServerConfig:
    """Configuration for an MCP server."""
    name: str           # Unique server identifier
    command: str        # Command to run (e.g., "python")
    args: List[str]     # Arguments (e.g., ["server.py"])
    description: str    # What this server does


# ============================================================================
# MULTI-SERVER MCP CLIENT
# ============================================================================

class MultiServerMCPClient:
    """
    MCP Client that manages connections to multiple servers.

    Key Data Structures:
    - sessions: Maps server_name → ClientSession
    - tools: Maps server_name → {tool_name: tool_info}
    - tool_to_server: Maps tool_name → server_name (for routing)
    """

    def __init__(self):
        # Server configurations
        self.server_configs: Dict[str, ServerConfig] = {}

        # Active sessions (one per server)
        self.sessions: Dict[str, ClientSession] = {}

        # Tools per server: {server_name: {tool_name: tool_info}}
        self.server_tools: Dict[str, Dict[str, Any]] = {}

        # Routing table: {tool_name: server_name}
        self.tool_to_server: Dict[str, str] = {}

        # Combined list of all tools (for Claude)
        self.all_tools: List[Dict] = []

    # ========================================================================
    # REGISTRATION
    # ========================================================================

    def register_server(self, config: ServerConfig) -> None:
        """
        Register a server configuration.

        This doesn't connect yet - just stores the config.
        Call connect_all() to actually connect.
        """
        self.server_configs[config.name] = config
        print(f"Registered server: {config.name} - {config.description}")

    # ========================================================================
    # CONNECTION MANAGEMENT
    # ========================================================================

    async def connect_all(self) -> None:
        """
        Connect to ALL registered servers.

        For each server:
        1. Spawn the server process
        2. Establish MCP session
        3. Get list of tools
        4. Build routing table
        """
        print("\n" + "=" * 60)
        print("CONNECTING TO ALL MCP SERVERS")
        print("=" * 60)

        for name, config in self.server_configs.items():
            try:
                await self._connect_server(name, config)
            except Exception as e:
                print(f"  ✗ Failed to connect to {name}: {e}")

        # Build combined tool list
        self._build_tool_list()

        print("\n" + "=" * 60)
        print(f"CONNECTED: {len(self.sessions)} servers, {len(self.all_tools)} tools")
        print("=" * 60)

    async def _connect_server(self, name: str, config: ServerConfig) -> None:
        """Connect to a single server."""
        print(f"\n  Connecting to: {name}")

        # Create server parameters
        server_params = StdioServerParameters(
            command=config.command,
            args=config.args,
            env=None
        )

        # Establish connection
        read_stream, write_stream = await stdio_client(server_params).__aenter__()

        # Create session
        session = ClientSession(read_stream, write_stream)
        await session.initialize()

        # Store session
        self.sessions[name] = session

        # Get tools from this server
        tools_result = await session.list_tools()

        # Store tools and build routing table
        self.server_tools[name] = {}

        for tool in tools_result.tools:
            tool_info = {
                "name": tool.name,
                "description": tool.description,
                "inputSchema": tool.inputSchema,
                "server": name  # Track which server owns this tool
            }

            # Store in server's tool dict
            self.server_tools[name][tool.name] = tool_info

            # Add to routing table
            self.tool_to_server[tool.name] = name

            print(f"    • {tool.name}")

        print(f"  ✓ {name}: {len(self.server_tools[name])} tools")

    def _build_tool_list(self) -> None:
        """Build combined list of all tools (for Claude API)."""
        self.all_tools = []

        for server_name, tools in self.server_tools.items():
            for tool_name, tool_info in tools.items():
                self.all_tools.append({
                    "name": tool_info["name"],
                    "description": tool_info["description"],
                    "input_schema": tool_info["inputSchema"]
                })

    # ========================================================================
    # TOOL DISCOVERY
    # ========================================================================

    def get_all_tools(self) -> List[Dict]:
        """
        Get all tools from all servers.

        This is what you send to Claude's API:
        claude.messages.create(tools=client.get_all_tools(), ...)
        """
        return self.all_tools

    def get_tools_by_server(self, server_name: str) -> List[Dict]:
        """Get tools for a specific server."""
        if server_name in self.server_tools:
            return list(self.server_tools[server_name].values())
        return []

    def which_server_has_tool(self, tool_name: str) -> Optional[str]:
        """Find which server provides a specific tool."""
        return self.tool_to_server.get(tool_name)

    def print_tool_registry(self) -> None:
        """Print the complete tool registry for debugging."""
        print("\n" + "=" * 60)
        print("TOOL REGISTRY")
        print("=" * 60)
        print(f"{'Tool Name':<30} {'Server':<20}")
        print("-" * 50)
        for tool_name, server_name in self.tool_to_server.items():
            print(f"{tool_name:<30} {server_name:<20}")
        print("=" * 60)

    # ========================================================================
    # TOOL EXECUTION
    # ========================================================================

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict:
        """
        Call a tool - automatically routes to the correct server.

        This is the magic! The client:
        1. Looks up which server has this tool
        2. Sends the request to that server
        3. Returns the result

        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments

        Returns:
            The tool result (parsed from JSON)
        """

        # Step 1: Find which server has this tool
        server_name = self.tool_to_server.get(tool_name)

        if not server_name:
            return {"error": f"Tool '{tool_name}' not found in any server"}

        # Step 2: Get the session for that server
        session = self.sessions.get(server_name)

        if not session:
            return {"error": f"Server '{server_name}' is not connected"}

        # Step 3: Call the tool on that server
        try:
            print(f"  Routing '{tool_name}' to server '{server_name}'")

            result = await session.call_tool(tool_name, arguments)

            # Parse result
            if result.content:
                content = result.content[0]
                if hasattr(content, 'text'):
                    return json.loads(content.text)

            return {"result": "success", "content": str(result.content)}

        except Exception as e:
            return {"error": f"Tool call failed: {str(e)}"}

    # ========================================================================
    # CLEANUP
    # ========================================================================

    async def disconnect_all(self) -> None:
        """Disconnect from all servers."""
        print("\nDisconnecting from all servers...")

        for name, session in self.sessions.items():
            try:
                # Close the session
                print(f"  Disconnecting: {name}")
            except Exception as e:
                print(f"  Error disconnecting {name}: {e}")

        self.sessions.clear()
        self.server_tools.clear()
        self.tool_to_server.clear()
        self.all_tools.clear()

        print("All servers disconnected")


# ============================================================================
# DEMONSTRATION
# ============================================================================

async def main():
    """
    Demonstrate multi-server MCP client.
    """

    # Create client
    client = MultiServerMCPClient()

    # Register multiple servers
    # In real use, these would be paths to your actual MCP servers

    client.register_server(ServerConfig(
        name="knowledge",
        command=sys.executable,
        args=["knowledge_server.py"],
        description="Knowledge base with RAG search"
    ))

    client.register_server(ServerConfig(
        name="ticket",
        command=sys.executable,
        args=["ticket_server.py"],
        description="Support ticket management"
    ))

    client.register_server(ServerConfig(
        name="customer",
        command=sys.executable,
        args=["customer_server.py"],
        description="Customer information"
    ))

    client.register_server(ServerConfig(
        name="email",
        command=sys.executable,
        args=["email_server.py"],
        description="Email notifications"
    ))

    try:
        # Connect to all servers
        await client.connect_all()

        # Print the tool registry
        client.print_tool_registry()

        # Show all tools (what you'd send to Claude)
        print("\n" + "=" * 60)
        print("ALL TOOLS (for Claude API)")
        print("=" * 60)
        for tool in client.get_all_tools():
            print(f"  • {tool['name']}: {tool['description'][:50]}...")

        # Demonstrate routing
        print("\n" + "=" * 60)
        print("TOOL CALL ROUTING DEMONSTRATION")
        print("=" * 60)

        # Call tools from different servers
        print("\n1. Calling 'search_knowledge' (should go to knowledge server):")
        result = await client.call_tool("search_knowledge", {"query": "password reset"})
        print(f"   Result: {result}")

        print("\n2. Calling 'create_ticket' (should go to ticket server):")
        result = await client.call_tool("create_ticket", {
            "subject": "Login issue",
            "description": "Cannot login",
            "priority": "high"
        })
        print(f"   Result: {result}")

        print("\n3. Calling 'get_customer' (should go to customer server):")
        result = await client.call_tool("get_customer", {"customer_id": "cust_001"})
        print(f"   Result: {result}")

    finally:
        await client.disconnect_all()


# ============================================================================
# HOW CLAUDE DESKTOP DOES IT
# ============================================================================
"""
Claude Desktop uses a similar pattern:

1. CONFIG FILE (claude_desktop_config.json):
   {
     "mcpServers": {
       "knowledge": {
         "command": "python",
         "args": ["/path/to/knowledge_server.py"]
       },
       "filesystem": {
         "command": "npx",
         "args": ["-y", "@anthropic/mcp-server-filesystem", "/path"]
       },
       "github": {
         "command": "npx",
         "args": ["-y", "@anthropic/mcp-server-github"]
       }
     }
   }

2. ON STARTUP:
   - Claude Desktop reads this config
   - Spawns each server as a subprocess
   - Connects to each via stdio
   - Gets tool lists from each
   - Builds unified tool registry

3. WHEN YOU CHAT:
   - All tools from all servers are available
   - When Claude wants to use a tool, Claude Desktop routes it
   - Results come back to Claude

4. THE USER SEES:
   - One unified interface
   - Tools from all servers appear as one set
   - No need to know which server provides which tool
"""


if __name__ == "__main__":
    asyncio.run(main())
