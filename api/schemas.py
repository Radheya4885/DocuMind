from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=5000
    )

    top_k: int = Field(
        default=10,
        ge=1,
        le=30
    )

    @field_validator("top_k", mode="before")
    @classmethod
    def reject_boolean_top_k(cls, value):
        if isinstance(value, bool):
            raise ValueError("top_k must be an integer, not a boolean.")
        return value


class SourceReference(BaseModel):

    reference_id: int
    chunk_id: int
    source: str
    page: int
    score: float
    text: str
    cited: bool = False


class ChatResponse(BaseModel):

    question: str
    answer: str
    sources: list[SourceReference]
    cited_references: list[int] = Field(default_factory=list)
    model: str | None
    retrieved_chunks: int
    retrieval_time: float
    generation_time: float
    response_time: float


class DocumentInfo(BaseModel):

    filename: str
    pages: int
    chunks: int


class SystemStats(BaseModel):

    total_documents: int
    total_chunks: int
    embedding_dimension: int
    embedding_model: str
    llm_model: str
    retrieval_method: str


class UploadFilePayload(BaseModel):

    filename: str = Field(min_length=1, max_length=255)
    content_base64: str = Field(min_length=1)


class UploadDocumentsRequest(BaseModel):

    files: list[UploadFilePayload] = Field(min_length=1, max_length=20)


class UploadedDocumentResult(BaseModel):

    filename: str
    pages: int
    chunks: int
    replaced: bool


class UploadDocumentsResponse(BaseModel):

    uploaded: list[UploadedDocumentResult]
    total_documents: int
    total_chunks: int


class DeleteDocumentResponse(BaseModel):

    deleted: str
    total_documents: int
    total_chunks: int
