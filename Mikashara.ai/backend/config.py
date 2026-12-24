import os
from pathlib import Path
from dotenv import load_dotenv

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
DATA_DIR = Path(os.environ.get("MIKASHARA_DATA_DIR", Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Mikashara.ai"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Storage directories
UPLOAD_DIR = DATA_DIR / "uploads"
CHROMA_PERSIST_DIR = DATA_DIR / "chroma_db"
STATUTES_DIR = DATA_DIR / "statutes"
SQLITE_DB_PATH = DATA_DIR / "db.sqlite3"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
CHROMA_PERSIST_DIR.mkdir(parents=True, exist_ok=True)
STATUTES_DIR.mkdir(parents=True, exist_ok=True)

# Database
SQLALCHEMY_DATABASE_URL = f"sqlite:///{SQLITE_DB_PATH.as_posix()}"

# Ollama models and settings
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_LLM_MODEL = os.getenv("OLLAMA_LLM_MODEL", "qwen3:8b")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
OLLAMA_KEEP_ALIVE = os.getenv("OLLAMA_KEEP_ALIVE", "24h")
# langchain-ollama's embeddings client requires keep_alive as seconds (int).
OLLAMA_EMBED_KEEP_ALIVE_SECONDS = int(os.getenv("OLLAMA_EMBED_KEEP_ALIVE_SECONDS", "86400"))

# Retrieval & Chunking Settings
TOP_K_DOCUMENTS = int(os.getenv("TOP_K_DOCUMENTS", "4"))
TOP_K_STATUTES = int(os.getenv("TOP_K_STATUTES", "3"))
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "800"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))
ENABLE_OCR = os.getenv("ENABLE_OCR", "true").lower() in ("true", "1", "yes")

# API Settings
FASTAPI_HOST = os.getenv("FASTAPI_HOST", "127.0.0.1")
FASTAPI_PORT = int(os.getenv("FASTAPI_PORT", "8000"))
API_BASE_URL = f"http://{FASTAPI_HOST}:{FASTAPI_PORT}"
