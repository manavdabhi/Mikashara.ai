# backend/llm.py
import logging
from typing import List
import ollama
from langchain_ollama import ChatOllama, OllamaEmbeddings
from backend.config import (
    OLLAMA_BASE_URL,
    OLLAMA_LLM_MODEL,
    OLLAMA_EMBED_MODEL,
    OLLAMA_KEEP_ALIVE,
    OLLAMA_EMBED_KEEP_ALIVE_SECONDS,
)

logger = logging.getLogger(__name__)

_active_llm_model = OLLAMA_LLM_MODEL
_active_embed_model = OLLAMA_EMBED_MODEL

def get_active_models() -> dict:
    """Returns the currently selected LLM and embedding model names."""
    return {
        "llm_model": _active_llm_model,
        "embed_model": _active_embed_model,
    }

def set_active_models(llm_model: str | None = None, embed_model: str | None = None) -> dict:
    """Updates the active LLM and/or embedding model at runtime."""
    global _active_llm_model, _active_embed_model
    if llm_model and llm_model.strip():
        _active_llm_model = llm_model.strip()
    if embed_model and embed_model.strip():
        _active_embed_model = embed_model.strip()
    return get_active_models()

def check_ollama_status() -> dict:
    """Checks whether the Ollama server is running and which models are installed."""
    active_llm = _active_llm_model
    active_embed = _active_embed_model
    try:
        client = ollama.Client(host=OLLAMA_BASE_URL)
        models_resp = client.list()
        # models can be dict or objects
        models = [m.model if hasattr(m, 'model') else m.get('name', '') for m in models_resp.get('models', [])]
        return {
            "connected": True,
            "models": models,
            "active_llm_model": active_llm,
            "active_embed_model": active_embed,
            "llm_available": any(active_llm in m for m in models),
            "embed_available": any(active_embed in m for m in models)
        }
    except Exception as e:
        logger.error(f"Ollama connection check failed: {e}")
        return {
            "connected": False,
            "models": [],
            "active_llm_model": active_llm,
            "active_embed_model": active_embed,
            "llm_available": False,
            "embed_available": False,
            "error": str(e)
        }

def get_chat_model(temperature: float = 0.1) -> ChatOllama:
    """Returns a ChatOllama instance configured for legal QA (low temperature)."""
    return ChatOllama(
        base_url=OLLAMA_BASE_URL,
        model=_active_llm_model,
        temperature=temperature,
        keep_alive=OLLAMA_KEEP_ALIVE,
    )

def get_embeddings_model() -> OllamaEmbeddings:
    """Returns an OllamaEmbeddings instance."""
    return OllamaEmbeddings(
        base_url=OLLAMA_BASE_URL,
        model=_active_embed_model,
        keep_alive=OLLAMA_EMBED_KEEP_ALIVE_SECONDS,
    )

def warmup_chat_model() -> None:
    """Load the configured chat model into Ollama and retain it in memory."""
    get_chat_model(temperature=0).invoke("Reply with OK.")
