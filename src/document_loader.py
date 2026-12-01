import json
import pymupdf

from pathlib import Path

from src.config import (
    RAW_DATA_DIR,
    EXTRACTED_DOCUMENTS_PATH
)


# Extract text from a single PDF
def extract_pdf(pdf_path):

    pdf_path = Path(pdf_path)

    documents = []

    with pymupdf.open(pdf_path) as pdf:

        for page_number, page in enumerate(pdf, start=1):

            text = page.get_text().strip()

            if text:

                documents.append({
                    "source": pdf_path.name,
                    "page": page_number,
                    "text": text
                })

    return documents


# Extract text from all PDFs
def load_documents(directory=RAW_DATA_DIR):

    directory = Path(directory)

    if not directory.exists():
        raise FileNotFoundError(
            f"Directory not found: {directory}"
        )

    pdf_files = sorted(directory.glob("*.pdf"))

    if not pdf_files:
        raise FileNotFoundError(
            "No PDF files found."
        )

    all_documents = []

    for pdf_path in pdf_files:

        print(f"Processing: {pdf_path.name}")

        documents = extract_pdf(pdf_path)

        all_documents.extend(documents)

        print(f"Extracted pages: {len(documents)}")

    return all_documents


# Save extracted documents
def save_documents(
    documents,
    output_path=EXTRACTED_DOCUMENTS_PATH
):

    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(output_path, "w", encoding="utf-8") as file:

        json.dump(
            documents,
            file,
            ensure_ascii=False,
            indent=4
        )

    print(f"Documents saved to: {output_path}")


# Main execution
if __name__ == "__main__":

    documents = load_documents()

    print("\nTotal extracted pages:", len(documents))

    save_documents(documents)