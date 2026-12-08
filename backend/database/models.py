import os
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON, Enum
from sqlalchemy.orm import relationship, DeclarativeBase
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid
import enum

class Base(DeclarativeBase):
    pass

class UserRole(str, enum.Enum):
    ADMIN = "admin"
    USER = "user"
    VIEWER = "viewer"

class FileType(str, enum.Enum):
    CSV = "csv"
    EXCEL = "excel"
    PDF = "pdf"
    DOCX = "docx"

class User(Base):
    __tablename__ = "users"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.USER)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    uploaded_files = relationship("UploadedFile", back_populates="user", cascade="all, delete-orphan")
    api_keys = relationship("APIKey", back_populates="user", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="user", cascade="all, delete-orphan")
    forecasts = relationship("ForecastResult", back_populates="user", cascade="all, delete-orphan")
    sentiment_results = relationship("SentimentResult", back_populates="user", cascade="all, delete-orphan")
    anomaly_results = relationship("AnomalyResult", back_populates="user", cascade="all, delete-orphan")
    chat_sessions = relationship("ChatSession", back_populates="user", cascade="all, delete-orphan")
    investigations = relationship("Investigation", back_populates="user", cascade="all, delete-orphan")


class APIKey(Base):
    __tablename__ = "api_keys"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    provider = Column(String(50), nullable=False)
    encrypted_key = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    user = relationship("User", back_populates="api_keys")

class UploadedFile(Base):
    __tablename__ = "uploaded_files"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    original_name = Column(String(500), nullable=False)
    stored_name = Column(String(500), nullable=False)
    file_type = Column(Enum(FileType), nullable=False)
    file_size = Column(Integer)
    file_path = Column(String(1000), nullable=False)
    row_count = Column(Integer)
    column_count = Column(Integer)
    columns = Column(JSON)
    data_quality_score = Column(Float)
    preprocessing_metadata = Column(JSON)
    is_processed = Column(Boolean, default=False)
    cache_status = Column(String(50), default="ready")
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="uploaded_files")
    forecast_results = relationship("ForecastResult", back_populates="source_file")
    sentiment_results = relationship("SentimentResult", back_populates="source_file")
    anomaly_results = relationship("AnomalyResult", back_populates="source_file")
    investigation_sources = relationship("InvestigationSource", back_populates="source", cascade="all, delete-orphan")
    evidence = relationship("Evidence", back_populates="source")

class ForecastResult(Base):
    __tablename__ = "forecast_results"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    file_id = Column(UUID(as_uuid=True), ForeignKey("uploaded_files.id"), nullable=True, index=True)
    model_used = Column(String(50))
    date_column = Column(String(100))
    target_column = Column(String(100))
    forecast_periods = Column(Integer)
    forecast_data = Column(JSON)
    metrics = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="forecasts")
    source_file = relationship("UploadedFile", back_populates="forecast_results")

class SentimentResult(Base):
    __tablename__ = "sentiment_results"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    file_id = Column(UUID(as_uuid=True), ForeignKey("uploaded_files.id"), nullable=True, index=True)
    model_used = Column(String(100))
    text_column = Column(String(100))
    total_reviews = Column(Integer)
    positive_count = Column(Integer)
    neutral_count = Column(Integer)
    negative_count = Column(Integer)
    positive_pct = Column(Float)
    neutral_pct = Column(Float)
    negative_pct = Column(Float)
    sample_results = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="sentiment_results")
    source_file = relationship("UploadedFile", back_populates="sentiment_results")

class AnomalyResult(Base):
    __tablename__ = "anomaly_results"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    file_id = Column(UUID(as_uuid=True), ForeignKey("uploaded_files.id"), nullable=True, index=True)
    total_records = Column(Integer)
    anomaly_count = Column(Integer)
    anomaly_pct = Column(Float)
    anomalies = Column(JSON)
    feature_columns = Column(JSON)
    contamination = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="anomaly_results")
    source_file = relationship("UploadedFile", back_populates="anomaly_results")

class Report(Base):
    __tablename__ = "reports"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(UUID(as_uuid=True), ForeignKey("investigations.id"), nullable=True, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(500), nullable=False)
    report_type = Column(String(50)) # pdf, excel, csv
    status = Column(String(50), default="COMPLETED") # PENDING, GENERATING, COMPLETED, FAILED
    file_path = Column(String(1000)) # storage_location
    file_size = Column(Integer, nullable=True)
    report_version = Column(String(50), default="1.0")
    generation_error = Column(Text, nullable=True)
    configuration = Column(JSON, nullable=True) # options, source execution IDs
    extra_data = Column(JSON, nullable=True) # legacy
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    user = relationship("User", back_populates="reports")
    investigation = relationship("Investigation")


# ----- LEGACY CHAT MODELS -----
class ChatSession(Base):
    __tablename__ = "chat_sessions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(500), default="New Chat")
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="chat_sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("chat_sessions.id"), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    extra_data = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("ChatSession", back_populates="messages")


# ----- INSIGHTFORGE 2.0 FOUNDATION MODELS -----

