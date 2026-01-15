"""Conversation service for storing conversations and messages in PostgreSQL."""
from typing import Optional, Dict, List
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select, update
from datetime import datetime
import uuid

from ..config import settings
from ..database import ConversationDB, MessageDB


class ConversationService:
    """Service for managing conversations in PostgreSQL."""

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

    async def get_or_create_conversation(
        self,
        conversation_id: str,
        customer_id: Optional[str] = None,
        channel: str = "web",
        org_id: str = "default"
    ) -> Dict:
        """Get existing conversation or create new one."""
        session_factory = self._get_session()

        async with session_factory() as session:
            # Try to get existing conversation
            result = await session.execute(
                select(ConversationDB).where(ConversationDB.id == conversation_id)
            )
            conversation = result.scalar_one_or_none()

            if conversation:
                return {
                    "id": conversation.id,
                    "status": conversation.status,
                    "created": False
                }

            # Create new conversation (without customer_id to avoid FK issues)
            # Customer association can be added later when we have proper customer management
            conversation = ConversationDB(
                id=conversation_id,
                org_id=org_id,
                customer_id=None,  # Don't set customer_id to avoid FK violation
                channel=channel,
                status="active",
                started_at=datetime.utcnow()
            )

            session.add(conversation)
            await session.commit()

            return {
                "id": conversation.id,
                "status": "active",
                "created": True
            }

    async def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        tool_calls: Optional[List] = None,
        org_id: str = "default"
    ) -> Dict:
        """Add a message to a conversation."""
        session_factory = self._get_session()

        async with session_factory() as session:
            # Ensure conversation exists
            result = await session.execute(
                select(ConversationDB).where(ConversationDB.id == conversation_id)
            )
            conversation = result.scalar_one_or_none()

            if not conversation:
                # Create conversation if it doesn't exist
                conversation = ConversationDB(
                    id=conversation_id,
                    org_id=org_id,
                    channel="web",
                    status="active",
                    started_at=datetime.utcnow()
                )
                session.add(conversation)
                await session.flush()

            # Create message
            message = MessageDB(
                id=str(uuid.uuid4()),
                conversation_id=conversation_id,
                role=role,
                content=content,
                tool_calls=tool_calls,
                created_at=datetime.utcnow()
            )

            session.add(message)
            await session.commit()

            return {
                "message_id": message.id,
                "conversation_id": conversation_id,
                "role": role
            }

    async def update_conversation_status(
        self,
        conversation_id: str,
        status: str
    ) -> bool:
        """Update conversation status."""
        session_factory = self._get_session()

        async with session_factory() as session:
            result = await session.execute(
                select(ConversationDB).where(ConversationDB.id == conversation_id)
            )
            conversation = result.scalar_one_or_none()

            if conversation:
                conversation.status = status
                if status == "resolved":
                    conversation.ended_at = datetime.utcnow()
                await session.commit()
                return True

            return False

    async def get_conversation_messages(
        self,
        conversation_id: str,
        limit: int = 50
    ) -> List[Dict]:
        """Get messages for a conversation."""
        session_factory = self._get_session()

        async with session_factory() as session:
            result = await session.execute(
                select(MessageDB)
                .where(MessageDB.conversation_id == conversation_id)
                .order_by(MessageDB.created_at.desc())
                .limit(limit)
            )
            messages = result.scalars().all()

            return [
                {
                    "id": m.id,
                    "role": m.role,
                    "content": m.content,
                    "created_at": m.created_at.isoformat() if m.created_at else None
                }
                for m in reversed(messages)
            ]

    async def get_stats(self, org_id: str = "default") -> Dict:
        """Get conversation statistics."""
        session_factory = self._get_session()

        async with session_factory() as session:
            from sqlalchemy import func

            # Total conversations
            total_result = await session.execute(
                select(func.count(ConversationDB.id)).where(
                    ConversationDB.org_id == org_id
                )
            )
            total = total_result.scalar() or 0

            # Active conversations
            active_result = await session.execute(
                select(func.count(ConversationDB.id)).where(
                    ConversationDB.org_id == org_id,
                    ConversationDB.status == "active"
                )
            )
            active = active_result.scalar() or 0

            # Resolved conversations
            resolved_result = await session.execute(
                select(func.count(ConversationDB.id)).where(
                    ConversationDB.org_id == org_id,
                    ConversationDB.status == "resolved"
                )
            )
            resolved = resolved_result.scalar() or 0

            return {
                "total": total,
                "active": active,
                "resolved": resolved
            }


# Singleton instance
conversation_service = ConversationService()
