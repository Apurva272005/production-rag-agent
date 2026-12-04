from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="student")  # admin, faculty, student
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class DocumentRecord(Base):
    __tablename__ = "documents"

    source_id = Column(String(255), primary_key=True, index=True)
    file_name = Column(String(255), nullable=False)
    uploaded_by = Column(String(255), nullable=False)
    visibility = Column(String(50), nullable=False, default="public")  # public, private
    owner_id = Column(String(255), nullable=True, index=True)
    department = Column(String(255), nullable=True, index=True)
    doc_id = Column(String(255), nullable=True, index=True)
    file_path = Column(String(1024), nullable=True)
    active_version_id = Column(String(36), nullable=True, index=True)
    chunks_count = Column(Integer, default=0, nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class QueryLog(Base):
    __tablename__ = "query_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(String(255), nullable=False, index=True)
    user_role = Column(String(50), nullable=True)
    question = Column(Text, nullable=False)
    source_id = Column(String(255), nullable=True)
    num_contexts = Column(Integer, default=0, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    actor_id = Column(String(255), nullable=False, index=True)
    actor_role = Column(String(50), nullable=False)
    action = Column(String(100), nullable=False, index=True)
    resource_id = Column(String(255), nullable=True)
    details = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)


class RevokedClerkToken(Base):
    """Local denylist entry so a logged-out JWT cannot be reused until expiry."""

    __tablename__ = "revoked_clerk_tokens"

    token_hash = Column(String(64), primary_key=True)
    session_id = Column(String(255), nullable=True, index=True)
    user_id = Column(String(255), nullable=False, index=True)
    revoked_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False, index=True)

class DocumentVersion(Base):
    __tablename__ = "document_versions"

    id = Column(String(36), primary_key=True)
    source_id = Column(String(255), nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(1024), nullable=False)
    checksum = Column(String(64), nullable=False)
    uploaded_by = Column(String(255), nullable=False)
    owner_id = Column(String(255), nullable=True)
    visibility = Column(String(50), nullable=False)
    department = Column(String(255), nullable=True)
    status = Column(String(24), nullable=False, index=True, default="queued")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    lease_until = Column(DateTime, nullable=True)
    lease_token = Column(String(36), nullable=True)
    attempts = Column(Integer, nullable=False, default=0)
    embedding_model = Column(String(128), nullable=True)
    chunks_count = Column(Integer, nullable=False, default=0)
    error = Column(String(255), nullable=True)


class IndexedChunk(Base):
    __tablename__ = "rag_chunks"

    id = Column(String(36), primary_key=True)
    version_id = Column(String(36), nullable=False, index=True)
    page_number = Column(Integer, nullable=False)
    ocr_used = Column(Boolean, nullable=False)
    text = Column(Text, nullable=False)
    token_count = Column(Integer, nullable=False)


class ChunkTerm(Base):
    __tablename__ = "rag_chunk_terms"

    term = Column(String(100), primary_key=True)
    chunk_id = Column(String(36), primary_key=True, index=True)
    frequency = Column(Integer, nullable=False)
