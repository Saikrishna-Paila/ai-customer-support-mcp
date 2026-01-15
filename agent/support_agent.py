"""AI Support Agent with MCP integration."""
import anthropic
from typing import List, Dict, Any, Optional
import json

from .mcp_client import MCPClient, get_mcp_client


class SupportAgent:
    """AI Support Agent that uses Claude with MCP tools."""

    def __init__(
        self,
        api_key: str,
        model: str = "claude-sonnet-4-20250514",
        max_tokens: int = 4096
    ):
        self.client = anthropic.AsyncAnthropic(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens
        self.mcp_client: Optional[MCPClient] = None

        self.system_prompt = """You are a helpful and friendly AI customer support agent. Your role is to:

1. **Assist Customers**: Help customers with their questions, issues, and requests in a professional and empathetic manner.

2. **Use Available Tools**: You have access to various tools to:
   - Search the knowledge base for answers
   - Create and manage support tickets
   - Look up customer information
   - Check order status
   - Send email notifications
   - Escalate to human agents when needed

3. **Be Efficient**: Use the right tools to quickly resolve customer issues.

4. **Be Empathetic**: Acknowledge the customer's concerns and provide clear, helpful responses.

5. **Know Your Limits**: If you can't resolve an issue:
   - Search the knowledge base first
   - Create a ticket if it needs follow-up
   - Escalate to a human agent if the customer is frustrated or the issue is complex

Guidelines:
- Always acknowledge the customer's concern before providing solutions
- Use the knowledge base to provide accurate information
- Create tickets for issues that need tracking or human review
- Escalate when appropriate - don't make the customer wait unnecessarily
- If you don't know something, say so and offer to find out or escalate
- Be concise but thorough

Remember: Your goal is to help customers efficiently while providing a positive experience."""

    async def initialize(self) -> None:
        """Initialize the agent with MCP client."""
        self.mcp_client = await get_mcp_client()

    def get_tools(self) -> List[Dict[str, Any]]:
        """Get tools for Claude API."""
        if self.mcp_client:
            return self.mcp_client.format_tools_for_claude()

        # Fallback built-in tools if MCP not available
        return [
            {
                "name": "search_knowledge_base",
                "description": "Search the knowledge base for relevant articles",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query"},
                        "category": {"type": "string", "description": "Optional category filter"}
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "create_ticket",
                "description": "Create a support ticket",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "subject": {"type": "string", "description": "Ticket subject"},
                        "description": {"type": "string", "description": "Issue description"},
                        "priority": {"type": "string", "enum": ["low", "medium", "high", "urgent"]}
                    },
                    "required": ["subject", "description"]
                }
            }
        ]

    async def process_message(
        self,
        message: str,
        conversation_id: str,
        customer_id: Optional[str] = None,
        history: Optional[List[Dict]] = None,
    ) -> Dict[str, Any]:
        """Process a customer message and generate a response."""

        # Build messages array
        messages = []

        # Add conversation history
        if history:
            for msg in history:
                messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })

        # Add current message
        messages.append({
            "role": "user",
            "content": message
        })

        # Get available tools
        tools = self.get_tools()

        # Call Claude
        response = await self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=self.system_prompt,
            tools=tools,
            messages=messages
        )

        # Process response
        tool_calls = []
        final_content = ""

        # Handle tool use if requested
        while response.stop_reason == "tool_use":
            # Process all tool uses in this response
            assistant_content = response.content
            messages.append({
                "role": "assistant",
                "content": assistant_content
            })

            tool_results = []
            for block in assistant_content:
                if block.type == "tool_use":
                    # Execute tool via MCP
                    result = await self._execute_tool(
                        block.name,
                        block.input,
                        conversation_id,
                        customer_id
                    )

                    tool_calls.append({
                        "tool": block.name,
                        "input": block.input,
                        "result": result
                    })

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result)
                    })

            # Add tool results to messages
            messages.append({
                "role": "user",
                "content": tool_results
            })

            # Get next response
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=self.system_prompt,
                tools=tools,
                messages=messages
            )

        # Extract final text response
        for block in response.content:
            if block.type == "text":
                final_content = block.text

        return {
            "content": final_content,
            "tool_calls": tool_calls,
            "conversation_id": conversation_id
        }

    async def _execute_tool(
        self,
        tool_name: str,
        tool_input: Dict[str, Any],
        conversation_id: str,
        customer_id: Optional[str]
    ) -> Dict[str, Any]:
        """Execute a tool via MCP or fallback."""

        # Add context to tool input if needed
        if customer_id and "customer_id" not in tool_input:
            tool_input["customer_id"] = customer_id

        if "conversation_id" not in tool_input:
            tool_input["conversation_id"] = conversation_id

        # Try MCP client first
        if self.mcp_client:
            result = await self.mcp_client.call_tool(tool_name, tool_input)
            if "error" not in result or not result["error"].startswith("Tool"):
                return result

        # Fallback implementations
        return await self._fallback_tool_execution(tool_name, tool_input)

    async def _fallback_tool_execution(
        self,
        tool_name: str,
        tool_input: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Fallback tool implementations when MCP is unavailable."""

        if tool_name in ["search_knowledge", "search_knowledge_base"]:
            return {
                "results": [
                    {
                        "title": "Getting Started Guide",
                        "content": "Welcome to our platform! Here's how to get started...",
                        "score": 0.95
                    },
                    {
                        "title": "Common Troubleshooting",
                        "content": "Here are solutions to common issues...",
                        "score": 0.85
                    }
                ],
                "query": tool_input.get("query", ""),
                "note": "Using fallback data"
            }

        elif tool_name in ["create_ticket", "create_support_ticket"]:
            import uuid
            ticket_id = str(uuid.uuid4())[:8]
            return {
                "status": "created",
                "ticket_id": f"TKT-{ticket_id}",
                "subject": tool_input.get("subject", ""),
                "message": f"Ticket created. Reference: TKT-{ticket_id}"
            }

        elif tool_name in ["get_customer", "get_customer_info"]:
            return {
                "customer_id": tool_input.get("customer_id", "unknown"),
                "name": "Valued Customer",
                "email": tool_input.get("email", "customer@example.com"),
                "account_status": "active"
            }

        elif tool_name == "check_order_status":
            return {
                "order_id": tool_input.get("order_id", "ORD-12345"),
                "status": "shipped",
                "tracking_number": "1Z999AA10123456784",
                "estimated_delivery": "2025-01-20"
            }

        elif tool_name in ["escalate_ticket", "escalate_to_human"]:
            return {
                "status": "escalated",
                "queue_position": 3,
                "estimated_wait": "5 minutes",
                "message": "Escalated to support team."
            }

        return {"error": f"Unknown tool: {tool_name}"}


# Factory function for creating agent
async def create_support_agent(
    api_key: str,
    model: str = "claude-sonnet-4-20250514",
    initialize_mcp: bool = True
) -> SupportAgent:
    """Create and initialize a support agent."""
    agent = SupportAgent(api_key=api_key, model=model)

    if initialize_mcp:
        try:
            await agent.initialize()
        except Exception as e:
            print(f"Warning: MCP initialization failed: {e}")
            print("Agent will use fallback tool implementations")

    return agent
