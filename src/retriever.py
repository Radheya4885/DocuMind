import re
from collections.abc import Sequence
from typing import Any

import numpy as np
from rank_bm25 import BM25Okapi

from src.config import CANDIDATE_K, EMBEDDING_DIMENSION, RRF_K, TOP_K
from src.embeddings import EmbeddingManager, load_vector_store, save_vector_store


def tokenize(text: str) -> list[str]:
    """Tokenize text into lowercase alphanumeric word tokens."""
    if not isinstance(text, str):
        raise ValueError("Input text must be a string.")
    return re.findall(r"\b\w+\b", text.lower())


class HybridRetriever:
    """Hybrid retriever combining NumPy cosine similarity, BM25, and RRF."""

    def __init__(
        self,
        embedding_manager: EmbeddingManager | None = None,
    ) -> None:
        """Load vector store, initialize embeddings and BM25 index once."""
        embeddings, metadata = load_vector_store()

        if len(embeddings) == 0 or not metadata:
            raise ValueError("Vector store and metadata must be non-empty.")

        if len(embeddings) != len(metadata):
            raise ValueError("Embeddings and metadata lengths do not match.")

        for idx, item in enumerate(metadata):
            if not isinstance(item, dict) or "text" not in item or "chunk_id" not in item:
                raise ValueError(f"Invalid metadata entry at index {idx}.")

        self.embeddings: np.ndarray = embeddings
        self.metadata: list[dict[str, Any]] = metadata
        self.corpus_size: int = len(metadata)

        self.embedding_manager: EmbeddingManager = (
            embedding_manager if embedding_manager is not None else EmbeddingManager()
        )

        tokenized_corpus = [tokenize(chunk["text"]) for chunk in self.metadata]
        self.bm25: BM25Okapi = BM25Okapi(tokenized_corpus)

    @staticmethod
    def tokenize(text: str) -> list[str]:
        """Tokenize text using the project's standard regex pattern."""
        return tokenize(text)

    @staticmethod
    def _validate_query(query: str) -> None:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Question cannot be empty.")

    @staticmethod
    def _validate_positive_int(value: int, name: str) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError(f"{name} must be a positive integer.")

    def semantic_search(
        self,
        query: str,
        top_k: int = CANDIDATE_K,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Run normalized cosine similarity search and return (top_indices, all_scores)."""
        self._validate_query(query)
        self._validate_positive_int(top_k, "top_k")

        limit = min(top_k, self.corpus_size)
        query_vector = self.embedding_manager.encode_query(query)
        semantic_scores = self.embeddings @ query_vector
        semantic_indices = np.argsort(semantic_scores)[::-1][:limit]
        return semantic_indices, semantic_scores

    def keyword_search(
        self,
        query: str,
        top_k: int = CANDIDATE_K,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Run BM25 keyword search and return (top_indices, all_scores)."""
        self._validate_query(query)
        self._validate_positive_int(top_k, "top_k")

        limit = min(top_k, self.corpus_size)
        query_tokens = self.tokenize(query)
        keyword_scores = np.asarray(self.bm25.get_scores(query_tokens), dtype=np.float64)
        keyword_indices = np.argsort(keyword_scores)[::-1][:limit]
        return keyword_indices, keyword_scores

    def reciprocal_rank_fusion(
        self,
        rankings: Sequence[Sequence[int] | np.ndarray],
    ) -> dict[int, float]:
        """Combine ranked document index lists using Reciprocal Rank Fusion (RRF)."""
        fused_scores: dict[int, float] = {}

        for ranking in rankings:
            for rank, idx in enumerate(ranking, start=1):
                doc_idx = int(idx)
                fused_scores[doc_idx] = fused_scores.get(doc_idx, 0.0) + 1.0 / (RRF_K + rank)

        ranked_indices = sorted(fused_scores, key=fused_scores.get, reverse=True)
        return {idx: fused_scores[idx] for idx in ranked_indices}

    def hybrid_search(
        self,
        query: str,
        top_k: int = TOP_K,
        candidate_k: int = CANDIDATE_K,
    ) -> list[dict[str, Any]]:
        """Retrieve top chunks by fusing semantic and BM25 rankings with RRF."""
        self._validate_query(query)
        self._validate_positive_int(top_k, "top_k")
        self._validate_positive_int(candidate_k, "candidate_k")

        effective_candidate_k = min(candidate_k, self.corpus_size)
        effective_top_k = min(top_k, self.corpus_size)

        semantic_indices, _ = self.semantic_search(query, top_k=effective_candidate_k)
        keyword_indices, _ = self.keyword_search(query, top_k=effective_candidate_k)

        fused_scores = self.reciprocal_rank_fusion([semantic_indices, keyword_indices])

        results: list[dict[str, Any]] = []
        seen_chunk_ids: set[Any] = set()

        for idx, score in fused_scores.items():
            chunk = self.metadata[idx]
            chunk_id = chunk["chunk_id"]
            if chunk_id in seen_chunk_ids:
                continue
            seen_chunk_ids.add(chunk_id)

            results.append(
                {
                    "chunk_id": chunk_id,
                    "source": chunk["source"],
                    "page": chunk["page"],
                    "chunk_index": chunk["chunk_index"],
                    "text": chunk["text"],
                    "score": score,
                }
            )
            if len(results) >= effective_top_k:
                break

        return results

    def _rebuild_bm25(self) -> None:
        tokenized_corpus = [tokenize(chunk["text"]) for chunk in self.metadata]
        self.bm25 = BM25Okapi(tokenized_corpus)
        self.corpus_size = len(self.metadata)

    def add_document_chunks(
        self,
        source_name: str,
        chunks: Sequence[dict[str, Any]],
        persist: bool = True,
    ) -> dict[str, Any]:
        """Encode and upsert chunks for a document, rebuilding vector & BM25 indexes."""
        if not chunks:
            raise ValueError(f"No valid text chunks were produced for '{source_name}'.")

        chunk_list = list(chunks)
        new_embeddings = self.embedding_manager.generate_embeddings(chunk_list)

        keep_indices = [
            idx
            for idx, item in enumerate(self.metadata)
            if item.get("source") != source_name
        ]
        replaced = len(keep_indices) < len(self.metadata)

        kept_metadata = [self.metadata[idx] for idx in keep_indices]
        if keep_indices:
            kept_embeddings = self.embeddings[keep_indices]
            combined_embeddings = np.vstack([kept_embeddings, new_embeddings]).astype(np.float32)
        else:
            combined_embeddings = new_embeddings.astype(np.float32)

        next_id = max((int(item.get("chunk_id", 0)) for item in kept_metadata), default=0) + 1
        indexed_new_chunks: list[dict[str, Any]] = []
        pages: set[int] = set()
        for offset, chunk in enumerate(chunk_list):
            page = int(chunk.get("page", 1))
            pages.add(page)
            indexed_new_chunks.append(
                {
                    "chunk_id": next_id + offset,
                    "source": source_name,
                    "page": page,
                    "chunk_index": int(chunk.get("chunk_index", offset + 1)),
                    "text": chunk["text"],
                }
            )

        self.metadata = kept_metadata + indexed_new_chunks
        self.embeddings = combined_embeddings
        self._rebuild_bm25()

        if persist:
            save_vector_store(self.embeddings, self.metadata, overwrite=True)

        total_documents = len({item["source"] for item in self.metadata})
        return {
            "filename": source_name,
            "pages": len(pages),
            "chunks": len(indexed_new_chunks),
            "replaced": replaced,
            "total_documents": total_documents,
            "total_chunks": self.corpus_size,
        }

    def remove_document(
        self,
        source_name: str,
        persist: bool = True,
    ) -> dict[str, Any]:
        """Remove a document from the active vector & BM25 indexes."""
        keep_indices = [
            idx
            for idx, item in enumerate(self.metadata)
            if item.get("source") != source_name
        ]
        if len(keep_indices) == len(self.metadata):
            raise KeyError(f"Document '{source_name}' was not found.")
        if not keep_indices:
            raise ValueError("At least one document must remain indexed.")

        self.metadata = [self.metadata[idx] for idx in keep_indices]
        self.embeddings = self.embeddings[keep_indices].reshape(-1, EMBEDDING_DIMENSION).astype(np.float32)
        self._rebuild_bm25()

        if persist:
            save_vector_store(self.embeddings, self.metadata, overwrite=True)

        total_documents = len({item["source"] for item in self.metadata})
        return {
            "deleted": source_name,
            "total_documents": total_documents,
            "total_chunks": self.corpus_size,
        }
