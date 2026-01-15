"""MCP Client for connecting to MCP servers."""
import asyncio
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from contextlib import asynccontextmanager
import subprocess
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


@dataclass
class MCPServerConfig:
    """Configuration for an MCP server."""
    name: str
    command: str
    args: List[str]
    env: Optional[Dict[str, str]] = None


class MCPClient:
    """Client for managing connections to multiple MCP servers."""

    def __init__(self):
        self.servers: Dict[str, MCPServerConfig] = {}
        self.sessions: Dict[str, ClientSession] = {}
        self.tools: Dict[str, Dict[str, Any]] = {}  # server_name -> {tool_name: tool_info}

    def register_server(self, config: MCPServerConfig) -> None:
        """Register an MCP server configuration."""
        self.servers[config.name] = config

    async def connect_all(self) -> None:
        """Connect to all registered MCP servers."""
        for name, config in self.servers.items():
            try:
                await self._connect_server(name, config)
                print(f"Connected to MCP server: {name}")
            except Exception as e:
                print(f"Failed to connect to {name}: {e}")

    async def _connect_server(self, name: str, config: MCPServerConfig) -> None:
        """Connect to a single MCP server."""
        server_params = StdioServerParameters(
            command=config.command,
            args=config.args,
            env=config.env
        )

        # Create stdio transport
        transport = await stdio_client(server_params)
        session = ClientSession(transport[0], transport[1])

        # Initialize session
        await session.initialize()

        # Store session
        self.sessions[name] = session

        # Get available tools
        tools_result = await session.list_tools()
        self.tools[name] = {
            tool.name: {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.inputSchema,
                "server": name
            }
            for tool in tools_result.tools
        }

    async def disconnect_all(self) -> None:
        """Disconnect from all MCP servers."""
        for name, session in self.sessions.items():
            try:
                await session.close()
                print(f"Disconnected from: {name}")
            except Exception as e:
                print(f"Error disconnecting from {name}: {e}")

        self.sessions.clear()
        self.tools.clear()

    def get_all_tools(self) -> List[Dict[str, Any]]:
        """Get all available tools from all connected servers."""
        all_tools = []
        for server_tools in self.tools.values():
            all_tools.extend(server_tools.values())
        return all_tools

    def get_tool_server(self, tool_name: str) -> Optional[str]:
        """Find which server provides a specific tool."""
        for server_name, tools in self.tools.items():
            if tool_name in tools:
                return server_name
        return None

    async def call_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Call a tool on the appropriate MCP server."""
        server_name = self.get_tool_server(tool_name)

        if not server_name:
            return {"error": f"Tool '{tool_name}' not found in any connected server"}

        if server_name not in self.sessions:
            return {"error": f"Server '{server_name}' is not connected"}

        session = self.sessions[server_name]

        try:
            result = await session.call_tool(tool_name, arguments)

            # Parse result content
            if result.content:
                content = result.content[0]
                if hasattr(content, 'text'):
                    return json.loads(content.text)
                return {"result": str(content)}

            return {"error": "No result returned"}

        except Exception as e:
            return {"error": f"Tool call failed: {str(e)}"}

    def format_tools_for_claude(self) -> List[Dict[str, Any]]:
        """Format tools in Claude's expected format."""
        claude_tools = []

        for server_tools in self.tools.values():
            for tool_info in server_tools.values():
                claude_tools.append({
                    "name": tool_info["name"],
                    "description": tool_info["description"],
                    "input_schema": tool_info["input_schema"]
                })

        return claude_tools


class MCPClientManager:
    """Context manager for MCP client lifecycle."""

    def __init__(self):
        self.client = MCPClient()

    async def __aenter__(self) -> MCPClient:
        """Set up MCP client with all servers."""
        # Register default servers
        base_path = "/Users/saikrishnapaila/Downloads/AI_projects/12-AI-Projects-2025/05-ai-customer-support"

        self.client.register_server(MCPServerConfig(
            name="knowledge",
            command=sys.executable,
            args=[f"{base_path}/mcp_servers/knowledge_server.py"]
        ))

        self.client.register_server(MCPServerConfig(
            name="ticket",
            command=sys.executable,
            args=[f"{base_path}/mcp_servers/ticket_server.py"]
        ))

        self.client.register_server(MCPServerConfig(
            name="customer",
            command=sys.executable,
            args=[f"{base_path}/mcp_servers/customer_server.py"]
        ))

        self.client.register_server(MCPServerConfig(
            name="email",
            command=sys.executable,
            args=[f"{base_path}/mcp_servers/email_server.py"]
        ))

        await self.client.connect_all()
        return self.client

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Clean up MCP connections."""
        await self.client.disconnect_all()


# Singleton instance for the application
_mcp_client: Optional[MCPClient] = None


async def get_mcp_client() -> MCPClient:
    """Get or create the MCP client singleton."""
    global _mcp_client

    if _mcp_client is None:
        _mcp_client = MCPClient()

        # Register servers (paths will be resolved at runtime)
        import os
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        _mcp_client.register_server(MCPServerConfig(
            name="knowledge",
            command=sys.executable,
            args=[f"{base_path}/mcp_servers/knowledge_server.py"]
        ))

        _mcp_client.register_server(MCPServerConfig(
            name="ticket",
            command=sys.executable,
            args=[f"{base_path}/mcp_servers/ticket_server.py"]
        ))

        _mcp_client.register_server(MCPServerConfig(
            name="customer",
            command=sys.executable,
            args=[f"{base_path}/mcp_servers/customer_server.py"]
        ))

        _mcp_client.register_server(MCPServerConfig(
            name="email",
            command=sys.executable,
            args=[f"{base_path}/mcp_servers/email_server.py"]
        ))

        await _mcp_client.connect_all()

    return _mcp_client


async def shutdown_mcp_client() -> None:
    """Shutdown the MCP client singleton."""
    global _mcp_client

    if _mcp_client is not None:
        await _mcp_client.disconnect_all()
        _mcp_client = None
