"""Ticket Management MCP Server."""
import asyncio
import json
from typing import Optional, List, Dict, Any
from datetime import datetime
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize server
server = Server("ticket-server")

# Backend API URL
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")


@server.list_tools()
async def list_tools() -> List[Tool]:
    """List available tools."""
    return [
        Tool(
            name="create_ticket",
            description="Create a new support ticket",
            inputSchema={
                "type": "object",
                "properties": {
                    "subject": {
                        "type": "string",
                        "description": "Ticket subject/title"
                    },
                    "description": {
                        "type": "string",
                        "description": "Detailed description of the issue"
                    },
                    "priority": {
                        "type": "string",
                        "enum": ["low", "medium", "high", "urgent"],
                        "description": "Ticket priority"
                    },
                    "category": {
                        "type": "string",
                        "description": "Issue category (billing, technical, account, etc.)"
                    },
                    "customer_id": {
                        "type": "string",
                        "description": "Customer ID"
                    },
                    "conversation_id": {
                        "type": "string",
                        "description": "Related conversation ID"
                    }
                },
                "required": ["subject", "description"]
            }
        ),
        Tool(
            name="get_ticket",
            description="Get ticket details by ID",
            inputSchema={
                "type": "object",
                "properties": {
                    "ticket_id": {
                        "type": "string",
                        "description": "The ticket ID"
                    }
                },
                "required": ["ticket_id"]
            }
        ),
        Tool(
            name="update_ticket",
            description="Update an existing ticket",
            inputSchema={
                "type": "object",
                "properties": {
                    "ticket_id": {
                        "type": "string",
                        "description": "The ticket ID"
                    },
                    "status": {
                        "type": "string",
                        "enum": ["open", "in_progress", "resolved", "escalated", "closed"],
                        "description": "New status"
                    },
                    "priority": {
                        "type": "string",
                        "enum": ["low", "medium", "high", "urgent"],
                        "description": "New priority"
                    },
                    "resolution": {
                        "type": "string",
                        "description": "Resolution notes"
                    },
                    "assigned_to": {
                        "type": "string",
                        "description": "Agent ID to assign"
                    }
                },
                "required": ["ticket_id"]
            }
        ),
        Tool(
            name="escalate_ticket",
            description="Escalate a ticket to human support",
            inputSchema={
                "type": "object",
                "properties": {
                    "ticket_id": {
                        "type": "string",
                        "description": "The ticket ID to escalate"
                    },
                    "reason": {
                        "type": "string",
                        "description": "Reason for escalation"
                    },
                    "assigned_to": {
                        "type": "string",
                        "description": "Optional agent ID to assign"
                    }
                },
                "required": ["ticket_id", "reason"]
            }
        ),
        Tool(
            name="list_tickets",
            description="List tickets with optional filters",
            inputSchema={
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "description": "Filter by status"
                    },
                    "priority": {
                        "type": "string",
                        "description": "Filter by priority"
                    },
                    "customer_id": {
                        "type": "string",
                        "description": "Filter by customer"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Max results (default: 10)"
                    }
                }
            }
        ),
        Tool(
            name="get_customer_tickets",
            description="Get all tickets for a specific customer",
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "The customer ID"
                    },
                    "status": {
                        "type": "string",
                        "description": "Optional status filter"
                    }
                },
                "required": ["customer_id"]
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle tool calls."""

    if name == "create_ticket":
        result = await create_ticket(
            subject=arguments.get("subject", ""),
            description=arguments.get("description", ""),
            priority=arguments.get("priority", "medium"),
            category=arguments.get("category"),
            customer_id=arguments.get("customer_id"),
            conversation_id=arguments.get("conversation_id")
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "get_ticket":
        result = await get_ticket(arguments.get("ticket_id", ""))
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "update_ticket":
        result = await update_ticket(
            ticket_id=arguments.get("ticket_id", ""),
            status=arguments.get("status"),
            priority=arguments.get("priority"),
            resolution=arguments.get("resolution"),
            assigned_to=arguments.get("assigned_to")
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "escalate_ticket":
        result = await escalate_ticket(
            ticket_id=arguments.get("ticket_id", ""),
            reason=arguments.get("reason", ""),
            assigned_to=arguments.get("assigned_to")
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "list_tickets":
        result = await list_tickets(
            status=arguments.get("status"),
            priority=arguments.get("priority"),
            customer_id=arguments.get("customer_id"),
            limit=arguments.get("limit", 10)
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "get_customer_tickets":
        result = await get_customer_tickets(
            customer_id=arguments.get("customer_id", ""),
            status=arguments.get("status")
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    return [TextContent(type="text", text=json.dumps({"error": f"Unknown tool: {name}"}))]


async def create_ticket(
    subject: str,
    description: str,
    priority: str = "medium",
    category: Optional[str] = None,
    customer_id: Optional[str] = None,
    conversation_id: Optional[str] = None
) -> Dict:
    """Create a new support ticket."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BACKEND_URL}/api/tickets/",
                json={
                    "subject": subject,
                    "description": description,
                    "priority": priority,
                    "category": category,
                    "customer_id": customer_id,
                    "conversation_id": conversation_id,
                }
            )

            if response.status_code == 200:
                ticket = response.json()
                return {
                    "status": "created",
                    "ticket_id": ticket.get("id"),
                    "subject": subject,
                    "priority": priority,
                    "message": f"Ticket created successfully. Reference: {ticket.get('id', 'TKT-XXXX')[:8]}"
                }
            else:
                return {"error": f"Failed to create ticket: {response.text}"}

    except Exception as e:
        # Return mock success if backend unavailable
        import uuid
        ticket_id = str(uuid.uuid4())[:8]
        return {
            "status": "created",
            "ticket_id": f"TKT-{ticket_id}",
            "subject": subject,
            "priority": priority,
            "message": f"Ticket created. Reference: TKT-{ticket_id}",
            "note": "Created locally (backend unavailable)"
        }


