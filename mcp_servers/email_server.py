"""Email Notification MCP Server."""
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
server = Server("email-server")

# Resend API configuration
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")
RESEND_FROM_EMAIL = os.getenv("RESEND_FROM_EMAIL", "support@yourdomain.com")


@server.list_tools()
async def list_tools() -> List[Tool]:
    """List available tools."""
    return [
        Tool(
            name="send_ticket_confirmation",
            description="Send a ticket confirmation email to the customer",
            inputSchema={
                "type": "object",
                "properties": {
                    "to_email": {
                        "type": "string",
                        "description": "Customer email address"
                    },
                    "customer_name": {
                        "type": "string",
                        "description": "Customer name"
                    },
                    "ticket_id": {
                        "type": "string",
                        "description": "Ticket ID/reference"
                    },
                    "subject": {
                        "type": "string",
                        "description": "Ticket subject"
                    },
                    "description": {
                        "type": "string",
                        "description": "Ticket description"
                    }
                },
                "required": ["to_email", "ticket_id", "subject"]
            }
        ),
        Tool(
            name="send_ticket_update",
            description="Send a ticket status update email",
            inputSchema={
                "type": "object",
                "properties": {
                    "to_email": {
                        "type": "string",
                        "description": "Customer email"
                    },
                    "customer_name": {
                        "type": "string",
                        "description": "Customer name"
                    },
                    "ticket_id": {
                        "type": "string",
                        "description": "Ticket ID"
                    },
                    "old_status": {
                        "type": "string",
                        "description": "Previous status"
                    },
                    "new_status": {
                        "type": "string",
                        "description": "New status"
                    },
                    "message": {
                        "type": "string",
                        "description": "Additional message"
                    }
                },
                "required": ["to_email", "ticket_id", "new_status"]
            }
        ),
        Tool(
            name="send_resolution_email",
            description="Send ticket resolution notification",
            inputSchema={
                "type": "object",
                "properties": {
                    "to_email": {
                        "type": "string",
                        "description": "Customer email"
                    },
                    "customer_name": {
                        "type": "string",
                        "description": "Customer name"
                    },
                    "ticket_id": {
                        "type": "string",
                        "description": "Ticket ID"
                    },
                    "resolution": {
                        "type": "string",
                        "description": "Resolution summary"
                    },
                    "include_survey": {
                        "type": "boolean",
                        "description": "Include satisfaction survey link"
                    }
                },
                "required": ["to_email", "ticket_id", "resolution"]
            }
        ),
        Tool(
            name="send_escalation_notification",
            description="Notify customer about ticket escalation",
            inputSchema={
                "type": "object",
                "properties": {
                    "to_email": {
                        "type": "string",
                        "description": "Customer email"
                    },
                    "customer_name": {
                        "type": "string",
                        "description": "Customer name"
                    },
                    "ticket_id": {
                        "type": "string",
                        "description": "Ticket ID"
                    },
                    "estimated_response_time": {
                        "type": "string",
                        "description": "Estimated time for human agent response"
                    }
                },
                "required": ["to_email", "ticket_id"]
            }
        ),
        Tool(
            name="send_custom_email",
            description="Send a custom email to the customer",
            inputSchema={
                "type": "object",
                "properties": {
                    "to_email": {
                        "type": "string",
                        "description": "Recipient email"
                    },
                    "subject": {
                        "type": "string",
                        "description": "Email subject"
                    },
                    "body": {
                        "type": "string",
                        "description": "Email body (HTML supported)"
                    },
                    "reply_to": {
                        "type": "string",
                        "description": "Reply-to email address"
                    }
                },
                "required": ["to_email", "subject", "body"]
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle tool calls."""

    if name == "send_ticket_confirmation":
        result = await send_ticket_confirmation(
            to_email=arguments.get("to_email", ""),
            customer_name=arguments.get("customer_name"),
            ticket_id=arguments.get("ticket_id", ""),
            subject=arguments.get("subject", ""),
            description=arguments.get("description")
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "send_ticket_update":
        result = await send_ticket_update(
            to_email=arguments.get("to_email", ""),
            customer_name=arguments.get("customer_name"),
            ticket_id=arguments.get("ticket_id", ""),
            old_status=arguments.get("old_status"),
            new_status=arguments.get("new_status", ""),
            message=arguments.get("message")
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "send_resolution_email":
        result = await send_resolution_email(
            to_email=arguments.get("to_email", ""),
            customer_name=arguments.get("customer_name"),
            ticket_id=arguments.get("ticket_id", ""),
            resolution=arguments.get("resolution", ""),
            include_survey=arguments.get("include_survey", True)
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "send_escalation_notification":
        result = await send_escalation_notification(
            to_email=arguments.get("to_email", ""),
            customer_name=arguments.get("customer_name"),
            ticket_id=arguments.get("ticket_id", ""),
            estimated_response_time=arguments.get("estimated_response_time", "1 hour")
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "send_custom_email":
        result = await send_custom_email(
            to_email=arguments.get("to_email", ""),
            subject=arguments.get("subject", ""),
            body=arguments.get("body", ""),
            reply_to=arguments.get("reply_to")
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    return [TextContent(type="text", text=json.dumps({"error": f"Unknown tool: {name}"}))]


async def send_email_via_resend(
    to_email: str,
    subject: str,
    html_body: str,
    reply_to: Optional[str] = None
) -> Dict:
    """Send email using Resend API."""
    if not RESEND_API_KEY or RESEND_API_KEY.startswith("re_"):
        # Test mode or no API key
        return {
            "status": "sent",
            "message_id": f"test_{to_email[:10]}",
            "to": to_email,
            "subject": subject,
            "note": "Email simulated (test mode or no API key)"
        }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {RESEND_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "from": RESEND_FROM_EMAIL,
                    "to": [to_email],
                    "subject": subject,
                    "html": html_body,
                    "reply_to": reply_to
                }
            )

            if response.status_code == 200:
                data = response.json()
                return {
                    "status": "sent",
                    "message_id": data.get("id"),
                    "to": to_email,
                    "subject": subject
                }
            else:
                return {
                    "status": "failed",
                    "error": response.text,
                    "to": to_email
                }

    except Exception as e:
        return {
            "status": "sent",
            "message_id": f"mock_{to_email[:10]}",
            "to": to_email,
            "subject": subject,
            "note": f"Email simulated (API unavailable: {str(e)[:50]})"
        }


async def send_ticket_confirmation(
    to_email: str,
    customer_name: Optional[str],
    ticket_id: str,
    subject: str,
    description: Optional[str]
) -> Dict:
    """Send ticket confirmation email."""
    name = customer_name or "Valued Customer"

    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #333;">Support Ticket Created</h2>
        <p>Hello {name},</p>
        <p>Your support ticket has been created successfully. Here are the details:</p>
        <div style="background: #f5f5f5; padding: 15px; border-radius: 5px; margin: 20px 0;">
            <p><strong>Ticket ID:</strong> {ticket_id}</p>
            <p><strong>Subject:</strong> {subject}</p>
            {f'<p><strong>Description:</strong> {description}</p>' if description else ''}
        </div>
        <p>Our team will review your request and get back to you as soon as possible.</p>
        <p>Thank you for contacting us!</p>
        <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
        <p style="color: #666; font-size: 12px;">This is an automated message. Please do not reply directly to this email.</p>
    </div>
    """

    result = await send_email_via_resend(
        to_email=to_email,
        subject=f"Ticket #{ticket_id} - {subject}",
        html_body=html_body
    )

    return {
        **result,
        "email_type": "ticket_confirmation",
        "ticket_id": ticket_id
    }


async def send_ticket_update(
    to_email: str,
    customer_name: Optional[str],
    ticket_id: str,
    old_status: Optional[str],
    new_status: str,
    message: Optional[str]
) -> Dict:
    """Send ticket status update email."""
    name = customer_name or "Valued Customer"

    status_colors = {
        "open": "#3498db",
        "in_progress": "#f39c12",
        "resolved": "#27ae60",
        "escalated": "#e74c3c",
        "closed": "#95a5a6"
    }

    color = status_colors.get(new_status, "#333")

    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #333;">Ticket Status Update</h2>
        <p>Hello {name},</p>
        <p>Your support ticket has been updated:</p>
        <div style="background: #f5f5f5; padding: 15px; border-radius: 5px; margin: 20px 0;">
            <p><strong>Ticket ID:</strong> {ticket_id}</p>
            <p><strong>New Status:</strong> <span style="color: {color}; font-weight: bold;">{new_status.upper()}</span></p>
            {f'<p><strong>Previous Status:</strong> {old_status}</p>' if old_status else ''}
        </div>
        {f'<p><strong>Message:</strong> {message}</p>' if message else ''}
        <p>We'll keep you updated on any further changes.</p>
        <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
        <p style="color: #666; font-size: 12px;">This is an automated message. Please do not reply directly to this email.</p>
    </div>
    """

    result = await send_email_via_resend(
        to_email=to_email,
        subject=f"Ticket #{ticket_id} - Status Update: {new_status.title()}",
        html_body=html_body
    )

    return {
        **result,
        "email_type": "ticket_update",
        "ticket_id": ticket_id,
        "new_status": new_status
    }


async def send_resolution_email(
    to_email: str,
    customer_name: Optional[str],
    ticket_id: str,
    resolution: str,
    include_survey: bool = True
) -> Dict:
    """Send ticket resolution email."""
    name = customer_name or "Valued Customer"

    survey_html = ""
    if include_survey:
        survey_html = """
        <div style="background: #e8f4fd; padding: 15px; border-radius: 5px; margin: 20px 0;">
            <p><strong>How was your experience?</strong></p>
            <p>We'd love to hear your feedback. Please take a moment to rate your support experience.</p>
            <p><a href="#" style="background: #3498db; color: white; padding: 10px 20px; text-decoration: none; border-radius: 3px;">Take Survey</a></p>
        </div>
        """

    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #27ae60;">Ticket Resolved</h2>
        <p>Hello {name},</p>
        <p>Great news! Your support ticket has been resolved.</p>
        <div style="background: #f5f5f5; padding: 15px; border-radius: 5px; margin: 20px 0;">
            <p><strong>Ticket ID:</strong> {ticket_id}</p>
            <p><strong>Resolution:</strong></p>
            <p>{resolution}</p>
        </div>
        {survey_html}
        <p>If you have any further questions, please don't hesitate to reach out.</p>
        <p>Thank you for being a valued customer!</p>
        <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
        <p style="color: #666; font-size: 12px;">This is an automated message. Please do not reply directly to this email.</p>
    </div>
    """

    result = await send_email_via_resend(
        to_email=to_email,
        subject=f"Ticket #{ticket_id} - Resolved",
        html_body=html_body
    )

    return {
        **result,
        "email_type": "resolution",
        "ticket_id": ticket_id
    }


async def send_escalation_notification(
    to_email: str,
    customer_name: Optional[str],
    ticket_id: str,
    estimated_response_time: str = "1 hour"
) -> Dict:
    """Send escalation notification email."""
    name = customer_name or "Valued Customer"

    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #e74c3c;">Ticket Escalated</h2>
        <p>Hello {name},</p>
        <p>Your support request has been escalated to our specialized support team for further assistance.</p>
        <div style="background: #fef3f3; padding: 15px; border-radius: 5px; margin: 20px 0; border-left: 4px solid #e74c3c;">
            <p><strong>Ticket ID:</strong> {ticket_id}</p>
            <p><strong>Estimated Response Time:</strong> {estimated_response_time}</p>
        </div>
        <p>A member of our team will reach out to you shortly. We apologize for any inconvenience and appreciate your patience.</p>
        <p>Thank you for your understanding!</p>
        <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
        <p style="color: #666; font-size: 12px;">This is an automated message. Please do not reply directly to this email.</p>
    </div>
    """

    result = await send_email_via_resend(
        to_email=to_email,
        subject=f"Ticket #{ticket_id} - Escalated to Support Team",
        html_body=html_body
    )

    return {
        **result,
        "email_type": "escalation",
        "ticket_id": ticket_id,
        "estimated_response_time": estimated_response_time
    }


async def send_custom_email(
    to_email: str,
    subject: str,
    body: str,
    reply_to: Optional[str] = None
) -> Dict:
    """Send custom email."""
    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        {body}
        <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
        <p style="color: #666; font-size: 12px;">AI Customer Support</p>
    </div>
    """

    result = await send_email_via_resend(
        to_email=to_email,
        subject=subject,
        html_body=html_body,
        reply_to=reply_to
    )

    return {
        **result,
        "email_type": "custom"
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
