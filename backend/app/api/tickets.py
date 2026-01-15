"""Support tickets API endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime

from ..database import get_db, TicketDB, ConversationDB

router = APIRouter()


class TicketCreate(BaseModel):
    subject: str
    description: Optional[str] = None
    priority: str = "medium"
    category: Optional[str] = None
    customer_id: Optional[str] = None
    conversation_id: Optional[str] = None
    org_id: str = "default"


class TicketUpdate(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None
    category: Optional[str] = None
    assigned_to: Optional[str] = None
    resolution: Optional[str] = None


class TicketResponse(BaseModel):
    id: str
    org_id: str
    subject: str
    description: Optional[str]
    status: str
    priority: str
    category: Optional[str]
    customer_id: Optional[str]
    conversation_id: Optional[str]
    assigned_to: Optional[str]
    resolution: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]
    resolved_at: Optional[datetime]

    class Config:
        from_attributes = True


@router.post("/", response_model=TicketResponse)
async def create_ticket(
    data: TicketCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new support ticket."""
    ticket = TicketDB(
        org_id=data.org_id,
        subject=data.subject,
        description=data.description,
        priority=data.priority,
        category=data.category,
        customer_id=data.customer_id,
        conversation_id=data.conversation_id,
        status="open",
    )
    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)

    return TicketResponse(
        id=ticket.id,
        org_id=ticket.org_id,
        subject=ticket.subject,
        description=ticket.description,
        status=ticket.status,
        priority=ticket.priority,
        category=ticket.category,
        customer_id=ticket.customer_id,
        conversation_id=ticket.conversation_id,
        assigned_to=ticket.assigned_to,
        resolution=ticket.resolution,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
        resolved_at=ticket.resolved_at,
    )


@router.get("/")
async def list_tickets(
    org_id: str = "default",
    status: Optional[str] = None,
    priority: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """List tickets with optional filtering."""
    query = select(TicketDB).where(TicketDB.org_id == org_id)

    if status:
        query = query.where(TicketDB.status == status)
    if priority:
        query = query.where(TicketDB.priority == priority)
    if category:
        query = query.where(TicketDB.category == category)

    query = query.order_by(TicketDB.created_at.desc()).limit(limit).offset(offset)

    result = await db.execute(query)
    tickets = result.scalars().all()

    return [
        {
            "id": t.id,
            "org_id": t.org_id,
            "subject": t.subject,
            "description": t.description,
            "status": t.status,
            "priority": t.priority,
            "category": t.category,
            "customer_id": t.customer_id,
            "conversation_id": t.conversation_id,
            "assigned_to": t.assigned_to,
            "created_at": t.created_at.isoformat() if t.created_at else None,
            "updated_at": t.updated_at.isoformat() if t.updated_at else None,
        }
        for t in tickets
    ]


@router.get("/{ticket_id}")
async def get_ticket(
    ticket_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific ticket."""
    result = await db.execute(
        select(TicketDB).where(TicketDB.id == ticket_id)
    )
    ticket = result.scalar_one_or_none()

    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    return {
        "id": ticket.id,
        "org_id": ticket.org_id,
        "subject": ticket.subject,
        "description": ticket.description,
        "status": ticket.status,
        "priority": ticket.priority,
        "category": ticket.category,
        "customer_id": ticket.customer_id,
        "conversation_id": ticket.conversation_id,
        "assigned_to": ticket.assigned_to,
        "resolution": ticket.resolution,
        "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
        "updated_at": ticket.updated_at.isoformat() if ticket.updated_at else None,
        "resolved_at": ticket.resolved_at.isoformat() if ticket.resolved_at else None,
    }


@router.patch("/{ticket_id}")
async def update_ticket(
    ticket_id: str,
    data: TicketUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a ticket."""
    result = await db.execute(
        select(TicketDB).where(TicketDB.id == ticket_id)
    )
    ticket = result.scalar_one_or_none()

    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    if data.status:
        ticket.status = data.status
        if data.status in ["resolved", "closed"]:
            ticket.resolved_at = datetime.utcnow()
    if data.priority:
        ticket.priority = data.priority
    if data.category:
        ticket.category = data.category
    if data.assigned_to:
        ticket.assigned_to = data.assigned_to
    if data.resolution:
        ticket.resolution = data.resolution

    await db.commit()
    await db.refresh(ticket)

    return {
        "id": ticket.id,
        "status": ticket.status,
        "message": "Ticket updated successfully",
    }


@router.post("/{ticket_id}/escalate")
async def escalate_ticket(
    ticket_id: str,
    assigned_to: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """Escalate a ticket to human support."""
    result = await db.execute(
        select(TicketDB).where(TicketDB.id == ticket_id)
    )
    ticket = result.scalar_one_or_none()

    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket.status = "escalated"
    ticket.priority = "high"
    if assigned_to:
        ticket.assigned_to = assigned_to

    await db.commit()
    await db.refresh(ticket)

    return {
        "id": ticket.id,
        "status": ticket.status,
        "message": "Ticket escalated successfully",
    }


@router.delete("/{ticket_id}")
async def delete_ticket(
    ticket_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete a ticket."""
    result = await db.execute(
        select(TicketDB).where(TicketDB.id == ticket_id)
    )
    ticket = result.scalar_one_or_none()

    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    await db.delete(ticket)
    await db.commit()

    return {"message": "Ticket deleted successfully"}
