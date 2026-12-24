# backend/langchain_chains.py
import logging
from typing import List, Dict, Any, Tuple
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from backend.llm import get_chat_model

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are Mikashara.ai, an offline legal assistant specializing in document analysis and statutory cross-referencing.
Your primary duty is accuracy and strict adherence to provided source documents.

RULES:
1. Answer the question relying ONLY on the provided context passages below.
2. For EVERY claim or fact you state, you MUST cite the source passage using the exact format: [Document: <filename>, Page: <page_number>] or [Statute: <act_name>, Section: <section>].
3. If the context does not contain sufficient information to answer the question, clearly state: "The provided documents do not contain sufficient information to answer this question." Do not fabricate answers or invent facts.
4. Maintain a formal, objective, and neutral legal tone. Do NOT provide legal advice or legal strategy recommendations.
5. Treat bundled statute excerpts as illustrative reference material, and state that current official text must be checked.
"""

QA_PROMPT = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", """CONTEXT PASSAGES:
{context}

USER QUESTION:
{question}

Provide your detailed, cited answer below:""")
])

def format_context_passages(doc_chunks: List[Dict[str, Any]], statute_chunks: List[Dict[str, Any]] = None) -> str:
    """Formats retrieved document chunks and statute chunks into a citable context block."""
    context_lines = []

    if doc_chunks:
        context_lines.append("=== CASE DOCUMENT PASSAGES ===")
        for i, doc in enumerate(doc_chunks, start=1):
            context_lines.append(
                f"[Document: {doc['filename']}, Page: {doc['page_number']}]\n{doc['chunk_text']}\n"
            )

    if statute_chunks:
        context_lines.append("=== STATUTE PROVISIONS ===")
        for j, stat in enumerate(statute_chunks, start=1):
            act = stat.get("act_name", "Statute")
            sec = stat.get("section", "")
            title = stat.get("title", "")
            content = stat.get("content", "")
            context_lines.append(
                f"[Statute: {act}, Section: {sec} - {title}]\n{content}\n"
            )

    return "\n".join(context_lines)

def run_qa_chain(question: str, doc_chunks: List[Dict[str, Any]], statute_chunks: List[Dict[str, Any]] = None) -> str:
    """Invokes the LangChain RAG pipeline with strict citation constraints."""
    if not doc_chunks and not statute_chunks:
        return "No relevant context found in the uploaded documents or statute corpus to answer this question."

    context_str = format_context_passages(doc_chunks, statute_chunks)
    chat_llm = get_chat_model(temperature=0.1)
    chain = QA_PROMPT | chat_llm | StrOutputParser()

    try:
        response = chain.invoke({
            "context": context_str,
            "question": question
        })
        return response
    except Exception as e:
        logger.error(f"Error executing LangChain QA chain: {e}")
        return f"Error communicating with local LLM: {str(e)}"
