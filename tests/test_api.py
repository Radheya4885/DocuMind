import base64
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import httpx2
from fastapi.testclient import TestClient
from google.genai import errors as genai_errors

import api.main as api_main
from src.llm import GeminiLLM, LLMServiceError
from src.rag_pipeline import extract_cited_references


SAMPLE_METADATA = [
    {"chunk_id": 1, "source": "AI&DS.pdf", "page": 14, "chunk_index": 1, "text": "AI24303 Artificial Intelligence Unit I"},
    {"chunk_id": 2, "source": "AI&DS.pdf", "page": 15, "chunk_index": 1, "text": "Unit IV Planning and AI Ethics"},
    {"chunk_id": 3, "source": "FY-AIDS.pdf", "page": 1, "chunk_index": 1, "text": "First year syllabus"},
    {"chunk_id": 4, "source": "SY-AIDS.pdf", "page": 2, "chunk_index": 1, "text": "Second year syllabus"},
]


def _make_fake_rag():
    rag = MagicMock()
    rag.retriever = SimpleNamespace(
        metadata=SAMPLE_METADATA,
        embeddings=SimpleNamespace(shape=(4, 384)),
    )
    rag.llm = SimpleNamespace(active_model="models/gemini-3.5-flash-lite")

    def fake_ask(query: str, top_k: int = 10):
        chosen = SAMPLE_METADATA[: min(top_k, len(SAMPLE_METADATA))]
        answer = "The course code is AI24303 [1]."
        cited = extract_cited_references(answer, len(chosen))
        cited_set = set(cited)
        return {
            "question": query.strip(),
            "answer": answer,
            "sources": [
                {
                    "reference_id": idx,
                    "chunk_id": item["chunk_id"],
                    "source": item["source"],
                    "page": item["page"],
                    "score": round(0.035 - idx * 0.001, 6),
                    "text": item["text"],
                    "cited": idx in cited_set,
                }
                for idx, item in enumerate(chosen, start=1)
            ],
            "cited_references": cited,
            "model": "models/gemini-3.5-flash-lite",
            "retrieved_chunks": len(chosen),
            "retrieval_time": 0.04,
            "generation_time": 0.85,
            "response_time": 0.89,
        }

    rag.ask.side_effect = fake_ask
    return rag


