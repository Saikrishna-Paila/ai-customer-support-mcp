"""WebSocket chat endpoint for real-time messaging."""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Dict, List
import json
import asyncio

from ..database import get_db, ConversationDB, MessageDB, CustomerDB
from ..services.chat_service import ChatService
from ..services.memory_service import MemoryService
from ..services.conversation_service import conversation_service

router = APIRouter()

# Store active connections
active_connections: Dict[str, List[WebSocket]] = {}


class ConnectionManager:
    """Manages WebSocket connections."""

    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, conversation_id: str):
        await websocket.accept()
        if conversation_id not in self.active_connections:
            self.active_connections[conversation_id] = []
        self.active_connections[conversation_id].append(websocket)

    def disconnect(self, websocket: WebSocket, conversation_id: str):
        if conversation_id in self.active_connections:
            self.active_connections[conversation_id].remove(websocket)
            if not self.active_connections[conversation_id]:
                del self.active_connections[conversation_id]

    async def send_message(self, message: dict, conversation_id: str):
        if conversation_id in self.active_connections:
            for connection in self.active_connections[conversation_id]:
                await connection.send_json(message)


manager = ConnectionManager()


@router.websocket("/chat/{conversation_id}")
async def websocket_chat(
    websocket: WebSocket,
    conversation_id: str,
):
    """WebSocket endpoint for real-time chat."""
    await manager.connect(websocket, conversation_id)

    # Initialize services
    chat_service = ChatService()
    memory_service = MemoryService()

    try:
        # Send connection confirmation
        await websocket.send_json({
            "type": "connected",
            "conversation_id": conversation_id,
            "message": "Connected to AI Support Agent"
        })

        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)

            user_message = message_data.get("content", "")
            customer_id = message_data.get("customer_id")

            if not user_message:
                continue

            # Send user message acknowledgment
            await websocket.send_json({
                "type": "message",
                "role": "user",
                "content": user_message,
            })

            # Send typing indicator
            await websocket.send_json({
                "type": "typing",
                "status": True
            })

            try:
                # Ensure conversation exists in PostgreSQL
                await conversation_service.get_or_create_conversation(
                    conversation_id=conversation_id,
                    customer_id=customer_id,
                    channel="web"
                )

                # Get conversation history from memory
                history = await memory_service.get_conversation_history(conversation_id)

                # Process message with AI agent
                response = await chat_service.process_message(
                    message=user_message,
                    conversation_id=conversation_id,
                    customer_id=customer_id,
                    history=history,
                )

                # Save to memory (Redis - for quick context)
                await memory_service.add_message(conversation_id, "user", user_message)
                await memory_service.add_message(conversation_id, "assistant", response["content"])

                # Save to PostgreSQL (for persistence and analytics)
                await conversation_service.add_message(
                    conversation_id=conversation_id,
                    role="user",
                    content=user_message
                )
                await conversation_service.add_message(
                    conversation_id=conversation_id,
                    role="assistant",
                    content=response["content"],
                    tool_calls=response.get("tool_calls")
                )

                # Stop typing indicator
                await websocket.send_json({
                    "type": "typing",
                    "status": False
                })

                # Send AI response
                await websocket.send_json({
                    "type": "message",
                    "role": "assistant",
                    "content": response["content"],
                    "tool_calls": response.get("tool_calls", []),
                })

            except Exception as e:
                # Stop typing and send error
                await websocket.send_json({
                    "type": "typing",
                    "status": False
                })
                await websocket.send_json({
                    "type": "error",
                    "message": f"Error processing message: {str(e)}"
                })

    except WebSocketDisconnect:
        manager.disconnect(websocket, conversation_id)
        print(f"Client disconnected from conversation {conversation_id}")
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(websocket, conversation_id)


@router.get("/conversations/{conversation_id}/history")
async def get_chat_history(
    conversation_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get chat history for a conversation."""
    result = await db.execute(
        select(MessageDB)
        .where(MessageDB.conversation_id == conversation_id)
        .order_by(MessageDB.created_at)
    )
    messages = result.scalars().all()

    return [
        {
            "id": msg.id,
            "role": msg.role,
            "content": msg.content,
            "tool_calls": msg.tool_calls,
            "created_at": msg.created_at.isoformat() if msg.created_at else None,
        }
        for msg in messages
    ]
