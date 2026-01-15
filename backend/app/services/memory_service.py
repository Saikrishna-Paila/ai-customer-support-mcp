"""Memory service for conversation context management using Redis."""
import json
from typing import List, Dict, Optional
import redis.asyncio as redis
from datetime import timedelta

from ..config import settings


class MemoryService:
    """Manages conversation memory using Redis."""

    def __init__(self):
        self.redis_client = None
        self.conversation_ttl = timedelta(hours=24)  # Keep conversation context for 24 hours

    async def _get_redis(self) -> redis.Redis:
        """Get or create Redis connection."""
        if self.redis_client is None:
            self.redis_client = redis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True
            )
        return self.redis_client

    def _get_conversation_key(self, conversation_id: str) -> str:
        """Generate Redis key for conversation."""
        return f"conversation:{conversation_id}:messages"

    def _get_context_key(self, conversation_id: str) -> str:
        """Generate Redis key for conversation context."""
        return f"conversation:{conversation_id}:context"

    async def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict] = None
    ) -> None:
        """Add a message to conversation history."""
        client = await self._get_redis()
        key = self._get_conversation_key(conversation_id)

        message = {
            "role": role,
            "content": content,
            "metadata": metadata or {},
        }

        # Add message to list
        await client.rpush(key, json.dumps(message))

        # Set TTL
        await client.expire(key, int(self.conversation_ttl.total_seconds()))

        # Keep only last 50 messages to manage context window
        await client.ltrim(key, -50, -1)

    async def get_conversation_history(
        self,
        conversation_id: str,
        limit: int = 20
    ) -> List[Dict]:
        """Get recent conversation history."""
        client = await self._get_redis()
        key = self._get_conversation_key(conversation_id)

        # Get last N messages
        messages = await client.lrange(key, -limit, -1)

        return [json.loads(msg) for msg in messages]

    async def set_context(
        self,
        conversation_id: str,
        context: Dict
    ) -> None:
        """Set conversation context (customer info, preferences, etc.)."""
        client = await self._get_redis()
        key = self._get_context_key(conversation_id)

        await client.set(key, json.dumps(context))
        await client.expire(key, int(self.conversation_ttl.total_seconds()))

    async def get_context(self, conversation_id: str) -> Optional[Dict]:
        """Get conversation context."""
        client = await self._get_redis()
        key = self._get_context_key(conversation_id)

        context = await client.get(key)
        return json.loads(context) if context else None

    async def update_context(
        self,
        conversation_id: str,
        updates: Dict
    ) -> None:
        """Update specific fields in conversation context."""
        current = await self.get_context(conversation_id) or {}
        current.update(updates)
        await self.set_context(conversation_id, current)

    async def clear_conversation(self, conversation_id: str) -> None:
        """Clear all data for a conversation."""
        client = await self._get_redis()
        keys = [
            self._get_conversation_key(conversation_id),
            self._get_context_key(conversation_id),
        ]
        await client.delete(*keys)

    async def get_summary_for_context(
        self,
        conversation_id: str,
        max_messages: int = 10
    ) -> str:
        """Get a summarized context string for the AI."""
        history = await self.get_conversation_history(conversation_id, max_messages)

        if not history:
            return "No previous conversation history."

        summary_parts = []
        for msg in history:
            role = "Customer" if msg["role"] == "user" else "Agent"
            content = msg["content"][:200] + "..." if len(msg["content"]) > 200 else msg["content"]
            summary_parts.append(f"{role}: {content}")

        return "\n".join(summary_parts)

    async def close(self) -> None:
        """Close Redis connection."""
        if self.redis_client:
            await self.redis_client.close()
            self.redis_client = None
