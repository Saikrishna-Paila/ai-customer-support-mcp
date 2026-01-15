"""SQLAlchemy database models."""
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, JSON, Integer, Float, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .connection import Base
import uuid


def generate_uuid():
    return str(uuid.uuid4())


class OrganizationDB(Base):
    """Organization model for multi-tenant support."""
    __tablename__ = "organizations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, index=True)
    settings = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    customers = relationship("CustomerDB", back_populates="organization")
    conversations = relationship("ConversationDB", back_populates="organization")
    tickets = relationship("TicketDB", back_populates="organization")
    articles = relationship("KBArticleDB", back_populates="organization")


class CustomerDB(Base):
    """Customer model."""
    __tablename__ = "customers"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    org_id = Column(String(36), ForeignKey("organizations.id"), nullable=False)
    email = Column(String(255), nullable=False, index=True)
    name = Column(String(255))
    phone = Column(String(50))
    extra_data = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    organization = relationship("OrganizationDB", back_populates="customers")
    conversations = relationship("ConversationDB", back_populates="customer")
    tickets = relationship("TicketDB", back_populates="customer")


class ConversationDB(Base):
    """Conversation/chat session model."""
    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    org_id = Column(String(36), ForeignKey("organizations.id"), nullable=False)
    customer_id = Column(String(36), ForeignKey("customers.id"), nullable=True)
    status = Column(String(50), default="active")  # active, resolved, escalated
    channel = Column(String(50), default="web")  # web, slack, email, api
    subject = Column(String(500))
    summary = Column(Text)
    sentiment_score = Column(Float)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    ended_at = Column(DateTime(timezone=True))
    extra_data = Column(JSON, default=dict)

    # Relationships
    organization = relationship("OrganizationDB", back_populates="conversations")
    customer = relationship("CustomerDB", back_populates="conversations")
    messages = relationship("MessageDB", back_populates="conversation", order_by="MessageDB.created_at")
    tickets = relationship("TicketDB", back_populates="conversation")


class MessageDB(Base):
    """Individual message in a conversation."""
    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    conversation_id = Column(String(36), ForeignKey("conversations.id"), nullable=False)
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    tool_calls = Column(JSON)  # MCP tool calls made
    tool_results = Column(JSON)  # Results from tool calls
    tokens_used = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    conversation = relationship("ConversationDB", back_populates="messages")


class TicketDB(Base):
    """Support ticket model."""
    __tablename__ = "tickets"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    org_id = Column(String(36), ForeignKey("organizations.id"), nullable=False)
    conversation_id = Column(String(36), ForeignKey("conversations.id"))
    customer_id = Column(String(36), ForeignKey("customers.id"))
    subject = Column(String(500), nullable=False)
    description = Column(Text)
    status = Column(String(50), default="open")  # open, in_progress, resolved, escalated, closed
    priority = Column(String(20), default="medium")  # low, medium, high, urgent
    category = Column(String(100))
    assigned_to = Column(String(36))  # Agent ID
    resolution = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    resolved_at = Column(DateTime(timezone=True))

    # Relationships
    organization = relationship("OrganizationDB", back_populates="tickets")
    conversation = relationship("ConversationDB", back_populates="tickets")
    customer = relationship("CustomerDB", back_populates="tickets")


class KBArticleDB(Base):
    """Knowledge base article model."""
    __tablename__ = "kb_articles"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    org_id = Column(String(36), ForeignKey("organizations.id"), nullable=False)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    category = Column(String(100), index=True)
    tags = Column(JSON, default=list)
    is_published = Column(Boolean, default=True)
    view_count = Column(Integer, default=0)
    helpful_count = Column(Integer, default=0)
    extra_data = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    organization = relationship("OrganizationDB", back_populates="articles")
