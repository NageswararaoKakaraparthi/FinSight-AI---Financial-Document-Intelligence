from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class ExtractedMetric(BaseModel):
    metric_key: str
    metric_label: str
    period: str
    value: float
    unit: str = "USD Millions"
    document_id: str
    document_name: str
    page_number: int
    evidence_snippet: str = ""


class DocumentRecord(BaseModel):
    document_id: str
    filename: str
    file_size_bytes: int
    file_hash: str
    document_type: str = "Financial Report"
    status: Literal["processing", "indexed", "failed"] = "processing"
    page_count: int = 0
    chunk_count: int = 0
    embedding_collection: str = ""
    uploaded_at: str
    error_message: Optional[str] = None
    extracted_metrics_count: int = 0


class UploadResponse(BaseModel):
    message: str
    duplicate: bool = False
    document: DocumentRecord


class DocumentListResponse(BaseModel):
    documents: list[DocumentRecord]
    total: int


class DeleteDocumentResponse(BaseModel):
    message: str
    document_id: str
    deleted_chunks: int = 0


class ChatMessageItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class SourceCitation(BaseModel):
    document_id: str
    document_name: str
    page_number: int
    chunk_index: int
    similarity_score: float
    excerpt: str


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    session_id: str = Field(default="default")
    document_ids: Optional[list[str]] = None
    top_k: Optional[int] = Field(default=None, ge=1, le=20)
    similarity_threshold: Optional[float] = Field(default=None, ge=0.0, le=0.95)
    conversation_history: list[ChatMessageItem] = Field(default_factory=list)


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceCitation]
    session_id: str
    model_used: str
    llm_configured: bool
    insufficient_context: bool = False
    retrieved_count: int = 0
    threshold_used: float
    timestamp: str


class StoredChatTurn(BaseModel):
    id: str
    session_id: str
    question: str
    answer: str
    sources: list[SourceCitation]
    model_used: str
    insufficient_context: bool
    timestamp: str


class ChatHistoryResponse(BaseModel):
    turns: list[StoredChatTurn]
    total: int


class ProcessingStatusSummary(BaseModel):
    indexed: int = 0
    processing: int = 0
    failed: int = 0


class RevenueProfitPoint(BaseModel):
    period: str
    revenue: Optional[float] = None
    net_profit: Optional[float] = None
    source_documents: list[str] = Field(default_factory=list)


class AssetsLiabilitiesPoint(BaseModel):
    period: str
    total_assets: Optional[float] = None
    total_liabilities: Optional[float] = None
    source_documents: list[str] = Field(default_factory=list)


class CashFlowPoint(BaseModel):
    period: str
    operating_cash_flow: Optional[float] = None
    investing_cash_flow: Optional[float] = None
    financing_cash_flow: Optional[float] = None
    free_cash_flow: Optional[float] = None
    source_documents: list[str] = Field(default_factory=list)


class AnalyticsResponse(BaseModel):
    total_documents: int
    total_chunks: int
    total_questions_asked: int
    processing_status: ProcessingStatusSummary
    revenue_trends: list[RevenueProfitPoint]
    net_profit_comparison: list[RevenueProfitPoint]
    assets_vs_liabilities: list[AssetsLiabilitiesPoint]
    cash_flow_analysis: list[CashFlowPoint]
    extracted_metrics: list[ExtractedMetric]
    has_financial_metrics: bool


class SettingsResponse(BaseModel):
    gemini_model: str
    gemini_embedding_model: str
    embedding_provider: Literal["auto", "gemini", "local"]
    active_embedding_provider: Literal["gemini", "local"]
    local_embedding_model: str
    chunk_size: int
    chunk_overlap: int
    top_k: int
    similarity_threshold: float
    api_key_configured: bool


class SettingsUpdateRequest(BaseModel):
    gemini_model: Optional[str] = None
    gemini_embedding_model: Optional[str] = None
    embedding_provider: Optional[Literal["auto", "gemini", "local"]] = None
    local_embedding_model: Optional[str] = None
    chunk_size: Optional[int] = Field(default=None, ge=200, le=4000)
    chunk_overlap: Optional[int] = Field(default=None, ge=0, le=1000)
    top_k: Optional[int] = Field(default=None, ge=1, le=20)
    similarity_threshold: Optional[float] = Field(default=None, ge=0.0, le=0.95)


class HealthResponse(BaseModel):
    status: str
    app: str
    gemini_configured: bool
    active_embedding_provider: str
    active_collection: str
    vector_store_chunks: int
    indexed_documents: int
    details: dict[str, Any] = Field(default_factory=dict)
