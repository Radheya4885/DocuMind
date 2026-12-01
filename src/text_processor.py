import json
import re

from pathlib import Path

from src.config import (
    EXTRACTED_DOCUMENTS_PATH,
    CHUNKED_DOCUMENTS_PATH,
    CHUNK_SIZE,
    CHUNK_OVERLAP
)


# Clean extracted text
def clean_text(text):

    text = re.sub(r"[ \t]+", " ", text)

    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


# Split text into overlapping chunks
def split_text(
    text,
    chunk_size=CHUNK_SIZE,
    overlap=CHUNK_OVERLAP
):

    if chunk_size <= 0 or not 0 <= overlap < chunk_size:
        raise ValueError("Invalid chunk size or overlap.")

    chunks = []

    start = 0

    while start < len(text):

        end = start + chunk_size

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - overlap

    return chunks


# Process all extracted documents
def process_documents(documents):

    all_chunks = []
    chunk_id = 1

    for document in documents:

        cleaned_text = clean_text(document["text"])

        chunks = split_text(cleaned_text)

        for index, chunk in enumerate(chunks, start=1):

            all_chunks.append({
                "chunk_id": chunk_id,
                "source": document["source"],
                "page": document["page"],
                "chunk_index": index,
                "text": chunk
            })
            chunk_id += 1

    return all_chunks


# Load extracted documents
def load_extracted_documents(
    input_path=EXTRACTED_DOCUMENTS_PATH
):

    with open(input_path, "r", encoding="utf-8") as file:

        return json.load(file)


# Save processed chunks
def save_chunks(
    chunks,
    output_path=CHUNKED_DOCUMENTS_PATH
):

    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(output_path, "w", encoding="utf-8") as file:

        json.dump(
            chunks,
            file,
            ensure_ascii=False,
            indent=4
        )

    print(f"Chunks saved to: {output_path}")


# Main execution
if __name__ == "__main__":

    documents = load_extracted_documents()

    chunks = process_documents(documents)

    print("Total documents:", len(documents))
    print("Total chunks:", len(chunks))

    save_chunks(chunks)