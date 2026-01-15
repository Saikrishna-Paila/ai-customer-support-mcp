"""Analytics API endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from datetime import datetime, timedelta
from typing import Optional

from ..database import get_db, ConversationDB, MessageDB, TicketDB, KBArticleDB

router = APIRouter()


@router.get("/dashboard")
async def get_dashboard_stats(
    org_id: str = "default",
    days: int = 30,
    db: AsyncSession = Depends(get_db)
):
    """Get dashboard statistics."""
    since = datetime.utcnow() - timedelta(days=days)

    # Total conversations
    conv_result = await db.execute(
        select(func.count(ConversationDB.id)).where(
            ConversationDB.org_id == org_id,
            ConversationDB.started_at >= since
        )
    )
    total_conversations = conv_result.scalar() or 0

    # Active conversations
    active_result = await db.execute(
        select(func.count(ConversationDB.id)).where(
            ConversationDB.org_id == org_id,
            ConversationDB.status == "active"
        )
    )
    active_conversations = active_result.scalar() or 0

    # Resolved conversations
    resolved_result = await db.execute(
        select(func.count(ConversationDB.id)).where(
            ConversationDB.org_id == org_id,
            ConversationDB.status == "resolved",
            ConversationDB.started_at >= since
        )
    )
    resolved_conversations = resolved_result.scalar() or 0

    # Total messages
    msg_result = await db.execute(
        select(func.count(MessageDB.id))
        .join(ConversationDB)
        .where(
            ConversationDB.org_id == org_id,
            MessageDB.created_at >= since
        )
    )
    total_messages = msg_result.scalar() or 0

    # Total tickets
    ticket_result = await db.execute(
        select(func.count(TicketDB.id)).where(
            TicketDB.org_id == org_id,
            TicketDB.created_at >= since
        )
    )
    total_tickets = ticket_result.scalar() or 0

    # Open tickets
    open_tickets_result = await db.execute(
        select(func.count(TicketDB.id)).where(
            TicketDB.org_id == org_id,
            TicketDB.status == "open"
        )
    )
    open_tickets = open_tickets_result.scalar() or 0

    # Escalated tickets
    escalated_result = await db.execute(
        select(func.count(TicketDB.id)).where(
            TicketDB.org_id == org_id,
            TicketDB.status == "escalated"
        )
    )
    escalated_tickets = escalated_result.scalar() or 0

    # Average sentiment
    sentiment_result = await db.execute(
        select(func.avg(ConversationDB.sentiment_score)).where(
            ConversationDB.org_id == org_id,
            ConversationDB.sentiment_score.isnot(None),
            ConversationDB.started_at >= since
        )
    )
    avg_sentiment = sentiment_result.scalar()

    # Resolution rate
    resolution_rate = (resolved_conversations / total_conversations * 100) if total_conversations > 0 else 0

    return {
        "period_days": days,
        "conversations": {
            "total": total_conversations,
            "active": active_conversations,
            "resolved": resolved_conversations,
            "resolution_rate": round(resolution_rate, 1),
        },
        "messages": {
            "total": total_messages,
            "avg_per_conversation": round(total_messages / total_conversations, 1) if total_conversations > 0 else 0,
        },
        "tickets": {
            "total": total_tickets,
            "open": open_tickets,
            "escalated": escalated_tickets,
        },
        "sentiment": {
            "average": round(avg_sentiment, 2) if avg_sentiment else None,
        },
    }


@router.get("/conversations/daily")
async def get_daily_conversations(
    org_id: str = "default",
    days: int = 30,
    db: AsyncSession = Depends(get_db)
):
    """Get daily conversation counts."""
    since = datetime.utcnow() - timedelta(days=days)

    result = await db.execute(
        select(
            func.date(ConversationDB.started_at).label("date"),
            func.count(ConversationDB.id).label("count")
        )
        .where(
            ConversationDB.org_id == org_id,
            ConversationDB.started_at >= since
        )
        .group_by(func.date(ConversationDB.started_at))
        .order_by(func.date(ConversationDB.started_at))
    )

    return [
        {"date": str(row.date), "count": row.count}
        for row in result.fetchall()
    ]


@router.get("/tickets/by-status")
async def get_tickets_by_status(
    org_id: str = "default",
    db: AsyncSession = Depends(get_db)
):
    """Get ticket counts by status."""
    result = await db.execute(
        select(
            TicketDB.status,
            func.count(TicketDB.id).label("count")
        )
        .where(TicketDB.org_id == org_id)
        .group_by(TicketDB.status)
    )

    return {row.status: row.count for row in result.fetchall()}


@router.get("/tickets/by-priority")
async def get_tickets_by_priority(
    org_id: str = "default",
    db: AsyncSession = Depends(get_db)
):
    """Get ticket counts by priority."""
    result = await db.execute(
        select(
            TicketDB.priority,
            func.count(TicketDB.id).label("count")
        )
        .where(TicketDB.org_id == org_id)
        .group_by(TicketDB.priority)
    )

    return {row.priority: row.count for row in result.fetchall()}


@router.get("/tickets/by-category")
async def get_tickets_by_category(
    org_id: str = "default",
    db: AsyncSession = Depends(get_db)
):
    """Get ticket counts by category."""
    result = await db.execute(
        select(
            TicketDB.category,
            func.count(TicketDB.id).label("count")
        )
        .where(TicketDB.org_id == org_id, TicketDB.category.isnot(None))
        .group_by(TicketDB.category)
    )

    return {row.category: row.count for row in result.fetchall()}


@router.get("/knowledge/popular")
async def get_popular_articles(
    org_id: str = "default",
    limit: int = 10,
    db: AsyncSession = Depends(get_db)
):
    """Get most viewed knowledge base articles."""
    result = await db.execute(
        select(KBArticleDB)
        .where(KBArticleDB.org_id == org_id, KBArticleDB.is_published == True)
        .order_by(KBArticleDB.view_count.desc())
        .limit(limit)
    )
    articles = result.scalars().all()

    return [
        {
            "id": a.id,
            "title": a.title,
            "category": a.category,
            "view_count": a.view_count,
            "helpful_count": a.helpful_count,
        }
        for a in articles
    ]


@router.get("/response-times")
async def get_response_times(
    org_id: str = "default",
    days: int = 30,
    db: AsyncSession = Depends(get_db)
):
    """Get average response times (placeholder for more complex calculation)."""
    # In production, calculate actual response times from message timestamps
    return {
        "avg_first_response_seconds": 2.5,  # AI responds in ~2.5 seconds
        "avg_resolution_minutes": 5.0,
        "period_days": days,
    }


@router.get("/channels")
async def get_conversations_by_channel(
    org_id: str = "default",
    days: int = 30,
    db: AsyncSession = Depends(get_db)
):
    """Get conversation counts by channel."""
    since = datetime.utcnow() - timedelta(days=days)

    result = await db.execute(
        select(
            ConversationDB.channel,
            func.count(ConversationDB.id).label("count")
        )
        .where(
            ConversationDB.org_id == org_id,
            ConversationDB.started_at >= since
        )
        .group_by(ConversationDB.channel)
    )

    return {row.channel: row.count for row in result.fetchall()}
