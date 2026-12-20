# backend/statute_retrieval.py
import logging
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from backend.config import TOP_K_STATUTES
from backend.db import Statute
from backend.llm import get_embeddings_model
from backend.rag_pipeline import get_statute_collection

logger = logging.getLogger(__name__)

# Curated legal statute sample dataset for Indian & Common Legal scenarios (Contracts, Evidence, Penal/Dispute)
DEFAULT_STATUTES = [
    {
        "act_name": "Indian Contract Act, 1872",
        "section": "Section 10",
        "title": "What agreements are contracts",
        "content": "All agreements are contracts if they are made by the free consent of parties competent to contract, for a lawful consideration and with a lawful object, and are not hereby expressly declared to be void."
    },
    {
        "act_name": "Indian Contract Act, 1872",
        "section": "Section 27",
        "title": "Agreement in restraint of trade, void",
        "content": "Every agreement by which any one is restrained from exercising a lawful profession, trade or business of any kind, is to that extent void, saving an exception for sale of goodwill."
    },
    {
        "act_name": "Indian Contract Act, 1872",
        "section": "Section 39",
        "title": "Effect of refusal of party to perform promise wholly",
        "content": "When a party to a contract has refused to perform, or disabled himself from performing, his promise in its entirety, the promisee may put an end to the contract, unless he has signified, by words or conduct, his acquiescence in its continuance."
    },
    {
        "act_name": "Indian Contract Act, 1872",
        "section": "Section 73",
        "title": "Compensation for loss or damage caused by breach of contract",
        "content": "When a contract has been broken, the party who suffers by such breach is entitled to receive, from the party who has broken the contract, compensation for any loss or damage caused to him thereby, which naturally arose in the usual course of things from such breach, or which the parties knew, when they made the contract, to be likely to result from the breach of it."
    },
    {
        "act_name": "Indian Contract Act, 1872",
        "section": "Section 74",
        "title": "Compensation for breach of contract where penalty stipulated for",
        "content": "When a contract has been broken, if a sum is named in the contract as the amount to be paid in case of such breach, or if the contract contains any other stipulation by way of penalty, the party complaining of the breach is entitled, whether or not actual damage or loss is proved to have been caused thereby, to receive from the party who has broken the contract reasonable compensation not exceeding the amount so named."
    },
    {
        "act_name": "Arbitration and Conciliation Act, 1996",
        "section": "Section 7",
        "title": "Arbitration agreement",
        "content": "An arbitration agreement means an agreement by the parties to submit to arbitration all or certain disputes which have arisen or which may arise between them in respect of a defined legal relationship, whether contractual or not. An arbitration agreement shall be in writing."
    },
    {
        "act_name": "Arbitration and Conciliation Act, 1996",
        "section": "Section 8",
        "title": "Power to refer parties to arbitration where there is an arbitration agreement",
        "content": "A judicial authority, before which an action is brought in a matter which is the subject of an arbitration agreement shall, if a party to the arbitration agreement or any person claiming through or under him applies not later than the date of submitting his first statement on the substance of the dispute, refer the parties to arbitration."
    },
    {
        "act_name": "Information Technology Act, 2000",
        "section": "Section 65B",
        "title": "Admissibility of electronic records",
        "content": "Any information contained in an electronic record which is printed on a paper, stored, recorded or copied in optical or magnetic media produced by a computer shall be deemed to be also a document, and shall be admissible in any proceedings, without further proof or production of the original, subject to compliance with prescribed conditions."
    },
    {
        "act_name": "Specific Relief Act, 1963",
        "section": "Section 14",
        "title": "Contracts not specifically enforceable",
        "content": "The following contracts cannot be specifically enforced, namely: (a) where a party has obtained substituted performance; (b) a contract the performance of which involves the performance of a continuous duty which the court cannot supervise; (c) a contract which is so dependent on the personal qualifications of the parties; and (d) a contract which is in its nature determinable."
    }
]

def seed_statutes_if_empty(db_session: Session):
    """Initializes the database and ChromaDB collection with default legal acts."""
    count = db_session.query(Statute).count()
    if count > 0:
        return

    collection = get_statute_collection()
    embeddings_model = get_embeddings_model()

    texts_to_embed = []
    statute_records = []

    for s in DEFAULT_STATUTES:
        stat_obj = Statute(
            act_name=s["act_name"],
            section=s["section"],
            title=s["title"],
            content=s["content"]
        )
        db_session.add(stat_obj)
        statute_records.append(stat_obj)
        
        embed_repr = f"Act: {s['act_name']}\nSection: {s['section']} - {s['title']}\nContent: {s['content']}"
        texts_to_embed.append(embed_repr)

    db_session.flush()

    try:
        embeddings = embeddings_model.embed_documents(texts_to_embed)
        ids = [f"statute_{stat.id}" for stat in statute_records]
        metadatas = [
            {
                "statute_id": stat.id,
                "act_name": stat.act_name,
                "section": stat.section,
                "title": stat.title or ""
            }
            for stat in statute_records
        ]
        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts_to_embed,
            metadatas=metadatas
        )
        for stat, vid in zip(statute_records, ids):
            stat.chroma_vector_id = vid
        db_session.commit()
        logger.info(f"Seeded {len(statute_records)} statute provisions into vector store.")
    except Exception as e:
        logger.error(f"Error embedding statutes during seed: {e}")
        db_session.commit()

def search_statutes(query: str, top_k: int = TOP_K_STATUTES) -> List[Dict[str, Any]]:
    """Retrieves relevant legal statutes for a given natural language search query."""
    collection = get_statute_collection()
    if collection.count() == 0:
        return []

    embeddings_model = get_embeddings_model()
    query_emb = embeddings_model.embed_query(query)

    results = collection.query(
        query_embeddings=[query_emb],
        n_results=top_k
    )

    statute_results = []
    if results and "documents" in results and results["documents"]:
        docs = results["documents"][0]
        metas = results["metadatas"][0] if "metadatas" in results else [{}] * len(docs)
        distances = results["distances"][0] if "distances" in results else [0.0] * len(docs)

        for doc_text, meta, dist in zip(docs, metas, distances):
            statute_results.append({
                "statute_id": meta.get("statute_id"),
                "act_name": meta.get("act_name"),
                "section": meta.get("section"),
                "title": meta.get("title"),
                "content": doc_text,
                "similarity_score": round(1.0 - dist, 4) if dist is not None else 1.0
            })

    return statute_results