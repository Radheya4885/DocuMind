import logging

from collections import defaultdict
from contextlib import asynccontextmanager
from threading import Lock

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.llm import LLMServiceError
from src.rag_pipeline import RAGPipeline

from src.config import (
    APP_NAME,
    APP_VERSION,
    EMBEDDING_MODEL
)

from api.schemas import (
    ChatRequest,
    ChatResponse,
    DocumentInfo,
    SystemStats
)


logger = logging.getLogger(__name__)


def _get_initialized_rag(request: Request) -> RAGPipeline:
    """Return the initialized RAGPipeline or raise HTTP 503 if unavailable."""
    rag = getattr(request.app.state, "rag", None)
    initialized = bool(getattr(request.app.state, "rag_initialized", False))
    if not initialized or rag is None:
        raise HTTPException(
            status_code=503,
            detail="Backend is not initialized."
        )
    return rag


# Application lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):

    print("Initializing DocuMind backend...")

    app.state.rag = None
    app.state.rag_initialized = False
    app.state.init_error = None
    app.state.chat_lock = Lock()

    try:

        app.state.rag = RAGPipeline()
        app.state.rag_initialized = True
        print("DocuMind backend is ready!")

    except Exception as error:

        app.state.rag = None
        app.state.rag_initialized = False
        app.state.init_error = f"Initialization failed ({type(error).__name__})."
        logger.error(
            "DocuMind backend initialization failed: %s",
            type(error).__name__
        )

    try:

        yield

    finally:

        rag = getattr(app.state, "rag", None)
        if rag is not None:
            rag.close()

        app.state.rag_initialized = False
        print("DocuMind backend stopped.")


# Initialize FastAPI
app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description="Intelligent Document Q&A API",
    lifespan=lifespan
)


# Allow React frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"]
)


# Root endpoint
@app.get("/")
def root():

    return {
        "application": APP_NAME,
        "version": APP_VERSION,
        "message": "Welcome to DocuMind API"
    }


# Health check
@app.get("/health")
def health(request: Request):

    rag = getattr(request.app.state, "rag", None)
    initialized = bool(
        getattr(request.app.state, "rag_initialized", False)
        and rag is not None
    )

    if not initialized:
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "rag_initialized": False,
                "detail": getattr(request.app.state, "init_error", None)
                or "Backend is not initialized."
            }
        )

    return {
        "status": "healthy",
        "rag_initialized": True
    }


# List indexed documents (sync handler executes in FastAPI worker threadpool)
@app.get(
    "/api/documents",
    response_model=list[DocumentInfo]
)
def get_documents(request: Request):

    rag = _get_initialized_rag(request)

    documents = defaultdict(
        lambda: {
            "pages": set(),
            "chunks": 0
        }
    )

    for chunk in rag.retriever.metadata:

        filename = chunk["source"]

        documents[filename]["pages"].add(
            chunk["page"]
        )

        documents[filename]["chunks"] += 1

    return [
        {
            "filename": filename,
            "pages": len(info["pages"]),
            "chunks": info["chunks"]
        }
        for filename, info in sorted(documents.items())
    ]


# System statistics
@app.get(
    "/api/stats",
    response_model=SystemStats
)
def get_stats(request: Request):

    rag = _get_initialized_rag(request)

    metadata = rag.retriever.metadata

    return {
        "total_documents": len({
            chunk["source"]
            for chunk in metadata
        }),

        "total_chunks": len(metadata),

        "embedding_dimension":
            rag.retriever.embeddings.shape[1],

        "embedding_model": EMBEDDING_MODEL,

        "llm_model": rag.llm.active_model,

        "retrieval_method":
            "Semantic + BM25 + RRF"
    }


# Document question-answering endpoint (runs in worker threadpool; lock guards shared state)
@app.post(
    "/api/chat",
    response_model=ChatResponse
)
def chat(
    payload: ChatRequest,
    request: Request
):

    question = payload.question.strip()

    if not question:

        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    rag = _get_initialized_rag(request)

    try:

        with request.app.state.chat_lock:

            result = rag.ask(
                query=question,
                top_k=payload.top_k
            )

        return result

    except ValueError:

        raise HTTPException(
            status_code=400,
            detail="Invalid request."
        )

    except LLMServiceError as error:

        logger.error(
            "LLM service error (%s): %s",
            error.status_code,
            error.safe_message
        )

        raise HTTPException(
            status_code=error.status_code,
            detail=error.safe_message
        )

    except Exception as error:

        logger.error(
            "Unexpected RAG request failure: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Internal server error."
        )
