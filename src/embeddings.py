import json
import os
import subprocess
import sys
from pathlib import Path
import numpy as np

from src.config import (
    EMBEDDING_MODEL,
    EMBEDDING_DIMENSION,
    EMBEDDING_LOCAL_FILES_ONLY,
    DEVICE,
    BATCH_SIZE,
    CHUNKED_DOCUMENTS_PATH,
    EMBEDDINGS_PATH,
    METADATA_PATH,
    VECTOR_STORE_DIR
)


def _get_hf_hub_cache_dir():
    """Return the active Hugging Face Hub cache directory."""
    hub_cache = os.getenv("HF_HUB_CACHE")
    if hub_cache:
        return Path(hub_cache)
    hf_home = os.getenv("HF_HOME")
    if hf_home:
        return Path(hf_home) / "hub"
    return Path.home() / ".cache" / "huggingface" / "hub"


def _is_valid_sentence_transformer_dir(directory):
    """Check whether a directory contains the core SentenceTransformer snapshot files."""
    if not directory.is_dir():
        return False
    has_config = (directory / "config.json").is_file()
    has_modules = (directory / "modules.json").is_file()
    has_weights = (
        (directory / "model.safetensors").is_file()
        or (directory / "pytorch_model.bin").is_file()
    )
    return has_config and has_modules and has_weights


def resolve_local_embedding_snapshot(model_name=EMBEDDING_MODEL):
    """Locate a verified local snapshot directory for the configured embedding model."""
    direct_path = Path(model_name)
    if _is_valid_sentence_transformer_dir(direct_path):
        return direct_path

    repo_cache_dir = _get_hf_hub_cache_dir() / f"models--{model_name.replace('/', '--')}"
    if not repo_cache_dir.is_dir():
        return None

    ref_main = repo_cache_dir / "refs" / "main"
    if ref_main.is_file():
        commit_hash = ref_main.read_text(encoding="utf-8").strip()
        if commit_hash:
            candidate = repo_cache_dir / "snapshots" / commit_hash
            if _is_valid_sentence_transformer_dir(candidate):
                return candidate

    snapshots_dir = repo_cache_dir / "snapshots"
    if snapshots_dir.is_dir():
        for candidate in sorted(snapshots_dir.iterdir()):
            if _is_valid_sentence_transformer_dir(candidate):
                return candidate

    return None


# Configure Hugging Face offline mode BEFORE importing sentence_transformers
# whenever the model snapshot is already cached locally, preventing network retries.
if EMBEDDING_LOCAL_FILES_ONLY and resolve_local_embedding_snapshot(EMBEDDING_MODEL) is not None:
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

from sentence_transformers import SentenceTransformer


def download_embedding_model(model_name=EMBEDDING_MODEL, device=DEVICE):
    """Explicitly download and cache the embedding model when internet is available."""
    existing = resolve_local_embedding_snapshot(model_name)
    if existing is not None:
        return existing

    # If offline flags were already set in this process before import, download in a clean subprocess.
    if os.environ.get("HF_HUB_OFFLINE") == "1" or os.environ.get("TRANSFORMERS_OFFLINE") == "1":
        env = os.environ.copy()
        env["HF_HUB_OFFLINE"] = "0"
        env["TRANSFORMERS_OFFLINE"] = "0"
        subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "from sentence_transformers import SentenceTransformer; "
                    f"SentenceTransformer({model_name!r}, device={device!r}, local_files_only=False)"
                ),
            ],
            env=env,
            check=True,
        )
    else:
        SentenceTransformer(model_name, device=device, local_files_only=False)

    snapshot = resolve_local_embedding_snapshot(model_name)
    if snapshot is None:
        raise RuntimeError(f"Model '{model_name}' download completed but local snapshot was not found.")
    return snapshot


class EmbeddingManager:

    def __init__(self, local_files_only=EMBEDDING_LOCAL_FILES_ONLY):

        if local_files_only:
            snapshot_path = resolve_local_embedding_snapshot(EMBEDDING_MODEL)
            if snapshot_path is None:
                raise FileNotFoundError(
                    f"Cached local snapshot for '{EMBEDDING_MODEL}' was not found in "
                    f"{_get_hf_hub_cache_dir()}.\n"
                    "Local-first loading is enabled to avoid Hugging Face network retries.\n"
                    "When internet connectivity is available, download the model once by running:\n"
                    "  python -c \"from src.embeddings import download_embedding_model; download_embedding_model()\"\n"
                    "or initialize EmbeddingManager(local_files_only=False)."
                )
            self.model_path = snapshot_path
            self.model = SentenceTransformer(
                str(snapshot_path),
                device=DEVICE,
                local_files_only=True,
            )
        else:
            self.model_path = download_embedding_model(EMBEDDING_MODEL, device=DEVICE)
            self.model = SentenceTransformer(
                str(self.model_path),
                device=DEVICE,
                local_files_only=True,
            )

    # Generate document embeddings
    def generate_embeddings(self, chunks):

        texts = [chunk["text"] for chunk in chunks]

        if not texts:
            raise ValueError("No chunks available.")

        embeddings = self.model.encode(
            texts,
            batch_size=BATCH_SIZE,
            show_progress_bar=True,
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        return embeddings.astype(np.float32)

    # Generate a query embedding
    def encode_query(self, query):

        if not query.strip():
            raise ValueError("Query cannot be empty.")

        embedding = self.model.encode(
            query,
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        return embedding.astype(np.float32)


# Load processed chunks
def load_chunks():

    with open(
        CHUNKED_DOCUMENTS_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


# Load existing vector store
def load_vector_store():

    embeddings = np.load(EMBEDDINGS_PATH)

    with open(
        METADATA_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        metadata = json.load(file)

    if embeddings.ndim != 2:
        raise ValueError("Invalid embedding shape.")

    if len(embeddings) != len(metadata):
        raise ValueError("Embedding and metadata mismatch.")

    if embeddings.shape[1] != EMBEDDING_DIMENSION:
        raise ValueError("Invalid embedding dimension.")

    if not np.isfinite(embeddings).all():
        raise ValueError("Invalid embedding values.")

    if not np.allclose(
        np.linalg.norm(embeddings, axis=1),
        1.0,
        atol=1e-5
    ):
        raise ValueError("Embeddings are not normalized.")

    return embeddings, metadata


# Save generated embeddings and metadata
def save_vector_store(
    embeddings,
    metadata,
    overwrite=False
):

    if len(embeddings) != len(metadata):
        raise ValueError("Embedding and metadata mismatch.")

    if not overwrite and (
        EMBEDDINGS_PATH.exists()
        or METADATA_PATH.exists()
    ):
        raise FileExistsError(
            "Vector store already exists."
        )

    VECTOR_STORE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    np.save(EMBEDDINGS_PATH, embeddings)

    with open(
        METADATA_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            metadata,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("Vector store saved successfully!")