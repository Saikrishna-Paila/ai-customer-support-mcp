"""Knowledge Base MCP Server with RAG capabilities."""
import asyncio
import json
from typing import Optional, List, Dict, Any
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
from qdrant_client import QdrantClient
from qdrant_client.http import models
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize server
server = Server("knowledge-server")

# Qdrant client
qdrant_client = None
COLLECTION_NAME = "knowledge_base"
EMBEDDING_DIM = 384  # sentence-transformers/all-MiniLM-L6-v2 dimension


def get_qdrant_client():
    """Get or create Qdrant client."""
    global qdrant_client
    if qdrant_client is None:
        qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
        qdrant_api_key = os.getenv("QDRANT_API_KEY")

        if qdrant_api_key:
            qdrant_client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)
        else:
            qdrant_client = QdrantClient(url=qdrant_url)
    return qdrant_client


_embedding_model = None

def get_embedding_model():
    """Lazy load embedding model."""
    global _embedding_model
    if _embedding_model is None:
        from sentence_transformers import SentenceTransformer
        _embedding_model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
    return _embedding_model

async def get_embedding(text: str) -> List[float]:
    """Get embedding for text using sentence-transformers."""
    model = get_embedding_model()
    embedding = model.encode(text)
    return embedding.tolist()


@server.list_tools()
async def list_tools() -> List[Tool]:
    """List available tools."""
    return [
        Tool(
            name="search_knowledge",
            description="Search the knowledge base for relevant articles using semantic search",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query"
                    },
                    "category": {
                        "type": "string",
                        "description": "Optional category filter"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of results (default: 5)"
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="get_article",
            description="Get a specific knowledge base article by ID",
            inputSchema={
                "type": "object",
                "properties": {
                    "article_id": {
                        "type": "string",
                        "description": "The article ID"
                    }
                },
                "required": ["article_id"]
            }
        ),
        Tool(
            name="add_article",
            description="Add a new article to the knowledge base",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Article title"
                    },
                    "content": {
                        "type": "string",
                        "description": "Article content"
                    },
                    "category": {
                        "type": "string",
                        "description": "Article category"
                    },
                    "tags": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Article tags"
                    }
                },
                "required": ["title", "content"]
            }
        ),
        Tool(
            name="list_categories",
            description="List all knowledge base categories",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle tool calls."""

    if name == "search_knowledge":
        query = arguments.get("query", "")
        category = arguments.get("category")
        limit = arguments.get("limit", 5)

        result = await search_knowledge_base(query, category, limit)
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "get_article":
        article_id = arguments.get("article_id", "")
        result = await get_article_by_id(article_id)
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "add_article":
        result = await add_article(
            title=arguments.get("title", ""),
            content=arguments.get("content", ""),
            category=arguments.get("category"),
            tags=arguments.get("tags", [])
        )
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "list_categories":
        result = await get_categories()
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    return [TextContent(type="text", text=json.dumps({"error": f"Unknown tool: {name}"}))]


async def search_knowledge_base(
    query: str,
    category: Optional[str] = None,
    limit: int = 5
) -> Dict:
    """Search knowledge base using vector similarity."""
    try:
        client = get_qdrant_client()

        # Get query embedding
        query_embedding = await get_embedding(query)

        # Build filter if category specified
        search_filter = None
        if category:
            search_filter = models.Filter(
                must=[
                    models.FieldCondition(
                        key="category",
                        match=models.MatchValue(value=category)
                    )
                ]
            )

        # Search
        results = client.search(
            collection_name=COLLECTION_NAME,
            query_vector=query_embedding,
            query_filter=search_filter,
            limit=limit,
        )

        articles = []
        for result in results:
            articles.append({
                "id": result.id,
                "title": result.payload.get("title", ""),
                "content": result.payload.get("content", "")[:500] + "...",
                "category": result.payload.get("category"),
                "tags": result.payload.get("tags", []),
                "score": result.score,
            })

        return {
            "query": query,
            "results": articles,
            "count": len(articles)
        }

    except Exception as e:
        # Return mock data if Qdrant is not available
        return {
            "query": query,
            "results": [
                {
                    "id": "kb-001",
                    "title": "Getting Started Guide",
                    "content": "Welcome to our platform! Here's everything you need to know to get started...",
                    "category": "guides",
                    "score": 0.95
                },
                {
                    "id": "kb-002",
                    "title": "Troubleshooting Common Issues",
                    "content": "If you're experiencing issues, here are some common solutions...",
                    "category": "troubleshooting",
                    "score": 0.87
                }
            ],
            "count": 2,
            "note": f"Using mock data (Qdrant unavailable: {str(e)[:100]})"
        }


async def get_article_by_id(article_id: str) -> Dict:
    """Get article by ID from Qdrant."""
    try:
        client = get_qdrant_client()

        results = client.retrieve(
            collection_name=COLLECTION_NAME,
            ids=[article_id],
        )

        if results:
            point = results[0]
            return {
                "id": point.id,
                "title": point.payload.get("title", ""),
                "content": point.payload.get("content", ""),
                "category": point.payload.get("category"),
                "tags": point.payload.get("tags", []),
            }

        return {"error": "Article not found"}

    except Exception as e:
        return {"error": f"Failed to retrieve article: {str(e)[:100]}"}


async def add_article(
    title: str,
    content: str,
    category: Optional[str] = None,
    tags: List[str] = []
) -> Dict:
    """Add new article to knowledge base."""
    try:
        client = get_qdrant_client()

        # Ensure collection exists
        try:
            client.get_collection(COLLECTION_NAME)
        except:
            client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=models.VectorParams(
                    size=EMBEDDING_DIM,
                    distance=models.Distance.COSINE
                )
            )

        # Generate embedding
        full_text = f"{title}\n{content}"
        embedding = await get_embedding(full_text)

        # Generate unique ID
        import uuid
        article_id = str(uuid.uuid4())

        # Upsert to Qdrant
        client.upsert(
            collection_name=COLLECTION_NAME,
            points=[
                models.PointStruct(
                    id=article_id,
                    vector=embedding,
                    payload={
                        "title": title,
                        "content": content,
                        "category": category,
                        "tags": tags,
                    }
                )
            ]
        )

        return {
            "status": "success",
            "article_id": article_id,
            "title": title,
        }

    except Exception as e:
        return {"error": f"Failed to add article: {str(e)[:100]}"}


async def get_categories() -> Dict:
    """Get all unique categories."""
    # In production, query Qdrant for distinct categories
    return {
        "categories": [
            "guides",
            "troubleshooting",
            "billing",
            "account",
            "features",
            "integrations",
            "security",
            "api"
        ]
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
