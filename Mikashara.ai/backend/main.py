# backend/main.py
import json
import logging
import sqlite3
import os
import hmac
from uuid import uuid4
from typing import List, Optional, Dict, Any
from pathlib import Path
from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.config import UPLOAD_DIR, TOP_K_DOCUMENTS, TOP_K_STATUTES, OLLAMA_LLM_MODEL
from backend.db import init_db, get_db, Case, Document, Chunk, ChatHistory, Statute
from backend.ingestion import extract_pages_from_pdf
from backend.chunking import clause_aware_chunking
from backend.rag_pipeline import (
    index_document_chunks,
    retrieve_case_chunks,
    delete_document_vectors,
    delete_case_vectors
)
from backend.statute_retrieval import search_statutes, seed_statutes_if_empty
from backend.langchain_chains import run_qa_chain
from backend.llm import check_ollama_status, warmup_chat_model, get_active_models, set_active_models
from app.user_db import (
    create_user,
    authenticate_user,
    get_user_stats,
    increment_user_stats,
    get_db_connection,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("legal_backend")

from contextlib import asynccontextmanager

# Initialize tables immediately on module load
init_db()

def repair_documents_without_chunks(db: Session) -> None:
    """Re-index saved PDFs whose earlier embedding step failed before chunks were saved."""
    documents = db.query(Document).all()
    for document in documents:
        if db.query(Chunk.id).filter(Chunk.document_id == document.id).first():
            continue
        pdf_path = Path(document.filepath or "")
        if not pdf_path.is_file():
            logger.warning("Cannot repair document %s: source PDF is missing at %s", document.id, pdf_path)
            continue
        try:
            pages_data, page_count = extract_pages_from_pdf(str(pdf_path))
            chunks = clause_aware_chunking(pages_data)
            if not chunks:
                logger.warning("Cannot repair document %s: no text was extracted", document.id)
                continue
            vector_ids = index_document_chunks(
                case_id=document.case_id,
                document_id=document.id,
                filename=document.filename,
                chunks=chunks,
            )
            for chunk_data, vector_id in zip(chunks, vector_ids):
                db.add(Chunk(
                    document_id=document.id,
                    page_number=chunk_data["page_number"],
                    chunk_text=chunk_data["chunk_text"],
                    chroma_vector_id=vector_id,
                ))
            document.page_count = page_count
            db.commit()
            logger.info("Re-indexed document %s with %s chunks", document.id, len(vector_ids))
        except Exception:
            db.rollback()
            try:
                delete_document_vectors(document.id)
            except Exception:
                logger.exception("Could not clean up partial vectors for document %s", document.id)
            logger.exception("Could not repair document %s during startup", document.id)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Keep desktop startup independent of Ollama and model downloads.
    init_db()
    logger.info("Database initialized.")
    yield
    # Shutdown logic (if any)

app = FastAPI(
    title="Legal Document Q&A & Statute Cross-Reference API",
    description="Local Mikashara.ai backend powered by FastAPI, LangChain, ChromaDB, and Ollama.",
    version="1.0.0",
    lifespan=lifespan
)

@app.middleware("http")
async def desktop_only(request: Request, call_next):
    token = os.environ.get("MIKASHARA_DESKTOP_TOKEN")
    if token and not hmac.compare_digest(request.headers.get("x-desktop-token", ""), token):
        return JSONResponse({"detail": "Desktop access required"}, status_code=403)
    return await call_next(request)

# --- Pydantic Schemas ---
class CaseCreate(BaseModel):
    name: str
    description: Optional[str] = None

class CaseResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    created_at: Any
    document_count: int = 0

class QueryRequest(BaseModel):
    question: str
    case_id: Optional[int] = None
    document_id: Optional[int] = None
    include_statutes: bool = True
    top_k: int = TOP_K_DOCUMENTS

class QueryResponse(BaseModel):
    answer: str
    document_citations: List[Dict[str, Any]]
    statute_citations: List[Dict[str, Any]]

class StatuteSearchRequest(BaseModel):
    query: str
    top_k: int = TOP_K_STATUTES

class StatuteCrossReferenceRequest(BaseModel):
    statute_text: str
    case_id: Optional[int] = None
    top_k: int = 4

class UserSignupRequest(BaseModel):
    username: str
    password: str

class UserLoginRequest(BaseModel):
    username: str
    password: str

class ModelSettingsRequest(BaseModel):
    llm_model: Optional[str] = None
    embed_model: Optional[str] = None

# --- API Endpoints ---

@app.get("/ready")
def ready():
    return {"status": "ready"}

@app.get("/health")
def health_check():
    ollama_info = check_ollama_status()
    return {
        "status": "online",
        "ollama": ollama_info
    }

@app.get("/settings/models")
def get_model_settings():
    return {
        **get_active_models(),
        "ollama": check_ollama_status()
    }

@app.post("/settings/models")
def update_model_settings(req: ModelSettingsRequest):
    updated = set_active_models(llm_model=req.llm_model, embed_model=req.embed_model)
    with next(get_db()) as db:
        seed_statutes_if_empty(db)
    return {
        "success": True,
        **updated
    }

# User Authentication Endpoints
@app.post("/api/auth/signup")
def signup(user_data: UserSignupRequest):
    username = user_data.username.strip()
    password = user_data.password.strip()
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password are required.")
    success, message = create_user(username, password)
    if success:
        return {"success": True, "message": message}
    else:
        raise HTTPException(status_code=400, detail=message)

@app.post("/api/auth/login")
def login(user_data: UserLoginRequest):
    username = user_data.username.strip()
    password = user_data.password.strip()
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password are required.")
    success, result = authenticate_user(username, password)
    if success:
        return {"success": True, "message": "Login successful.", "username": username, "user_id": result['id']}
    else:
        raise HTTPException(status_code=401, detail=result)

@app.get("/api/users/stats/{username}")
def get_user_stats_endpoint(username: str):
    stats = get_user_stats(username)
    return {"success": True, **stats}

@app.get("/api/status")
def api_status():
    """Compatibility status endpoint previously served by the Flask API."""
    health = health_check()
    ollama = health.get("ollama", {})
    return {
        "status": "online",
        "backend_status": health.get("status", "unknown"),
        "ollama_connected": ollama.get("connected", False),
    }

@app.get("/api/users/count")
def get_user_count():
    try:
        with get_db_connection() as conn:
            count = conn.execute("SELECT COUNT(*) AS count FROM users").fetchone()["count"]
        return {"success": True, "user_count": count}
    except sqlite3.Error:
        logger.exception("Could not read user count")
        raise HTTPException(status_code=500, detail="Could not read user count.")

# Case Management
@app.post("/cases", response_model=CaseResponse)
def create_case(case_data: CaseCreate, username: str = Query(...), db: Session = Depends(get_db)):
    case = Case(name=case_data.name, description=case_data.description, owner_username=username)
    db.add(case)
    db.commit()
    db.refresh(case)

    # Increment user stats if username provided
    if username:
        increment_user_stats(username, "case")

    return CaseResponse(
        id=case.id,
        name=case.name,
        description=case.description,
        created_at=case.created_at,
        document_count=0
    )

@app.get("/cases", response_model=List[CaseResponse])
def list_cases(username: str = Query(...), db: Session = Depends(get_db)):
    cases = db.query(Case).filter(Case.owner_username == username).order_by(Case.created_at.desc()).all()
    res = []
    for c in cases:
        res.append(CaseResponse(
            id=c.id,
            name=c.name,
            description=c.description,
            created_at=c.created_at,
            document_count=len(c.documents)
        ))
    return res

@app.delete("/cases/{case_id}")
def delete_case(case_id: int, username: str = Query(...), db: Session = Depends(get_db)):
    case = db.query(Case).filter(Case.id == case_id, Case.owner_username == username).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    delete_case_vectors(case_id)
    for document in case.documents:
        Path(document.filepath).unlink(missing_ok=True)
    db.delete(case)
    db.commit()
    return {"message": f"Case {case_id} deleted successfully."}

# Document Management & Upload
@app.post("/upload")
def upload_document(
    case_id: int,
    username: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    case = db.query(Case).filter(Case.id == case_id, Case.owner_username == username).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    # Save uploaded file
    safe_filename = Path(file.filename or "upload.pdf").name
    if not safe_filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    contents = file.file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded PDF is empty.")
    if len(contents) > 50 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF files must be 50 MB or smaller.")
    if not contents.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="File is not a valid PDF.")
    save_path = UPLOAD_DIR / f"case_{case_id}_{uuid4().hex}.pdf"
    with open(save_path, "wb") as f:
        f.write(contents)

    # 1. PDF Text & OCR extraction
    try:
        pages_data, total_pages = extract_pages_from_pdf(str(save_path))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to process PDF: {e}")

    # Build full text for quick document library review
    full_text = "\n\n--- Page Break ---\n\n".join(
        [f"[Page {p['page_number']}{' (OCR)' if p['ocr_used'] else ''}]\n{p['text']}" for p in pages_data]
    )

    # Create DB record
    doc_record = Document(
        filename=safe_filename,
        filepath=str(save_path),
        page_count=total_pages,
        case_id=case_id,
        extracted_text=full_text
    )
    db.add(doc_record)
    db.commit()
    db.refresh(doc_record)

    # 2. Chunking
    chunks = clause_aware_chunking(pages_data)

    # 3. Vector Indexing in ChromaDB
    try:
        vector_ids = index_document_chunks(
            case_id=case_id,
            document_id=doc_record.id,
            filename=safe_filename,
            chunks=chunks
        )

        for chunk_data, vid in zip(chunks, vector_ids):
            chunk_obj = Chunk(
                document_id=doc_record.id,
                page_number=chunk_data["page_number"],
                chunk_text=chunk_data["chunk_text"],
                chroma_vector_id=vid
            )
            db.add(chunk_obj)
        db.commit()
    except Exception as e:
        db.rollback()
        try:
            delete_document_vectors(doc_record.id)
        except Exception:
            logger.exception("Could not clean up partial vectors for document %s", doc_record.id)
        logger.exception("Error indexing chunks for document %s", doc_record.id)
        raise HTTPException(
            status_code=503,
            detail=f"PDF text was extracted, but RAG indexing failed: {e}. Restart the backend to retry indexing saved PDFs.",
        ) from e

    # Increment user stats if username provided
    if username:
        increment_user_stats(username, "document")

    return {
        "document_id": doc_record.id,
        "filename": safe_filename,
        "page_count": total_pages,
        "chunks_count": len(chunks),
        "message": "Document parsed, chunked, and indexed successfully."
    }

@app.get("/cases/{case_id}/documents")
def get_case_documents(case_id: int, username: str, db: Session = Depends(get_db)):
    if not db.query(Case.id).filter(Case.id == case_id, Case.owner_username == username).first():
        raise HTTPException(status_code=404, detail="Case not found")
    docs = db.query(Document).filter(Document.case_id == case_id).all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "page_count": d.page_count,
            "upload_timestamp": d.upload_timestamp,
            "chunk_count": len(d.chunks)
        }
        for d in docs
    ]

