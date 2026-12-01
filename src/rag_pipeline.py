import re
import time

from src.config import TOP_K, CANDIDATE_K

from src.retriever import HybridRetriever

from src.llm import (
    GeminiLLM,
    build_context,
    build_prompt
)


def extract_cited_references(answer: str, max_reference_id: int) -> list[int]:
    """Extract unique sorted valid reference IDs cited in the generated answer."""
    cited: set[int] = set()
    for group in re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", answer or ""):
        for token in group.split(","):
            ref_id = int(token.strip())
            if 1 <= ref_id <= max_reference_id:
                cited.add(ref_id)
    return sorted(cited)


class RAGPipeline:

    def __init__(self):

        # Initialize retrieval module
        self.retriever = HybridRetriever()

        # Initialize LLM module
        self.llm = GeminiLLM()


    def ask(
        self,
        query,
        top_k=TOP_K,
        candidate_k=CANDIDATE_K
    ):

        # Validate user query
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")

        query = query.strip()

        start_time = time.perf_counter()

        # Step 1: Retrieve relevant chunks
        retrieval_start = time.perf_counter()

        results = self.retriever.hybrid_search(
            query=query,
            top_k=top_k,
            candidate_k=candidate_k
        )

        retrieval_time = (
            time.perf_counter() - retrieval_start
        )

        # Step 2: Construct context and prompt
        context = build_context(results)

        prompt = build_prompt(query, context)

        # Step 3: Generate answer
        generation_start = time.perf_counter()

        if results:
            answer = self.llm.generate_answer(prompt)
        else:
            answer = (
                "The documents do not contain "
                "sufficient information."
            )

        generation_time = (
            time.perf_counter() - generation_start
        )

        # Step 4: Calculate total response time
        total_time = time.perf_counter() - start_time

        # Step 5: Prepare source references and distinguish cited references
        cited_references = (
            extract_cited_references(answer, len(results))
            if results
            else []
        )
        cited_set = set(cited_references)

        sources = []

        for index, result in enumerate(results, start=1):

            sources.append({
                "reference_id": index,
                "chunk_id": result["chunk_id"],
                "source": result["source"],
                "page": result["page"],
                "score": result["score"],
                "text": result["text"],
                "cited": index in cited_set
            })

        # Step 6: Return structured response
        return {
            "question": query,
            "answer": answer,
            "sources": sources,
            "cited_references": cited_references,
            "model": self.llm.active_model if results else None,
            "retrieved_chunks": len(results),
            "retrieval_time": round(retrieval_time, 4),
            "generation_time": round(generation_time, 4),
            "response_time": round(total_time, 4)
        }


    def close(self):

        if getattr(self, "llm", None) is not None:
            self.llm.close()