class TestDocuMindAPI(unittest.TestCase):
    def test_lifecycle_endpoints_and_schemas(self):
        fake_rag = _make_fake_rag()
        with patch.object(api_main, "RAGPipeline", return_value=fake_rag) as mock_cls:
            with TestClient(api_main.app) as client:
                self.assertEqual(mock_cls.call_count, 1)

                r_root = client.get("/")
                self.assertEqual(r_root.status_code, 200)
                self.assertEqual(r_root.json()["application"], "DocuMind")

                r_health = client.get("/health")
                self.assertEqual(r_health.status_code, 200)
                self.assertEqual(r_health.json(), {"status": "healthy", "rag_initialized": True})

                r_docs = client.get("/api/documents")
                self.assertEqual(r_docs.status_code, 200)
                docs = r_docs.json()
                self.assertEqual(len(docs), 3)
                self.assertEqual(sum(d["chunks"] for d in docs), len(SAMPLE_METADATA))

                r_stats = client.get("/api/stats")
                self.assertEqual(r_stats.status_code, 200)
                stats = r_stats.json()
                self.assertEqual(stats["total_documents"], 3)
                self.assertEqual(stats["total_chunks"], 4)
                self.assertEqual(stats["embedding_dimension"], 384)
                self.assertEqual(stats["retrieval_method"], "Semantic + BM25 + RRF")

                r_chat = client.post(
                    "/api/chat",
                    json={"question": "What is the course code?", "top_k": 2},
                )
                self.assertEqual(r_chat.status_code, 200)
                body = r_chat.json()
                self.assertEqual(body["retrieved_chunks"], 2)
                self.assertEqual(body["cited_references"], [1])
                self.assertTrue(body["sources"][0]["cited"])
                self.assertFalse(body["sources"][1]["cited"])

                # Validate unique chunk_ids and valid citations
                chunk_ids = [s["chunk_id"] for s in body["sources"]]
                self.assertEqual(len(chunk_ids), len(set(chunk_ids)))
                valid_refs = {s["reference_id"] for s in body["sources"]}
                for group in re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", body["answer"]):
                    for tok in group.split(","):
                        self.assertIn(int(tok.strip()), valid_refs)

            fake_rag.close.assert_called_once()

    def test_partial_initialization_failure_reports_unhealthy(self):
        with patch.object(api_main, "RAGPipeline", side_effect=RuntimeError("Startup failed")):
            with TestClient(api_main.app) as client:
                r_health = client.get("/health")
                self.assertEqual(r_health.status_code, 503)
                data = r_health.json()
                self.assertEqual(data["status"], "unhealthy")
                self.assertFalse(data["rag_initialized"])

                self.assertEqual(client.get("/api/documents").status_code, 503)
                self.assertEqual(client.get("/api/stats").status_code, 503)
                self.assertEqual(
                    client.post("/api/chat", json={"question": "Hi"}).status_code,
                    503,
                )

    def test_request_validation_and_boolean_rejection(self):
        fake_rag = _make_fake_rag()
        with patch.object(api_main, "RAGPipeline", return_value=fake_rag):
            with TestClient(api_main.app) as client:
                # Empty string
                self.assertEqual(client.post("/api/chat", json={"question": ""}).status_code, 422)
                # Whitespace only
                self.assertEqual(client.post("/api/chat", json={"question": "   "}).status_code, 400)
                # Missing question
                self.assertEqual(client.post("/api/chat", json={}).status_code, 422)
                # Invalid JSON
                r_bad_json = client.post(
                    "/api/chat",
                    content=b"{invalid json",
                    headers={"Content-Type": "application/json"},
                )
                self.assertIn(r_bad_json.status_code, (400, 422))
                # Incorrect types
                self.assertEqual(client.post("/api/chat", json={"question": 123}).status_code, 422)
                self.assertEqual(
                    client.post("/api/chat", json={"question": "Hi", "top_k": "ten"}).status_code,
                    422,
                )
                # Exceeds max_length=5000
                self.assertEqual(
                    client.post("/api/chat", json={"question": "a" * 5001}).status_code,
                    422,
                )
                # Invalid top_k bounds
                for bad_k in (0, -1, 31):
                    self.assertEqual(
                        client.post("/api/chat", json={"question": "Hi", "top_k": bad_k}).status_code,
                        422,
                    )
                # Boolean top_k
                for bool_k in (True, False):
                    self.assertEqual(
                        client.post("/api/chat", json={"question": "Hi", "top_k": bool_k}).status_code,
                        422,
                    )

    def test_error_handling_for_llm_and_internal_failures(self):
        fake_rag = _make_fake_rag()
        with patch.object(api_main, "RAGPipeline", return_value=fake_rag):
            with TestClient(api_main.app) as client:
                fake_rag.ask.side_effect = LLMServiceError("LLM request timed out.", status_code=504)
                r_timeout = client.post("/api/chat", json={"question": "Test timeout"})
                self.assertEqual(r_timeout.status_code, 504)

                fake_rag.ask.side_effect = LLMServiceError("Quota exceeded.", status_code=429)
                r_quota = client.post("/api/chat", json={"question": "Test quota"})
                self.assertEqual(r_quota.status_code, 429)

                fake_rag.ask.side_effect = LLMServiceError("Model unavailable.", status_code=503)
                r_unavail = client.post("/api/chat", json={"question": "Test unavailable"})
                self.assertEqual(r_unavail.status_code, 503)

                fake_rag.ask.side_effect = RuntimeError("Unexpected boom")
                r_internal = client.post("/api/chat", json={"question": "Test 500"})
                self.assertEqual(r_internal.status_code, 500)
                self.assertEqual(r_internal.json()["detail"], "Internal server error.")

    def test_gemini_llm_mocked_sdk_error_mapping(self):
        llm = GeminiLLM.__new__(GeminiLLM)
        llm.active_model = "models/gemini-3.5-flash-lite"
        llm.candidate_models = ["models/gemini-3.5-flash-lite", "models/gemini-3.1-flash-lite"]
        llm.client = MagicMock()

        # Timeout via httpx2.ReadTimeout
        llm.client.models.generate_content.side_effect = httpx2.ReadTimeout("timed out")
        with self.assertRaises(LLMServiceError) as ctx_to:
            llm.generate_answer("Hello")
        self.assertEqual(ctx_to.exception.status_code, 504)

        # Quota error (429)
        llm.client.models.generate_content.side_effect = genai_errors.ClientError(
            429, {"error": {"message": "Quota exceeded"}}
        )
        with self.assertRaises(LLMServiceError) as ctx_429:
            llm.generate_answer("Hello")
        self.assertEqual(ctx_429.exception.status_code, 429)

        # Unavailable model (404)
        llm.client.models.generate_content.side_effect = genai_errors.ClientError(
            404, {"error": {"message": "Not found"}}
        )
        with self.assertRaises(LLMServiceError) as ctx_404:
            llm.generate_answer("Hello")
        self.assertEqual(ctx_404.exception.status_code, 503)

        # Invalid credentials (401)
        llm.client.models.generate_content.side_effect = genai_errors.ClientError(
            401, {"error": {"message": "API key not valid"}}
        )
        with self.assertRaises(LLMServiceError) as ctx_401:
            llm.generate_answer("Hello")
        self.assertEqual(ctx_401.exception.status_code, 503)
        self.assertNotIn("AIza", ctx_401.exception.safe_message)

        # Empty response
        llm.client.models.generate_content.side_effect = None
        llm.client.models.generate_content.return_value = SimpleNamespace(text="   ")
        with self.assertRaises(LLMServiceError) as ctx_empty:
            llm.generate_answer("Hello")
        self.assertEqual(ctx_empty.exception.status_code, 503)

    def test_cors_origins_and_preflight(self):
        fake_rag = _make_fake_rag()
        with patch.object(api_main, "RAGPipeline", return_value=fake_rag):
            with TestClient(api_main.app) as client:
                for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
                    pre = client.options(
                        "/api/chat",
                        headers={
                            "Origin": origin,
                            "Access-Control-Request-Method": "POST",
                            "Access-Control-Request-Headers": "Content-Type",
                        },
                    )
                    self.assertEqual(pre.status_code, 200)
                    self.assertEqual(pre.headers.get("access-control-allow-origin"), origin)

    def test_upload_and_delete_documents(self):
        fake_rag = _make_fake_rag()
        fake_rag.retriever.add_document_chunks = MagicMock(
            return_value={
                "filename": "notes.txt",
                "pages": 1,
                "chunks": 1,
                "replaced": False,
                "total_documents": 4,
                "total_chunks": 5,
            }
        )
        fake_rag.retriever.remove_document = MagicMock(
            return_value={
                "deleted": "notes.txt",
                "total_documents": 3,
                "total_chunks": 4,
            }
        )

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_raw = Path(tmp_dir)
            with (
                patch.object(api_main, "RAGPipeline", return_value=fake_rag),
                patch.object(api_main, "RAW_DATA_DIR", tmp_raw),
            ):
                with TestClient(api_main.app) as client:
                    encoded = base64.b64encode(b"Hello DocuMind notes for testing.").decode("ascii")
                    res = client.post(
                        "/api/documents/upload",
                        json={"files": [{"filename": "notes.txt", "content_base64": encoded}]},
                    )
                    self.assertEqual(res.status_code, 200)
                    body = res.json()
                    self.assertEqual(body["total_documents"], 4)
                    self.assertEqual(body["total_chunks"], 5)
                    self.assertEqual(body["uploaded"][0]["filename"], "notes.txt")
                    self.assertTrue((tmp_raw / "notes.txt").is_file())

                    bad_ext = client.post(
                        "/api/documents/upload",
                        json={"files": [{"filename": "malware.exe", "content_base64": encoded}]},
                    )
                    self.assertEqual(bad_ext.status_code, 400)

                    del_res = client.delete("/api/documents/notes.txt")
                    self.assertEqual(del_res.status_code, 200)
                    self.assertEqual(del_res.json()["deleted"], "notes.txt")
                    self.assertFalse((tmp_raw / "notes.txt").exists())

                bad = client.options(
                    "/api/chat",
                    headers={
                        "Origin": "http://unauthorized.example",
                        "Access-Control-Request-Method": "POST",
                    },
                )
                self.assertIsNone(bad.headers.get("access-control-allow-origin"))


if __name__ == "__main__":
    unittest.main()