@app.get("/documents/{document_id}")
def get_document_details(document_id: int, username: str, db: Session = Depends(get_db)):
    doc = db.query(Document).join(Case).filter(Document.id == document_id, Case.owner_username == username).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return {
        "id": doc.id,
        "filename": doc.filename,
        "page_count": doc.page_count,
        "upload_timestamp": doc.upload_timestamp,
        "extracted_text": doc.extracted_text
    }

@app.delete("/documents/{document_id}")
def delete_document(document_id: int, username: str, db: Session = Depends(get_db)):
    doc = db.query(Document).join(Case).filter(Document.id == document_id, Case.owner_username == username).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    delete_document_vectors(document_id)
    Path(doc.filepath).unlink(missing_ok=True)
    db.delete(doc)
    db.commit()
    return {"message": f"Document {document_id} deleted."}

# Query & Q&A
@app.post("/query", response_model=QueryResponse)
def query_case(req: QueryRequest, username: str, db: Session = Depends(get_db)):
    if not req.case_id:
        raise HTTPException(status_code=400, detail="Choose a case before asking a question.")
    if req.case_id and not db.query(Case.id).filter(Case.id == req.case_id, Case.owner_username == username).first():
        raise HTTPException(status_code=404, detail="Case not found")
    if req.document_id:
        owned_document = db.query(Document.id).join(Case).filter(
            Document.id == req.document_id, Case.owner_username == username
        ).first()
        if not owned_document:
            raise HTTPException(status_code=404, detail="Document not found")
    # 1. Retrieve relevant case document chunks
    try:
        doc_chunks = retrieve_case_chunks(
            question=req.question,
            case_id=req.case_id,
            document_id=req.document_id,
            top_k=req.top_k
        )
    except Exception as exc:
        logger.exception("Document retrieval failed for case %s", req.case_id)
        raise HTTPException(status_code=503, detail=f"Document retrieval failed: {exc}") from exc

    # 2. Optionally retrieve relevant statutes
    statute_chunks = []
    if req.include_statutes:
        try:
            seed_statutes_if_empty(db)
            statute_chunks = search_statutes(query=req.question, top_k=TOP_K_STATUTES)
        except Exception as exc:
            logger.exception("Statute retrieval failed")
            raise HTTPException(status_code=503, detail=f"Statute retrieval failed: {exc}") from exc

    # 3. Invoke LangChain RAG pipeline
    answer = run_qa_chain(
        question=req.question,
        doc_chunks=doc_chunks,
        statute_chunks=statute_chunks
    )

    # 4. Save to chat history if case_id is provided
    citations_data = {
        "document_citations": doc_chunks,
        "statute_citations": statute_chunks
    }
    if req.case_id:
        chat_entry = ChatHistory(
            case_id=req.case_id,
            question=req.question,
            answer=answer,
            citations=json.dumps(citations_data)
        )
        db.add(chat_entry)
        db.commit()

        # Increment user stats if username provided
        if username:
            increment_user_stats(username, "question")

    return QueryResponse(
        answer=answer,
        document_citations=doc_chunks,
        statute_citations=statute_chunks
    )

