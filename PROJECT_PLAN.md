# Project 5: AI Customer Support Agent with MCP

## Project Overview

AI-powered customer support platform using MCP (Model Context Protocol) for tool orchestration, RAG for knowledge base search, and real-time WebSocket chat.

---

## Problem Statement

| Pain Point | Solution |
|------------|----------|
| 24/7 Support Cost | AI agent available round-the-clock |
| Repetitive Questions (70%) | RAG-powered instant answers |
| Slow Response Time | Sub-2-second responses |
| Inconsistent Answers | Single source of truth (KB) |
| Knowledge Scattered | Centralized knowledge base |
| Scaling Issues | AI handles unlimited concurrent chats |

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| **Frontend** | React + TypeScript + TailwindCSS | Chat UI + Admin Dashboard |
| **Real-time** | WebSocket (FastAPI) | Live messaging |
| **Backend** | FastAPI + Python 3.11 | REST API + WebSocket |
| **MCP** | mcp Python SDK | Tool protocol |
| **LLM** | Claude (Anthropic) | AI reasoning + tool use |
| **RAG** | LlamaIndex | Document indexing |
| **Vector DB** | Qdrant Cloud | Semantic search |
| **Database** | PostgreSQL (port 5433) | Main data store |
| **Cache** | Redis | Session memory |
| **Email** | Resend | Notifications |
| **Embeddings** | HuggingFace all-MiniLM-L6-v2 | Local embeddings |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND (React)                              │
│   Chat Widget │ Admin Dashboard │ KB Manager │ Analytics        │
└───────────────────────────┬─────────────────────────────────────┘
                            │ WebSocket + REST
┌───────────────────────────┴─────────────────────────────────────┐
│                    FASTAPI BACKEND                               │
│   /ws/chat │ /api/tickets │ /api/knowledge │ /api/analytics     │
└───────────────────────────┬─────────────────────────────────────┘
                            │ MCP Protocol
┌───────────────────────────┴─────────────────────────────────────┐
│                    MCP SERVERS                                   │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌───────────┐ │
│  │ Knowledge   │ │   Ticket    │ │  Customer   │ │   Email   │ │
│  │   Server    │ │   Server    │ │   Server    │ │  Server   │ │
│  └──────┬──────┘ └──────┬──────┘ └──────┬──────┘ └─────┬─────┘ │
└─────────┼───────────────┼───────────────┼───────────────┼───────┘
          │               │               │               │
          ▼               ▼               ▼               ▼
   Qdrant Cloud     PostgreSQL      PostgreSQL        Resend
    (Vectors)        (Tickets)      (Customers)       (Email)
```

---

## MCP Servers

### 1. Knowledge Server
- `search_knowledge(query, top_k)` - RAG search
- `get_article(article_id)` - Get specific article
- `list_categories()` - Browse KB structure

### 2. Ticket Server
- `create_ticket(customer_id, subject, description, priority)`
- `update_ticket(ticket_id, status, notes)`
- `get_ticket(ticket_id)`
- `escalate_ticket(ticket_id, reason)`

### 3. Customer Server
- `get_customer(customer_id)` - Customer profile
- `get_orders(customer_id)` - Order history
- `get_order_status(order_id)` - Track order

### 4. Email Server
- `send_email(to, subject, body)`
- `get_templates(category)`
- `schedule_followup(ticket_id, delay, template_id)`

---

## Database Schema

### Tables
- `organizations` - Multi-tenant support
- `customers` - Customer profiles
- `conversations` - Chat sessions
- `messages` - Individual messages
- `tickets` - Support tickets
- `kb_articles` - Knowledge base articles
- `analytics_events` - Tracking data

---

## Implementation Phases

### Phase 1: Foundation
- [x] Project setup
- [ ] Database schema + models
- [ ] Basic WebSocket chat
- [ ] Simple chat UI

### Phase 2: MCP Servers
- [ ] Knowledge Base Server + RAG
- [ ] Ticket Server
- [ ] Customer Server
- [ ] Email Server

### Phase 3: AI Agent
- [ ] MCP Client orchestrator
- [ ] Claude LLM integration
- [ ] Conversation memory (Redis)
- [ ] System prompts

### Phase 4: Admin Features
- [ ] Admin dashboard
- [ ] Conversation viewer
- [ ] KB management
- [ ] Ticket management

### Phase 5: Polish
- [ ] Analytics
- [ ] Email notifications
- [ ] Escalation workflow
- [ ] Documentation

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| WS | `/ws/chat/{conv_id}` | Real-time chat |
| GET | `/api/conversations` | List conversations |
| POST | `/api/conversations` | Start conversation |
| GET | `/api/tickets` | List tickets |
| POST | `/api/tickets` | Create ticket |
| GET | `/api/knowledge` | List articles |
| POST | `/api/knowledge` | Add article |
| GET | `/api/analytics` | Dashboard stats |

---

## Environment Variables

```env
# Database (Port 5433 to avoid collision)
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5433/support_agent
REDIS_URL=redis://localhost:6379

# Qdrant Cloud
QDRANT_URL=https://xxx.qdrant.io
QDRANT_API_KEY=your_key

# Claude
ANTHROPIC_API_KEY=your_key

# Email
RESEND_API_KEY=your_key

# Embeddings
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

---

## Success Metrics

| Metric | Target |
|--------|--------|
| Response Time | < 2 seconds |
| Resolution Rate | > 70% |
| Accuracy | > 90% |
| Escalation Rate | < 30% |

---

## Project Structure

```
05-ai-customer-support/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── api/
│   │   ├── models/
│   │   ├── services/
│   │   └── database/
│   └── requirements.txt
├── mcp_servers/
│   ├── knowledge_server/
│   ├── ticket_server/
│   ├── customer_server/
│   └── email_server/
├── agent/
│   ├── mcp_client.py
│   ├── llm_client.py
│   └── prompts.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── hooks/
│   └── package.json
├── docker-compose.yml
└── README.md
```

---

*Project 5 of 12 AI Projects 2025*
*Author: Saikrishna Paila*
