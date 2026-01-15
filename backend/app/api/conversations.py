"""Conversations API endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional
from pydantic import BaseModel
from datetime import datetime

from ..database import get_db, ConversationDB, MessageDB, CustomerDB

router = APIRouter()


class ConversationCreate(BaseModel):
    customer_id: Optional[str] = None
    channel: str = "web"
    subject: Optional[str] = None
    org_id: str = "default"


class ConversationUpdate(BaseModel):
    status: Optional[str] = None
    subject: Optional[str] = None
    summary: Optional[str] = None
    sentiment_score: Optional[float] = None


class ConversationResponse(BaseModel):
    id: str
    org_id: str
    customer_id: Optional[str]
    status: str
    channel: str
    subject: Optional[str]
    summary: Optional[str]
    sentiment_score: Optional[float]
    started_at: datetime
    ended_at: Optional[datetime]
    message_count: int = 0

    class Config:
        from_attributes = True


@router.post("/", response_model=ConversationResponse)
async def create_conversation(
    data: ConversationCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new conversation."""
    conversation = ConversationDB(
        org_id=data.org_id,
        customer_id=data.customer_id,
        channel=data.channel,
        subject=data.subject,
        status="active",
    )
    db.add(conversation)
    await db.commit()
    await db.refresh(conversation)

    return ConversationResponse(
        id=conversation.id,
        org_id=conversation.org_id,
        customer_id=conversation.customer_id,
        status=conversation.status,
        channel=conversation.channel,
        subject=conversation.subject,
        summary=conversation.summary,
        sentiment_score=conversation.sentiment_score,
        started_at=conversation.started_at,
        ended_at=conversation.ended_at,
        message_count=0,
    )


@router.get("/")
async def list_conversations(
    org_id: str = "default",
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """List conversations with optional filtering."""
    query = select(ConversationDB).where(ConversationDB.org_id == org_id)

    if status:
        query = query.where(ConversationDB.status == status)

    query = query.order_by(ConversationDB.started_at.desc()).limit(limit).offset(offset)

    result = await db.execute(query)
    conversations = result.scalars().all()

    # Get message counts
    response = []
    for conv in conversations:
        count_result = await db.execute(
            select(func.count(MessageDB.id)).where(MessageDB.conversation_id == conv.id)
        )
        message_count = count_result.scalar() or 0

        response.append({
            "id": conv.id,
            "org_id": conv.org_id,
            "customer_id": conv.customer_id,
            "status": conv.status,
            "channel": conv.channel,
            "subject": conv.subject,
            "summary": conv.summary,
            "sentiment_score": conv.sentiment_score,
            "started_at": conv.started_at.isoformat() if conv.started_at else None,
            "ended_at": conv.ended_at.isoformat() if conv.ended_at else None,
            "message_count": message_count,
        })

    return response


@router.get("/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific conversation with messages."""
    result = await db.execute(
        select(ConversationDB).where(ConversationDB.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Get messages
    messages_result = await db.execute(
        select(MessageDB)
        .where(MessageDB.conversation_id == conversation_id)
        .order_by(MessageDB.created_at)
    )
    messages = messages_result.scalars().all()

    return {
        "id": conversation.id,
        "org_id": conversation.org_id,
        "customer_id": conversation.customer_id,
        "status": conversation.status,
        "channel": conversation.channel,
        "subject": conversation.subject,
        "summary": conversation.summary,
        "sentiment_score": conversation.sentiment_score,
        "started_at": conversation.started_at.isoformat() if conversation.started_at else None,
        "ended_at": conversation.ended_at.isoformat() if conversation.ended_at else None,
        "messages": [
            {
                "id": msg.id,
                "role": msg.role,
                "content": msg.content,
                "tool_calls": msg.tool_calls,
                "created_at": msg.created_at.isoformat() if msg.created_at else None,
            }
            for msg in messages
        ],
    }


@router.patch("/{conversation_id}")
async def update_conversation(
    conversation_id: str,
    data: ConversationUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a conversation."""
    result = await db.execute(
        select(ConversationDB).where(ConversationDB.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    if data.status:
        conversation.status = data.status
        if data.status in ["resolved", "closed"]:
            conversation.ended_at = datetime.utcnow()
    if data.subject:
        conversation.subject = data.subject
    if data.summary:
        conversation.summary = data.summary
    if data.sentiment_score is not None:
        conversation.sentiment_score = data.sentiment_score

    await db.commit()
    await db.refresh(conversation)

    return {
        "id": conversation.id,
        "status": conversation.status,
        "message": "Conversation updated successfully",
    }


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete a conversation and its messages."""
    result = await db.execute(
        select(ConversationDB).where(ConversationDB.id == conversation_id)
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Delete messages first
    await db.execute(
        MessageDB.__table__.delete().where(MessageDB.conversation_id == conversation_id)
    )

    # Delete conversation
    await db.delete(conversation)
    await db.commit()

    return {"message": "Conversation deleted successfully"}