# Chat History
@app.get("/history")
def get_chat_history(username: str, case_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(ChatHistory).join(Case).filter(Case.owner_username == username)
    if case_id:
        q = q.filter(ChatHistory.case_id == case_id)
    history = q.order_by(ChatHistory.timestamp.desc()).all()

    res = []
    for h in history:
        cits = {}
        try:
            if h.citations:
                cits = json.loads(h.citations)
        except Exception:
            pass
        res.append({
            "id": h.id,
            "case_id": h.case_id,
            "question": h.question,
            "answer": h.answer,
            "citations": cits,
            "timestamp": h.timestamp
        })
    return res

# Statutes
@app.get("/statutes/search")
def api_search_statutes(query: str, top_k: int = 5, db: Session = Depends(get_db)):
    seed_statutes_if_empty(db)
    return search_statutes(query=query, top_k=top_k)

@app.post("/statutes/cross-reference")
def api_statute_cross_reference(req: StatuteCrossReferenceRequest, username: str, db: Session = Depends(get_db)):
    """Given a statute provision text, finds matching clauses in uploaded case documents."""
    if not req.case_id:
        raise HTTPException(status_code=400, detail="Choose a case to search its documents.")
    if req.case_id and not db.query(Case.id).filter(Case.id == req.case_id, Case.owner_username == username).first():
        raise HTTPException(status_code=404, detail="Case not found")
    doc_matches = retrieve_case_chunks(
        question=req.statute_text,
        case_id=req.case_id,
        top_k=req.top_k
    )
    return {"matches": doc_matches}

if __name__ == "__main__":
    import uvicorn
    from backend.config import FASTAPI_HOST, FASTAPI_PORT
    uvicorn.run("backend.main:app", host=FASTAPI_HOST, port=FASTAPI_PORT, reload=True)
