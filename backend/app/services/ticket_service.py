"""Ticket service for creating and managing support tickets."""
from typing import Optional, Dict
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select
import uuid

from ..config import settings
from ..database import TicketDB


class TicketService:
    """Service for managing support tickets."""

    def __init__(self):
        self.engine = None
        self.async_session = None

    def _get_session(self):
        """Get or create database session."""
        if self.engine is None:
            self.engine = create_async_engine(settings.database_url)
            self.async_session = sessionmaker(
                self.engine, class_=AsyncSession, expire_on_commit=False
            )
        return self.async_session

    async def create_ticket(
        self,
        subject: str,
        description: str,
        priority: str = "medium",
        category: Optional[str] = None,
        conversation_id: Optional[str] = None,
        customer_id: Optional[str] = None,
        org_id: str = "default"
    ) -> Dict:
        """Create a new support ticket."""
        session_factory = self._get_session()

        async with session_factory() as session:
            ticket_id = str(uuid.uuid4())

            ticket = TicketDB(
                id=ticket_id,
                org_id=org_id,
                subject=subject,
                description=description,
                priority=priority,
                category=category,
                conversation_id=None,  # Skip to avoid FK issues
                customer_id=None,  # Skip to avoid FK issues
                status="open"
            )

            session.add(ticket)
            await session.commit()
            await session.refresh(ticket)

            return {
                "ticket_id": ticket.id,
                "status": "created",
                "subject": ticket.subject,
                "priority": ticket.priority,
                "category": ticket.category,
                "message": f"Support ticket created successfully. Your ticket ID is {ticket.id[:8].upper()}."
            }

    async def get_ticket(self, ticket_id: str) -> Optional[Dict]:
        """Get a ticket by ID."""
        session_factory = self._get_session()

        async with session_factory() as session:
            result = await session.execute(
                select(TicketDB).where(TicketDB.id == ticket_id)
            )
            ticket = result.scalar_one_or_none()

            if not ticket:
                return None

            return {
                "ticket_id": ticket.id,
                "subject": ticket.subject,
                "description": ticket.description,
                "status": ticket.status,
                "priority": ticket.priority,
                "category": ticket.category,
                "created_at": ticket.created_at.isoformat() if ticket.created_at else None
            }

    async def list_tickets(
        self,
        org_id: str = "default",
        status: Optional[str] = None,
        limit: int = 50
    ) -> list:
        """List tickets."""
        session_factory = self._get_session()

        async with session_factory() as session:
            query = select(TicketDB).where(TicketDB.org_id == org_id)

            if status:
                query = query.where(TicketDB.status == status)

            query = query.order_by(TicketDB.created_at.desc()).limit(limit)

            result = await session.execute(query)
            tickets = result.scalars().all()

            return [
                {
                    "ticket_id": t.id,
                    "subject": t.subject,
                    "status": t.status,
                    "priority": t.priority,
                    "category": t.category,
                    "created_at": t.created_at.isoformat() if t.created_at else None
                }
                for t in tickets
            ]


# Singleton instance
ticket_service = TicketService()
