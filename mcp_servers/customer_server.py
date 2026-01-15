"""Customer Management MCP Server."""
import asyncio
import json
from typing import Optional, List, Dict, Any
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize server
server = Server("customer-server")

# Backend API URL
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")


@server.list_tools()
async def list_tools() -> List[Tool]:
    """List available tools."""
    return [
        Tool(
            name="get_customer",
            description="Get customer information by ID or email",
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "Customer ID"
                    },
                    "email": {
                        "type": "string",
                        "description": "Customer email"
                    }
                }
            }
        ),
        Tool(
            name="get_customer_history",
            description="Get customer's conversation and ticket history",
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "Customer ID"
                    },
                    "include_conversations": {
                        "type": "boolean",
                        "description": "Include conversation history"
                    },
                    "include_tickets": {
                        "type": "boolean",
                        "description": "Include ticket history"
                    }
                },
                "required": ["customer_id"]
            }
        ),
        Tool(
            name="update_customer",
            description="Update customer information",
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "Customer ID"
                    },
                    "name": {
                        "type": "string",
                        "description": "Customer name"
                    },
                    "phone": {
                        "type": "string",
                        "description": "Phone number"
                    },
                    "metadata": {
                        "type": "object",
                        "description": "Additional metadata"
                    }
                },
                "required": ["customer_id"]
            }
        ),
        Tool(
            name="check_order_status",
            description="Check the status of a customer's order",
            inputSchema={
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "Order ID to check"
                    },
                    "customer_id": {
                        "type": "string",
                        "description": "Customer ID to look up orders"
                    }
                }
            }
        ),
        Tool(
            name="get_customer_orders",
            description="Get all orders for a customer",
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "Customer ID"
                    },
                    "status": {
                        "type": "string",
                        "description": "Filter by order status"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Max results"
                    }
                },
                "required": ["customer_id"]
            }
        ),
        Tool(
            name="get_customer_subscription",
            description="Get customer's subscription/membership details",
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "Customer ID"
                    }
                },
                "required": ["customer_id"]
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle tool calls."""

    if name == "get_customer":
        result = await get_customer(
            customer_id=arguments.get("customer_id"),
            email=arguments.get("email")
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "get_customer_history":
        result = await get_customer_history(
            customer_id=arguments.get("customer_id", ""),
            include_conversations=arguments.get("include_conversations", True),
            include_tickets=arguments.get("include_tickets", True)
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "update_customer":
        result = await update_customer(
            customer_id=arguments.get("customer_id", ""),
            name=arguments.get("name"),
            phone=arguments.get("phone"),
            metadata=arguments.get("metadata")
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "check_order_status":
        result = await check_order_status(
            order_id=arguments.get("order_id"),
            customer_id=arguments.get("customer_id")
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "get_customer_orders":
        result = await get_customer_orders(
            customer_id=arguments.get("customer_id", ""),
            status=arguments.get("status"),
            limit=arguments.get("limit", 10)
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "get_customer_subscription":
        result = await get_customer_subscription(
            customer_id=arguments.get("customer_id", "")
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    return [TextContent(type="text", text=json.dumps({"error": f"Unknown tool: {name}"}))]


async def get_customer(
    customer_id: Optional[str] = None,
    email: Optional[str] = None
) -> Dict:
    """Get customer information."""
    # In production, this would query the database via the backend API
    # For now, return mock data
    return {
        "customer_id": customer_id or "cust_001",
        "email": email or "customer@example.com",
        "name": "John Smith",
        "phone": "+1-555-123-4567",
        "account_status": "active",
        "membership_tier": "premium",
        "created_at": "2024-01-15T10:30:00Z",
        "total_orders": 15,
        "lifetime_value": 1250.00,
        "preferences": {
            "language": "en",
            "notifications": True,
            "newsletter": True
        }
    }


async def get_customer_history(
    customer_id: str,
    include_conversations: bool = True,
    include_tickets: bool = True
) -> Dict:
    """Get customer's interaction history."""
    result = {
        "customer_id": customer_id,
    }

    if include_conversations:
        result["recent_conversations"] = [
            {
                "id": "conv_001",
                "subject": "Product inquiry",
                "status": "resolved",
                "started_at": "2025-01-10T14:30:00Z",
                "message_count": 5
            },
            {
                "id": "conv_002",
                "subject": "Shipping question",
                "status": "resolved",
                "started_at": "2025-01-08T09:15:00Z",
                "message_count": 3
            }
        ]

    if include_tickets:
        result["recent_tickets"] = [
            {
                "id": "TKT-001",
                "subject": "Refund request",
                "status": "resolved",
                "priority": "medium",
                "created_at": "2025-01-05T11:00:00Z"
            }
        ]

    result["satisfaction_score"] = 4.5
    result["total_interactions"] = 12

    return result


