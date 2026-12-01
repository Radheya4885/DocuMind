import time
import re

from src.rag_pipeline import RAGPipeline


TEST_QUESTIONS = [
    "What is the course code of Artificial Intelligence?",
    "List the course outcomes of Artificial Intelligence.",
    "List all the units of Artificial Intelligence.",
    "What is the syllabus of Artificial Neural Networks?",
    "Explain machine learning.",
    "Who won the Formula 1 championship?"
]


def main():

    print("Initializing DocuMind backend...")

    start = time.perf_counter()

    rag = RAGPipeline()

    initialization_time = time.perf_counter() - start

    print(f"Initialization: {initialization_time:.2f}s")
    print(f"Active model: {rag.llm.active_model}")

    response_times = []

    try:

        for index, question in enumerate(
            TEST_QUESTIONS, start=1
        ):

            print("\n" + "=" * 60)
            print(f"TEST {index}")
            print(f"Question: {question}")

            result = rag.ask(question)

            print("\nAnswer:")
            print(result["answer"])

            print("\nPerformance:")
            print("Retrieval:", result["retrieval_time"], "s")
            print("Generation:", result["generation_time"], "s")
            print("Total:", result["response_time"], "s")

            print("\nRetrieved sources:")

            for source in result["sources"]:

                print(
                    f"[{source['reference_id']}] "
                    f"{source['source']} - "
                    f"Page {source['page']}"
                )

            # Validate response
            assert result["answer"].strip()

            assert result["retrieved_chunks"] == len(
                result["sources"]
            )

            # Validate unique chunk IDs
            chunk_ids = [
                source["chunk_id"]
                for source in result["sources"]
            ]

            assert len(chunk_ids) == len(set(chunk_ids))

            # Validate citation numbers
            citations = re.findall(
                r"\[(\d+(?:\s*,\s*\d+)*)\]",
                result["answer"]
            )

            valid_ids = {
                source["reference_id"]
                for source in result["sources"]
            }

            for citation in citations:

                for reference in citation.split(","):

                    assert int(reference.strip()) in valid_ids

            response_times.append(result["response_time"])

            print("\nStructural validation: PASSED")

        # Empty query validation
        try:

            rag.ask("   ")

        except ValueError:

            print("\nEmpty query test: PASSED")

        else:

            raise AssertionError("Empty query was accepted.")

        print("\n" + "=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)

        print("Questions completed:", len(response_times))

        print(
            "Average response time:",
            round(
                sum(response_times) / len(response_times),
                4
            ),
            "seconds"
        )

        print("Minimum:", min(response_times), "seconds")
        print("Maximum:", max(response_times), "seconds")

        print("\nAll structural tests passed.")

    finally:

        rag.close()


if __name__ == "__main__":

    main()