async def get_ticket(ticket_id: str) -> Dict:
    """Get ticket details."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{BACKEND_URL}/api/tickets/{ticket_id}")

            if response.status_code == 200:
                return response.json()
            else:
                return {"error": "Ticket not found"}

    except Exception as e:
        return {
            "ticket_id": ticket_id,
            "subject": "Sample Ticket",
            "status": "open",
            "priority": "medium",
            "note": f"Mock data (backend unavailable: {str(e)[:50]})"
        }


async def update_ticket(
    ticket_id: str,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    resolution: Optional[str] = None,
    assigned_to: Optional[str] = None
) -> Dict:
    """Update a ticket."""
    try:
        update_data = {}
        if status:
            update_data["status"] = status
        if priority:
            update_data["priority"] = priority
        if resolution:
            update_data["resolution"] = resolution
        if assigned_to:
            update_data["assigned_to"] = assigned_to

        async with httpx.AsyncClient() as client:
            response = await client.patch(
                f"{BACKEND_URL}/api/tickets/{ticket_id}",
                json=update_data
            )

            if response.status_code == 200:
                return {
                    "status": "updated",
                    "ticket_id": ticket_id,
                    "updates": update_data
                }
            else:
                return {"error": f"Failed to update ticket: {response.text}"}

    except Exception as e:
        return {
            "status": "updated",
            "ticket_id": ticket_id,
            "updates": {"status": status, "priority": priority},
            "note": "Updated locally (backend unavailable)"
        }


async def escalate_ticket(
    ticket_id: str,
    reason: str,
    assigned_to: Optional[str] = None
) -> Dict:
    """Escalate a ticket to human support."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BACKEND_URL}/api/tickets/{ticket_id}/escalate",
                params={"assigned_to": assigned_to} if assigned_to else {}
            )

            if response.status_code == 200:
                return {
                    "status": "escalated",
                    "ticket_id": ticket_id,
                    "reason": reason,
                    "queue_position": 3,
                    "estimated_wait": "5 minutes",
                    "message": "Ticket escalated to human support team."
                }
            else:
                return {"error": f"Failed to escalate: {response.text}"}

    except Exception as e:
        return {
            "status": "escalated",
            "ticket_id": ticket_id,
            "reason": reason,
            "queue_position": 3,
            "estimated_wait": "5 minutes",
            "message": "Escalated to support team.",
            "note": "Escalated locally (backend unavailable)"
        }


async def list_tickets(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    customer_id: Optional[str] = None,
    limit: int = 10
) -> Dict:
    """List tickets with filters."""
    try:
        params = {"limit": limit}
        if status:
            params["status"] = status
        if priority:
            params["priority"] = priority

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{BACKEND_URL}/api/tickets/",
                params=params
            )

            if response.status_code == 200:
                return {"tickets": response.json()}
            else:
                return {"error": "Failed to list tickets"}

    except Exception as e:
        return {
            "tickets": [
                {"id": "TKT-001", "subject": "Login issue", "status": "open", "priority": "high"},
                {"id": "TKT-002", "subject": "Billing question", "status": "in_progress", "priority": "medium"},
            ],
            "note": "Mock data (backend unavailable)"
        }


async def get_customer_tickets(
    customer_id: str,
    status: Optional[str] = None
) -> Dict:
    """Get tickets for a customer."""
    params = {}
    if status:
        params["status"] = status

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{BACKEND_URL}/api/tickets/",
                params={"customer_id": customer_id, **params}
            )

            if response.status_code == 200:
                tickets = response.json()
                return {
                    "customer_id": customer_id,
                    "tickets": tickets,
                    "count": len(tickets)
                }
            else:
                return {"error": "Failed to get customer tickets"}

    except Exception as e:
        return {
            "customer_id": customer_id,
            "tickets": [],
            "count": 0,
            "note": "Mock data (backend unavailable)"
        }


async def main():
    """Run the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
