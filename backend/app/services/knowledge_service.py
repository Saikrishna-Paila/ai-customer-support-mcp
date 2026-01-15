"""Knowledge Base Service - Document ingestion and RAG search."""
import os
import uuid
from typing import List, Dict, Optional, BinaryIO
from datetime import datetime
import hashlib

# Document processing
import fitz  # PyMuPDF
from docx import Document as DocxDocument

# Embeddings
from sentence_transformers import SentenceTransformer

# Vector DB
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.exceptions import UnexpectedResponse

from ..config import settings


class KnowledgeService:
    """Service for managing knowledge base with RAG capabilities."""

    def __init__(self):
        self.embedding_model = None
        self.qdrant_client = None
        self.collection_name = "knowledge_base"
        self.chunk_size = 500  # characters per chunk
        self.chunk_overlap = 50

    def _get_embedding_model(self) -> SentenceTransformer:
        """Lazy load embedding model."""
        if self.embedding_model is None:
            print(f"Loading embedding model: {settings.embedding_model}")
            self.embedding_model = SentenceTransformer(settings.embedding_model)
        return self.embedding_model

    def _get_qdrant_client(self) -> Optional[QdrantClient]:
        """Get Qdrant client with fallback."""
        if self.qdrant_client is None:
            if settings.qdrant_url and settings.qdrant_api_key:
                try:
                    self.qdrant_client = QdrantClient(
                        url=settings.qdrant_url,
                        api_key=settings.qdrant_api_key,
                        timeout=10
                    )
                    # Test connection
                    self.qdrant_client.get_collections()
                    self._ensure_collection()
                except Exception as e:
                    print(f"Qdrant Cloud connection failed: {e}")
                    print("Using in-memory Qdrant for development")
                    self.qdrant_client = QdrantClient(":memory:")
                    self._ensure_collection()
            else:
                print("No Qdrant credentials, using in-memory storage")
                self.qdrant_client = QdrantClient(":memory:")
                self._ensure_collection()
        return self.qdrant_client

    def _ensure_collection(self):
        """Ensure the collection exists."""
        try:
            self.qdrant_client.get_collection(self.collection_name)
        except:
            self.qdrant_client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=settings.embedding_dimension,
                    distance=models.Distance.COSINE
                )
            )
            print(f"Created collection: {self.collection_name}")

    # ==================== Document Processing ====================

    def extract_text_from_pdf(self, file_content: bytes) -> str:
        """Extract text from PDF file."""
        doc = fitz.open(stream=file_content, filetype="pdf")
        text_parts = []
        for page in doc:
            text_parts.append(page.get_text())
        doc.close()
        return "\n".join(text_parts)

    def extract_text_from_docx(self, file_content: bytes) -> str:
        """Extract text from DOCX file."""
        import io
        doc = DocxDocument(io.BytesIO(file_content))
        return "\n".join([para.text for para in doc.paragraphs])

    def extract_text_from_txt(self, file_content: bytes) -> str:
        """Extract text from plain text file."""
        return file_content.decode("utf-8")

    def extract_text(self, filename: str, file_content: bytes) -> str:
        """Extract text from any supported file type."""
        ext = filename.lower().split(".")[-1]

        if ext == "pdf":
            return self.extract_text_from_pdf(file_content)
        elif ext in ["docx", "doc"]:
            return self.extract_text_from_docx(file_content)
        elif ext in ["txt", "md"]:
            return self.extract_text_from_txt(file_content)
        else:
            raise ValueError(f"Unsupported file type: {ext}")

    # ==================== Text Chunking ====================

    def chunk_text(self, text: str) -> List[str]:
        """Split text into overlapping chunks."""
        chunks = []
        start = 0
        text = text.strip()

        while start < len(text):
            end = start + self.chunk_size

            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence end within overlap range
                for sep in [". ", ".\n", "! ", "? ", "\n\n"]:
                    pos = text.rfind(sep, start + self.chunk_size - self.chunk_overlap, end)
                    if pos != -1:
                        end = pos + len(sep)
                        break

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            start = end - self.chunk_overlap

        return chunks

    # ==================== Embedding ====================

    def embed_text(self, text: str) -> List[float]:
        """Generate embedding for text."""
        model = self._get_embedding_model()
        embedding = model.encode(text)
        return embedding.tolist()

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        model = self._get_embedding_model()
        embeddings = model.encode(texts)
        return embeddings.tolist()

    # ==================== Storage ====================

    async def ingest_document(
        self,
        filename: str,
        file_content: bytes,
        title: Optional[str] = None,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        org_id: str = "default"
    ) -> Dict:
        """
        Full pipeline: Extract → Chunk → Embed → Store

        Returns document info with chunk count.
        """
        # Generate document ID
        doc_id = str(uuid.uuid4())
        doc_hash = hashlib.md5(file_content).hexdigest()

        # Step 1: Extract text
        print(f"Extracting text from {filename}...")
        text = self.extract_text(filename, file_content)

        if not text.strip():
            raise ValueError("No text could be extracted from the document")

        # Step 2: Chunk text
        print(f"Chunking text ({len(text)} chars)...")
        chunks = self.chunk_text(text)
        print(f"Created {len(chunks)} chunks")

        # Step 3: Generate embeddings
        print("Generating embeddings...")
        embeddings = self.embed_texts(chunks)

        # Step 4: Store in Qdrant
        print("Storing in vector database...")
        client = self._get_qdrant_client()

        points = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            point_id = str(uuid.uuid4())
            points.append(
                models.PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload={
                        "document_id": doc_id,
                        "document_hash": doc_hash,
                        "filename": filename,
                        "title": title or filename,
                        "category": category,
                        "tags": tags or [],
                        "chunk_index": i,
                        "chunk_text": chunk,
                        "org_id": org_id,
                        "created_at": datetime.utcnow().isoformat(),
                    }
                )
            )

        client.upsert(
            collection_name=self.collection_name,
            points=points
        )

        print(f"Document ingested: {doc_id} with {len(chunks)} chunks")

        return {
            "document_id": doc_id,
            "filename": filename,
            "title": title or filename,
            "category": category,
            "chunks_created": len(chunks),
            "total_characters": len(text),
            "status": "success"
        }

    # ==================== Search ====================

    async def search(
        self,
        query: str,
        limit: int = 5,
        category: Optional[str] = None,
        org_id: str = "default"
    ) -> List[Dict]:
        """Search knowledge base using semantic similarity."""
        client = self._get_qdrant_client()

        # Generate query embedding
        query_embedding = self.embed_text(query)

        # Build filter (only if category specified)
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

        # Search using query_points (new API)
        results = client.query_points(
            collection_name=self.collection_name,
            query=query_embedding,
            query_filter=search_filter,
            limit=limit,
        ).points

        return [
            {
                "document_id": r.payload.get("document_id") if r.payload else None,
                "title": r.payload.get("title") if r.payload else None,
                "content": r.payload.get("chunk_text") if r.payload else None,
                "category": r.payload.get("category") if r.payload else None,
                "score": r.score if hasattr(r, 'score') else 0.0,
                "chunk_index": r.payload.get("chunk_index") if r.payload else 0,
            }
            for r in results
        ]

    async def get_document_chunks(self, document_id: str) -> List[Dict]:
        """Get all chunks for a specific document."""
        client = self._get_qdrant_client()

        results, _ = client.scroll(
            collection_name=self.collection_name,
            scroll_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="document_id",
                        match=models.MatchValue(value=document_id)
                    )
                ]
            ),
            limit=100,
        )

        return [
            {
                "chunk_index": r.payload.get("chunk_index"),
                "content": r.payload.get("chunk_text"),
            }
            for r in sorted(results, key=lambda x: x.payload.get("chunk_index", 0))
        ]

    async def delete_document(self, document_id: str) -> Dict:
        """Delete all chunks for a document."""
        client = self._get_qdrant_client()

        client.delete(
            collection_name=self.collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="document_id",
                            match=models.MatchValue(value=document_id)
                        )
                    ]
                )
            )
        )

        return {"status": "deleted", "document_id": document_id}

    async def get_stats(self) -> Dict:
        """Get knowledge base statistics."""
        client = self._get_qdrant_client()

        try:
            info = client.get_collection(self.collection_name)
            return {
                "total_chunks": info.points_count,
                "vector_size": info.config.params.vectors.size,
                "status": "connected"
            }
        except Exception as e:
            return {
                "total_chunks": 0,
                "status": f"error: {str(e)}"
            }


# Singleton instance
knowledge_service = KnowledgeService()
