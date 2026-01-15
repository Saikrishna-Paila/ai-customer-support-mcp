"""Knowledge base API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime

from ..database import get_db, KBArticleDB
from ..services.knowledge_service import knowledge_service

router = APIRouter()

# ==================== File Upload & RAG Endpoints ====================

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    category: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),
    org_id: str = Form("default"),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload a document to the knowledge base.

    Supported formats: PDF, DOCX, TXT, MD

    Pipeline:
    1. Extract text from document
    2. Chunk text into smaller pieces
    3. Generate embeddings for each chunk
    4. Store in Qdrant vector database
    5. Create article record in PostgreSQL
    """
    # Validate file type
    allowed_extensions = ["pdf", "docx", "doc", "txt", "md"]
    file_ext = file.filename.lower().split(".")[-1]

    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file_ext}. Allowed: {', '.join(allowed_extensions)}"
        )

    # Read file content
    content = await file.read()

    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Empty file")

    # Parse tags
    tag_list = [t.strip() for t in tags.split(",")] if tags else []

    try:
        # Step 1: Ingest into Qdrant vector store
        result = await knowledge_service.ingest_document(
            filename=file.filename,
            file_content=content,
            title=title,
            category=category,
            tags=tag_list,
            org_id=org_id
        )

        # Step 2: Also create article in PostgreSQL for listing
        # Extract text for storage (truncate if too long)
        extracted_text = knowledge_service.extract_text(file.filename, content)
        article_content = extracted_text[:5000] if len(extracted_text) > 5000 else extracted_text

        article = KBArticleDB(
            id=result["document_id"],  # Use same ID as Qdrant document
            org_id=org_id,
            title=title or file.filename,
            content=article_content,
            category=category,
            tags=tag_list,
            is_published=True,
        )
        db.add(article)
        await db.commit()

        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")


@router.get("/rag/search")
async def rag_search(
    q: str,
    limit: int = 5,
    category: Optional[str] = None,
    org_id: str = "default"
):
    """
    Semantic search using RAG (Retrieval-Augmented Generation).

    Uses vector similarity to find the most relevant document chunks.
    """
    if not q.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    results = await knowledge_service.search(
        query=q,
        limit=limit,
        category=category,
        org_id=org_id
    )

    return {
        "query": q,
        "results": results,
        "count": len(results)
    }


@router.get("/rag/stats")
async def get_rag_stats():
    """Get knowledge base vector store statistics."""
    return await knowledge_service.get_stats()


@router.delete("/rag/documents/{document_id}")
async def delete_rag_document(document_id: str):
    """Delete a document and all its chunks from the vector store."""
    return await knowledge_service.delete_document(document_id)


@router.get("/rag/documents/{document_id}/chunks")
async def get_document_chunks(document_id: str):
    """Get all chunks for a specific document."""
    chunks = await knowledge_service.get_document_chunks(document_id)
    return {
        "document_id": document_id,
        "chunks": chunks,
        "count": len(chunks)
    }


# ==================== Original Article Endpoints ====================


class ArticleCreate(BaseModel):
    title: str
    content: str
    category: Optional[str] = None
    tags: List[str] = []
    is_published: bool = True
    org_id: str = "default"


class ArticleUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[List[str]] = None
    is_published: Optional[bool] = None


class ArticleResponse(BaseModel):
    id: str
    org_id: str
    title: str
    content: str
    category: Optional[str]
    tags: List[str]
    is_published: bool
    view_count: int
    helpful_count: int
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


