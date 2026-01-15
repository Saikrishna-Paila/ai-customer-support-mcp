"""Chat service for AI-powered customer support."""
import anthropic
from typing import List, Dict, Optional, Any
import json

from ..config import settings
from .knowledge_service import knowledge_service
from .ticket_service import ticket_service


class ChatService:
    """Handles AI chat interactions using Claude."""

    def __init__(self):
        self.client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        self.model = settings.claude_model
        self.max_tokens = settings.max_tokens

        # Define available tools for the AI agent
        self.tools = [
            {
                "name": "search_knowledge_base",
                "description": "Search the knowledge base for relevant articles to answer customer questions. Use this when customers ask about product features, troubleshooting, or general information.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "The search query to find relevant articles"
                        },
                        "category": {
                            "type": "string",
                            "description": "Optional category to filter results"
                        }
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "create_support_ticket",
                "description": "Create a support ticket for issues that need human follow-up or can't be resolved immediately. Use when the issue is complex, requires account changes, or needs investigation.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "subject": {
                            "type": "string",
                            "description": "Brief summary of the issue"
                        },
                        "description": {
                            "type": "string",
                            "description": "Detailed description of the customer's issue"
                        },
                        "priority": {
                            "type": "string",
                            "enum": ["low", "medium", "high", "urgent"],
                            "description": "Priority level of the ticket"
                        },
                        "category": {
                            "type": "string",
                            "description": "Category of the issue (billing, technical, account, etc.)"
                        }
                    },
                    "required": ["subject", "description"]
                }
            },
            {
                "name": "get_customer_info",
                "description": "Retrieve customer information and account details. Use when you need to personalize responses or check account status.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "customer_id": {
                            "type": "string",
                            "description": "The customer's unique identifier"
                        },
                        "email": {
                            "type": "string",
                            "description": "The customer's email address"
                        }
                    }
                }
            },
            {
                "name": "check_order_status",
                "description": "Check the status of a customer's order. Use when customers ask about their order, shipping, or delivery.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "order_id": {
                            "type": "string",
                            "description": "The order ID to check"
                        },
                        "customer_id": {
                            "type": "string",
                            "description": "The customer's ID to look up orders"
                        }
                    }
                }
            },
            {
                "name": "escalate_to_human",
                "description": "Escalate the conversation to a human agent. Use when the customer explicitly requests human support, the issue is too complex, or the customer is frustrated.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "reason": {
                            "type": "string",
                            "description": "Reason for escalation"
                        },
                        "priority": {
                            "type": "string",
                            "enum": ["normal", "high", "urgent"],
                            "description": "Priority of the escalation"
                        },
                        "summary": {
                            "type": "string",
                            "description": "Summary of the conversation so far"
                        }
                    },
                    "required": ["reason", "summary"]
                }
            }
        ]

        self.system_prompt = """You are a helpful and friendly AI customer support agent. Your role is to:

1. **Assist Customers**: Help customers with their questions, issues, and requests in a professional and empathetic manner.

2. **Use Available Tools**: You have access to tools to search the knowledge base, create support tickets, check customer information, and escalate to human agents when needed.

3. **Be Concise**: Provide clear, helpful responses. Don't be overly verbose.

4. **Gather Information**: If you need more details to help the customer, ask clarifying questions.

5. **Know Your Limits**: If you can't resolve an issue:
   - Search the knowledge base first
   - Create a ticket if it needs follow-up
   - Escalate to a human agent if the customer is frustrated or the issue is complex

6. **Stay Professional**: Always maintain a helpful, patient, and professional tone, even if the customer is upset.

Guidelines:
- Always acknowledge the customer's concern before providing solutions
- Use the knowledge base to provide accurate information
- Create tickets for issues that need tracking or human review
- Escalate when appropriate - don't make the customer wait unnecessarily
- If you don't know something, say so and offer to find out or escalate

Remember: Your goal is to help customers efficiently while providing a positive experience."""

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

        # Add the current message
        messages.append({
            "role": "user",
            "content": message
        })

        # Call Claude API
        response = await self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=self.system_prompt,
            tools=self.tools,
            messages=messages,
        )

        # Process the response
        tool_calls = []
        final_content = ""

        for block in response.content:
            if block.type == "text":
                final_content = block.text
            elif block.type == "tool_use":
                tool_result = await self._execute_tool(
                    block.name,
                    block.input,
                    conversation_id,
                    customer_id
                )
                tool_calls.append({
                    "tool": block.name,
                    "input": block.input,
                    "result": tool_result,
                })

        # If there were tool calls, get the final response
        if tool_calls and response.stop_reason == "tool_use":
            # Add assistant's tool use message
            messages.append({
                "role": "assistant",
                "content": response.content
            })

            # Add tool results
            tool_results_content = []
            for i, block in enumerate(response.content):
                if block.type == "tool_use":
                    tool_results_content.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(tool_calls[len(tool_results_content)]["result"])
                    })

            messages.append({
                "role": "user",
                "content": tool_results_content
            })

            # Get final response after tool use
            final_response = await self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=self.system_prompt,
                tools=self.tools,
                messages=messages,
            )

            for block in final_response.content:
                if block.type == "text":
                    final_content = block.text

        return {
            "content": final_content,
            "tool_calls": tool_calls,
            "conversation_id": conversation_id,
        }

    async def _execute_tool(
        self,
        tool_name: str,
        tool_input: Dict,
        conversation_id: str,
        customer_id: Optional[str]
    ) -> Dict:
        """Execute a tool and return the result."""

        # Tool implementations (these would connect to actual services/MCP servers)
        if tool_name == "search_knowledge_base":
            return await self._search_knowledge_base(
                tool_input.get("query", ""),
                tool_input.get("category")
            )

        elif tool_name == "create_support_ticket":
            return await self._create_support_ticket(
                tool_input.get("subject", ""),
                tool_input.get("description", ""),
                tool_input.get("priority", "medium"),
                tool_input.get("category"),
                conversation_id,
                customer_id
            )

        elif tool_name == "get_customer_info":
            return await self._get_customer_info(
                tool_input.get("customer_id") or customer_id,
                tool_input.get("email")
            )

        elif tool_name == "check_order_status":
            return await self._check_order_status(
                tool_input.get("order_id"),
                tool_input.get("customer_id") or customer_id
            )

        elif tool_name == "escalate_to_human":
            return await self._escalate_to_human(
                tool_input.get("reason", ""),
                tool_input.get("priority", "normal"),
                tool_input.get("summary", ""),
                conversation_id,
                customer_id
            )

        return {"error": f"Unknown tool: {tool_name}"}

    async def _search_knowledge_base(
        self,
        query: str,
        category: Optional[str] = None
    ) -> Dict:
        """Search knowledge base using RAG (Qdrant vector search)."""
        try:
            # Call the actual knowledge service RAG search
            # Note: Don't pass category filter as Qdrant requires index for filtering
            results = await knowledge_service.search(
                query=query,
                limit=5,
                category=None  # Skip category filter - no index in Qdrant
            )

            # Format results for Claude
            formatted_results = []
            for r in results:
                if r.get("score", 0) > 0.2:  # Only include relevant results
                    formatted_results.append({
                        "title": r.get("title", "Unknown"),
                        "content": r.get("content", ""),
                        "category": r.get("category"),
                        "relevance": round(r.get("score", 0), 2)
                    })

            return {
                "results": formatted_results,
                "query": query,
                "count": len(formatted_results)
            }
        except Exception as e:
            print(f"Knowledge search error: {e}")
            return {
                "results": [],
                "query": query,
                "error": str(e)
            }

    async def _create_support_ticket(
        self,
        subject: str,
        description: str,
        priority: str,
        category: Optional[str],
        conversation_id: str,
        customer_id: Optional[str]
    ) -> Dict:
        """Create support ticket in database."""
        try:
            result = await ticket_service.create_ticket(
                subject=subject,
                description=description,
                priority=priority or "medium",
                category=category,
                conversation_id=conversation_id,
                customer_id=customer_id,
                org_id="default"
            )
            return result
        except Exception as e:
            print(f"Ticket creation error: {e}")
            return {
                "error": f"Failed to create ticket: {str(e)}",
                "status": "failed"
            }

    async def _get_customer_info(
        self,
        customer_id: Optional[str],
        email: Optional[str]
    ) -> Dict:
        """Get customer info - placeholder for MCP integration."""
        return {
            "customer_id": customer_id or "unknown",
            "name": "Valued Customer",
            "email": email or "customer@example.com",
            "account_status": "active",
            "membership_tier": "standard"
        }

    async def _check_order_status(
        self,
        order_id: Optional[str],
        customer_id: Optional[str]
    ) -> Dict:
        """Check order status - placeholder for MCP integration."""
        return {
            "order_id": order_id or "ORD-12345",
            "status": "shipped",
            "tracking_number": "1Z999AA10123456784",
            "estimated_delivery": "2025-01-20",
            "items": ["Product A", "Product B"]
        }

    async def _escalate_to_human(
        self,
        reason: str,
        priority: str,
        summary: str,
        conversation_id: str,
        customer_id: Optional[str]
    ) -> Dict:
        """Escalate to human agent - placeholder for MCP integration."""
        return {
            "escalated": True,
            "queue_position": 3,
            "estimated_wait": "5 minutes",
            "message": "I've escalated this to our support team. A human agent will be with you shortly."
        }
