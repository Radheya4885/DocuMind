import os
from pathlib import Path
from dotenv import load_dotenv


# ==============================
# Project paths
# ==============================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"

RAW_DATA_DIR = DATA_DIR / "raw"

PROCESSED_DATA_DIR = DATA_DIR / "processed"

VECTOR_STORE_DIR = PROJECT_ROOT / "vector_store"

EVALUATION_DIR = PROJECT_ROOT / "evaluation"


# ==============================
# Data files
# ==============================

EXTRACTED_DOCUMENTS_PATH = (
    PROCESSED_DATA_DIR / "extracted_documents.json"
)

CHUNKED_DOCUMENTS_PATH = (
    PROCESSED_DATA_DIR / "chunked_documents.json"
)

EMBEDDINGS_PATH = VECTOR_STORE_DIR / "embeddings.npy"

METADATA_PATH = VECTOR_STORE_DIR / "metadata.json"


# ==============================
# Chunking configuration
# ==============================

CHUNK_SIZE = 500

CHUNK_OVERLAP = 100


# ==============================
# Embedding configuration
# ==============================

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

EMBEDDING_DIMENSION = 384

DEVICE = "cpu"

BATCH_SIZE = 32

EMBEDDING_LOCAL_FILES_ONLY = True


# ==============================
# Retrieval configuration
# ==============================

TOP_K = 10

CANDIDATE_K = 30

RRF_K = 60


# ==============================
# Gemini configuration
# ==============================

load_dotenv(PROJECT_ROOT / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

PREFERRED_LLM_MODEL = "models/gemini-3.5-flash-lite"

TEMPERATURE = 0.2


# ==============================
# Application configuration
# ==============================

APP_NAME = "DocuMind"

APP_VERSION = "1.0.0"

# Gemini fallback models
FALLBACK_LLM_MODELS = [
    "models/gemini-3.1-flash-lite",
    "models/gemini-2.5-flash-lite"
]

# API configuration
LLM_TIMEOUT_MS = 30000
LLM_PROBE_TIMEOUT_MS = 15000
LLM_MAX_OUTPUT_TOKENS = 2048