@router.post("/articles", response_model=ArticleResponse)
async def create_article(
    data: ArticleCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new knowledge base article."""
    article = KBArticleDB(
        org_id=data.org_id,
        title=data.title,
        content=data.content,
        category=data.category,
        tags=data.tags,
        is_published=data.is_published,
    )
    db.add(article)
    await db.commit()
    await db.refresh(article)

    return ArticleResponse(
        id=article.id,
        org_id=article.org_id,
        title=article.title,
        content=article.content,
        category=article.category,
        tags=article.tags or [],
        is_published=article.is_published,
        view_count=article.view_count,
        helpful_count=article.helpful_count,
        created_at=article.created_at,
        updated_at=article.updated_at,
    )


@router.get("/articles")
async def list_articles(
    org_id: str = "default",
    category: Optional[str] = None,
    tag: Optional[str] = None,
    published_only: bool = True,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """List knowledge base articles."""
    query = select(KBArticleDB).where(KBArticleDB.org_id == org_id)

    if published_only:
        query = query.where(KBArticleDB.is_published == True)
    if category:
        query = query.where(KBArticleDB.category == category)

    query = query.order_by(KBArticleDB.created_at.desc()).limit(limit).offset(offset)

    result = await db.execute(query)
    articles = result.scalars().all()

    # Filter by tag if provided
    if tag:
        articles = [a for a in articles if tag in (a.tags or [])]

    return [
        {
            "id": a.id,
            "title": a.title,
            "category": a.category,
            "tags": a.tags or [],
            "is_published": a.is_published,
            "view_count": a.view_count,
            "helpful_count": a.helpful_count,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in articles
    ]


@router.get("/articles/{article_id}")
async def get_article(
    article_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific article and increment view count."""
    result = await db.execute(
        select(KBArticleDB).where(KBArticleDB.id == article_id)
    )
    article = result.scalar_one_or_none()

    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    # Increment view count
    article.view_count += 1
    await db.commit()

    return {
        "id": article.id,
        "org_id": article.org_id,
        "title": article.title,
        "content": article.content,
        "category": article.category,
        "tags": article.tags or [],
        "is_published": article.is_published,
        "view_count": article.view_count,
        "helpful_count": article.helpful_count,
        "created_at": article.created_at.isoformat() if article.created_at else None,
        "updated_at": article.updated_at.isoformat() if article.updated_at else None,
    }


@router.patch("/articles/{article_id}")
async def update_article(
    article_id: str,
    data: ArticleUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update an article."""
    result = await db.execute(
        select(KBArticleDB).where(KBArticleDB.id == article_id)
    )
    article = result.scalar_one_or_none()

    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    if data.title:
        article.title = data.title
    if data.content:
        article.content = data.content
    if data.category:
        article.category = data.category
    if data.tags is not None:
        article.tags = data.tags
    if data.is_published is not None:
        article.is_published = data.is_published

    await db.commit()
    await db.refresh(article)

    return {
        "id": article.id,
        "message": "Article updated successfully",
    }


@router.post("/articles/{article_id}/helpful")
async def mark_article_helpful(
    article_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Mark an article as helpful."""
    result = await db.execute(
        select(KBArticleDB).where(KBArticleDB.id == article_id)
    )
    article = result.scalar_one_or_none()

    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    article.helpful_count += 1
    await db.commit()

    return {
        "id": article.id,
        "helpful_count": article.helpful_count,
        "message": "Thank you for your feedback!",
    }


@router.delete("/articles/{article_id}")
async def delete_article(
    article_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete an article."""
    result = await db.execute(
        select(KBArticleDB).where(KBArticleDB.id == article_id)
    )
    article = result.scalar_one_or_none()

    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    await db.delete(article)
    await db.commit()

    return {"message": "Article deleted successfully"}


@router.get("/search")
async def search_knowledge_base(
    q: str,
    org_id: str = "default",
    category: Optional[str] = None,
    limit: int = 10,
    db: AsyncSession = Depends(get_db)
):
    """Search the knowledge base for relevant articles."""
    # Basic text search - in production, use vector search with Qdrant
    query = select(KBArticleDB).where(
        KBArticleDB.org_id == org_id,
        KBArticleDB.is_published == True,
        or_(
            KBArticleDB.title.ilike(f"%{q}%"),
            KBArticleDB.content.ilike(f"%{q}%"),
        )
    )

    if category:
        query = query.where(KBArticleDB.category == category)

    query = query.limit(limit)

    result = await db.execute(query)
    articles = result.scalars().all()

    return [
        {
            "id": a.id,
            "title": a.title,
            "content": a.content[:300] + "..." if len(a.content) > 300 else a.content,
            "category": a.category,
            "tags": a.tags or [],
            "score": 1.0,  # Placeholder for vector similarity score
        }
        for a in articles
    ]


@router.get("/categories")
async def list_categories(
    org_id: str = "default",
    db: AsyncSession = Depends(get_db)
):
    """Get list of all categories."""
    result = await db.execute(
        select(KBArticleDB.category)
        .where(KBArticleDB.org_id == org_id, KBArticleDB.is_published == True)
        .distinct()
    )
    categories = [row[0] for row in result.fetchall() if row[0]]

    return {"categories": categories}