async def update_customer(
    customer_id: str,
    name: Optional[str] = None,
    phone: Optional[str] = None,
    metadata: Optional[Dict] = None
) -> Dict:
    """Update customer information."""
    updates = {}
    if name:
        updates["name"] = name
    if phone:
        updates["phone"] = phone
    if metadata:
        updates["metadata"] = metadata

    return {
        "status": "updated",
        "customer_id": customer_id,
        "updates": updates,
        "message": "Customer information updated successfully"
    }


async def check_order_status(
    order_id: Optional[str] = None,
    customer_id: Optional[str] = None
) -> Dict:
    """Check order status."""
    # Mock order data
    return {
        "order_id": order_id or "ORD-12345",
        "customer_id": customer_id,
        "status": "shipped",
        "status_history": [
            {"status": "placed", "timestamp": "2025-01-10T10:00:00Z"},
            {"status": "confirmed", "timestamp": "2025-01-10T10:05:00Z"},
            {"status": "processing", "timestamp": "2025-01-10T14:00:00Z"},
            {"status": "shipped", "timestamp": "2025-01-11T09:00:00Z"},
        ],
        "tracking_number": "1Z999AA10123456784",
        "carrier": "UPS",
        "estimated_delivery": "2025-01-15",
        "items": [
            {"name": "Product A", "quantity": 2, "price": 29.99},
            {"name": "Product B", "quantity": 1, "price": 49.99}
        ],
        "total": 109.97,
        "shipping_address": {
            "city": "New York",
            "state": "NY",
            "country": "USA"
        }
    }


async def get_customer_orders(
    customer_id: str,
    status: Optional[str] = None,
    limit: int = 10
) -> Dict:
    """Get customer's orders."""
    return {
        "customer_id": customer_id,
        "orders": [
            {
                "order_id": "ORD-12345",
                "status": "shipped",
                "total": 109.97,
                "item_count": 3,
                "created_at": "2025-01-10T10:00:00Z"
            },
            {
                "order_id": "ORD-12344",
                "status": "delivered",
                "total": 75.50,
                "item_count": 2,
                "created_at": "2025-01-05T15:30:00Z"
            },
            {
                "order_id": "ORD-12340",
                "status": "delivered",
                "total": 199.99,
                "item_count": 1,
                "created_at": "2024-12-20T09:00:00Z"
            }
        ],
        "total_orders": 15,
        "total_spent": 1250.00
    }


async def get_customer_subscription(customer_id: str) -> Dict:
    """Get customer's subscription details."""
    return {
        "customer_id": customer_id,
        "subscription": {
            "plan": "Premium",
            "status": "active",
            "started_at": "2024-06-01T00:00:00Z",
            "current_period_end": "2025-02-01T00:00:00Z",
            "price": 19.99,
            "billing_cycle": "monthly",
            "features": [
                "Priority support",
                "Free shipping",
                "Early access to sales",
                "Exclusive discounts"
            ],
            "next_billing_date": "2025-02-01",
            "payment_method": "Visa ending in 4242"
        },
        "usage": {
            "support_tickets_this_month": 2,
            "free_shipping_orders": 3
        }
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
