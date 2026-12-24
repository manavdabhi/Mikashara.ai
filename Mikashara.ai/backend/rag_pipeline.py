# backend/rag_pipeline.py
import logging
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings
from backend.config import CHROMA_PERSIST_DIR, TOP_K_DOCUMENTS, TOP_K_STATUTES
from backend.llm import get_embeddings_model

logger = logging.getLogger(__name__)

# Persistent ChromaDB client
_chroma_client = chromadb.PersistentClient(path=str(CHROMA_PERSIST_DIR))

def get_chroma_client():
    return _chroma_client

def get_document_collection():
    return _chroma_client.get_or_create_collection(
        name="case_documents",
        metadata={"hnsw:space": "cosine"}
    )

def get_statute_collection():
    return _chroma_client.get_or_create_collection(
        name="statutes",
        metadata={"hnsw:space": "cosine"}
    )

def index_document_chunks(case_id: int, document_id: int, filename: str, chunks: List[Dict[str, Any]]) -> List[str]:
    """
    Computes embeddings using Ollama and stores chunks into ChromaDB with metadata.
    Returns the list of generated vector IDs.
    """
    if not chunks:
        return []

    collection = get_document_collection()
    embeddings_model = get_embeddings_model()

    texts = [c["chunk_text"] for c in chunks]
    ids = [f"doc_{document_id}_chunk_{i}" for i in range(len(chunks))]
    metadatas = [
        {
            "case_id": int(case_id),
            "document_id": int(document_id),
            "filename": filename,
            "page_number": int(c["page_number"])
        }
        for c in chunks
    ]

    # Ollama's model runner can fail on very large embedding requests.
    batch_size = 16
    for start in range(0, len(texts), batch_size):
        end = start + batch_size
        collection.add(
            ids=ids[start:end],
            embeddings=embeddings_model.embed_documents(texts[start:end]),
            documents=texts[start:end],
            metadatas=metadatas[start:end],
        )

    return ids

def retrieve_case_chunks(question: str, case_id: Optional[int] = None, document_id: Optional[int] = None, top_k: int = TOP_K_DOCUMENTS) -> List[Dict[str, Any]]:
    """
    Retrieves top_k most relevant document chunks for the given question.
    Can be filtered by case_id or specific document_id.
    """
    collection = get_document_collection()
    # Chroma raises on query when indexing has not produced any vectors yet.
    # A document record may still exist if its embedding/index step failed.
    if collection.count() == 0:
        return []
    embeddings_model = get_embeddings_model()

    query_embedding = embeddings_model.embed_query(question)

    where_filter = None
    if document_id:
        where_filter = {"document_id": int(document_id)}
    elif case_id:
        where_filter = {"case_id": int(case_id)}

    kwargs = {
        "query_embeddings": [query_embedding],
        "n_results": top_k
    }
    if where_filter:
        kwargs["where"] = where_filter

    results = collection.query(**kwargs)

    retrieved = []
    if results and "documents" in results and results["documents"]:
        docs = results["documents"][0]
        metas = results["metadatas"][0] if "metadatas" in results else [{}] * len(docs)
        distances = results["distances"][0] if "distances" in results else [0.0] * len(docs)

        for doc_text, meta, dist in zip(docs, metas, distances):
            retrieved.append({
                "chunk_text": doc_text,
                "document_id": meta.get("document_id"),
                "filename": meta.get("filename", "Unknown Document"),
                "page_number": meta.get("page_number", 1),
                "case_id": meta.get("case_id"),
                "similarity_score": round(1.0 - dist, 4) if dist is not None else 1.0
            })

    return retrieved

def delete_document_vectors(document_id: int):
    """Removes all vectors associated with a document."""
    collection = get_document_collection()
    collection.delete(where={"document_id": int(document_id)})

def delete_case_vectors(case_id: int):
    """Removes all vectors associated with a case."""
    collection = get_document_collection()
    collection.delete(where={"case_id": int(case_id)})
