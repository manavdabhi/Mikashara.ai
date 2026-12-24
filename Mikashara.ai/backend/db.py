# backend/db.py
from datetime import datetime, timezone
from sqlalchemy import create_engine, Column, Integer, String, Text, ForeignKey, DateTime, event
from sqlalchemy.orm import declarative_base, relationship, sessionmaker, scoped_session
from backend.config import SQLALCHEMY_DATABASE_URL

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}
)

@event.listens_for(engine, "connect")
def enable_sqlite_foreign_keys(connection, _record):
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

SessionLocal = scoped_session(sessionmaker(autocommit=False, autoflush=False, bind=engine))
Base = declarative_base()

class Case(Base):
    __tablename__ = 'cases'
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    owner_username = Column(String(255), nullable=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    documents = relationship("Document", back_populates="case", cascade="all, delete-orphan")
    chat_history = relationship("ChatHistory", back_populates="case", cascade="all, delete-orphan")

class Document(Base):
    __tablename__ = 'documents'
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    filepath = Column(String(500), nullable=True)
    upload_timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    page_count = Column(Integer, nullable=False, default=0)
    case_id = Column(Integer, ForeignKey('cases.id', ondelete="CASCADE"), nullable=True)
    extracted_text = Column(Text, nullable=True) # Full text for direct searching / reading

    case = relationship("Case", back_populates="documents")
    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")

class Chunk(Base):
    __tablename__ = 'chunks'
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('documents.id', ondelete="CASCADE"), nullable=False)
    page_number = Column(Integer, nullable=False)
    chunk_text = Column(Text, nullable=False)
    chroma_vector_id = Column(String(255), nullable=False, index=True)

    document = relationship("Document", back_populates="chunks")

class ChatHistory(Base):
    __tablename__ = 'chat_history'
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey('cases.id', ondelete="CASCADE"), nullable=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    citations = Column(Text, nullable=True) # Stored as JSON string
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    case = relationship("Case", back_populates="chat_history")

class Statute(Base):
    __tablename__ = 'statutes'
    id = Column(Integer, primary_key=True, index=True)
    act_name = Column(String(255), nullable=False)
    section = Column(String(100), nullable=False)
    title = Column(String(255), nullable=True)
    content = Column(Text, nullable=False)
    chroma_vector_id = Column(String(255), nullable=True, index=True)

def init_db():
    Base.metadata.create_all(bind=engine)
    # Add ownership to existing project databases without discarding existing cases.
    with engine.begin() as connection:
        columns = {row[1] for row in connection.exec_driver_sql("PRAGMA table_info(cases)")}
        if "owner_username" not in columns:
            connection.exec_driver_sql("ALTER TABLE cases ADD COLUMN owner_username VARCHAR(255)")
            connection.exec_driver_sql("CREATE INDEX IF NOT EXISTS ix_cases_owner_username ON cases (owner_username)")
    return SessionLocal

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