class Investigation(Base):
    __tablename__ = "investigations"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(500), default="New Investigation")
    status = Column(String(50), default="active") # active, archived
    summary = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="investigations")
    sources = relationship("InvestigationSource", back_populates="investigation", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="investigation", cascade="all, delete-orphan")
    steps = relationship("Step", back_populates="investigation", cascade="all, delete-orphan")
    findings = relationship("Finding", back_populates="investigation", cascade="all, delete-orphan")


class InvestigationSource(Base):
    __tablename__ = "investigation_sources"
    investigation_id = Column(UUID(as_uuid=True), ForeignKey("investigations.id"), primary_key=True)
    source_id = Column(UUID(as_uuid=True), ForeignKey("uploaded_files.id"), primary_key=True)
    role_label = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True)
    attached_at = Column(DateTime, default=datetime.utcnow)

    investigation = relationship("Investigation", back_populates="sources")
    source = relationship("UploadedFile", back_populates="investigation_sources")


class Message(Base):
    __tablename__ = "messages"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(UUID(as_uuid=True), ForeignKey("investigations.id"), nullable=False, index=True)
    role = Column(String(50), nullable=False) # user, assistant, system
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    investigation = relationship("Investigation", back_populates="messages")


class Execution(Base):
    __tablename__ = "executions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(UUID(as_uuid=True), ForeignKey("investigations.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    query = Column(Text, nullable=False)
    status = Column(String(50), default="RECEIVED") # RECEIVED, PLANNING, EXECUTING, PARTIAL, COMPLETED, FAILED
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    warnings = Column(JSON, default=list)
    error_metadata = Column(JSON, nullable=True)
    finding_id = Column(UUID(as_uuid=True), ForeignKey('findings.id'), nullable=True)
    idempotency_key = Column(String, nullable=True, index=True)

    investigation = relationship("Investigation")
    steps = relationship("Step", back_populates="execution", cascade="all, delete-orphan")

class Step(Base):
    __tablename__ = "steps"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(UUID(as_uuid=True), ForeignKey("investigations.id"), nullable=False, index=True)
    execution_id = Column(UUID(as_uuid=True), ForeignKey("executions.id"), nullable=True, index=True)
    sequence_order = Column(Integer, default=0)
    step_type = Column(String(100), nullable=False) # planning, tool_execution, synthesis
    status = Column(String(50), default="pending") # pending, running, completed, failed
    error_message_safe = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    investigation = relationship("Investigation", back_populates="steps")
    execution = relationship("Execution", back_populates="steps")
    tool_runs = relationship("ToolRun", back_populates="step", cascade="all, delete-orphan")


class ToolRun(Base):
    __tablename__ = "tool_runs"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    step_id = Column(UUID(as_uuid=True), ForeignKey("steps.id"), nullable=False, index=True)
    investigation_id = Column(UUID(as_uuid=True), ForeignKey("investigations.id"), nullable=False, index=True)
    tool_id = Column(String(100), nullable=False)
    status = Column(String(50), default="running") # running, completed, failed
    input_json = Column(JSON, nullable=True)
    output_summary_json = Column(JSON, nullable=True)
    error_metadata = Column(JSON, nullable=True)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    latency_ms = Column(Integer, nullable=True)

    step = relationship("Step", back_populates="tool_runs")
    evidence = relationship("Evidence", back_populates="tool_run", cascade="all, delete-orphan")


class Evidence(Base):
    __tablename__ = "evidence"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(UUID(as_uuid=True), ForeignKey("investigations.id"), nullable=False, index=True)
    tool_run_id = Column(UUID(as_uuid=True), ForeignKey("tool_runs.id"), nullable=True, index=True)
    source_id = Column(UUID(as_uuid=True), ForeignKey("uploaded_files.id"), nullable=True, index=True)
    evidence_type = Column(String(100), nullable=False) # document_chunk, sql_result, forecast_result, etc.
    content_excerpt = Column(Text, nullable=True)
    artifact_reference = Column(String(500), nullable=True)
    location_json = Column(JSON, nullable=True) # e.g. page number, sql query text
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    tool_run = relationship("ToolRun", back_populates="evidence")
    source = relationship("UploadedFile", back_populates="evidence")
    finding_links = relationship("FindingEvidence", back_populates="evidence", cascade="all, delete-orphan")


class Finding(Base):
    __tablename__ = "findings"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(UUID(as_uuid=True), ForeignKey("investigations.id"), nullable=False, index=True)
    title = Column(String(500), nullable=True)
    body = Column(Text, nullable=False)
    finding_type = Column(String(100), nullable=True)
    status = Column(String(50), default="draft")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    investigation = relationship("Investigation", back_populates="findings")
    evidence_links = relationship("FindingEvidence", back_populates="finding", cascade="all, delete-orphan")


class FindingEvidence(Base):
    __tablename__ = "finding_evidence"
    finding_id = Column(UUID(as_uuid=True), ForeignKey("findings.id"), primary_key=True)
    evidence_id = Column(UUID(as_uuid=True), ForeignKey("evidence.id"), primary_key=True)

    finding = relationship("Finding", back_populates="evidence_links")
    evidence = relationship("Evidence", back_populates="finding_links")
