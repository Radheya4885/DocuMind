import io
import json
import xml.etree.ElementTree as ET
import zipfile
import pymupdf

from pathlib import Path

from src.config import (
    RAW_DATA_DIR,
    EXTRACTED_DOCUMENTS_PATH
)

SUPPORTED_UPLOAD_EXTENSIONS = {
    ".pdf",
    ".txt",
    ".md",
    ".markdown",
    ".csv",
    ".docx",
}

MAX_UPLOAD_BYTES = 25 * 1024 * 1024


def sanitize_filename(filename: str) -> str:
    """Validate and normalize an uploaded filename to a safe single basename."""
    if not isinstance(filename, str):
        raise ValueError("Invalid filename.")
    cleaned = Path(filename.replace("\\", "/")).name.strip()
    if not cleaned or cleaned in {".", ".."}:
        raise ValueError("Filename cannot be empty.")
    return cleaned


def _extract_docx_bytes(content: bytes) -> str:
    """Extract paragraph text from a .docx archive using stdlib zipfile + XML."""
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            if "word/document.xml" not in archive.namelist():
                raise ValueError("Invalid DOCX structure.")
            xml_bytes = archive.read("word/document.xml")
    except zipfile.BadZipFile as error:
        raise ValueError("The uploaded DOCX file is corrupted or invalid.") from error

    root = ET.fromstring(xml_bytes)
    paragraphs = []
    for para in root.iter():
        if para.tag.endswith("}p") or para.tag == "p":
            texts = [
                node.text
                for node in para.iter()
                if (node.tag.endswith("}t") or node.tag == "t") and node.text
            ]
            line = "".join(texts).strip()
            if line:
                paragraphs.append(line)
    return "\n\n".join(paragraphs).strip()


def extract_document_from_bytes(filename: str, content: bytes) -> list[dict]:
    """Extract normalized page records from uploaded file bytes (.pdf, .txt, .md, .csv, .docx)."""
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()

    if ext not in SUPPORTED_UPLOAD_EXTENSIONS:
        supported_list = ", ".join(sorted(SUPPORTED_UPLOAD_EXTENSIONS))
        raise ValueError(
            f"Unsupported file type '{ext or 'unknown'}' for '{safe_name}'. Supported formats: {supported_list}."
        )

    if not content:
        raise ValueError(f"'{safe_name}' is empty.")

    if len(content) > MAX_UPLOAD_BYTES:
        raise ValueError(f"'{safe_name}' exceeds the 25 MB file size limit.")

    documents = []

    if ext == ".pdf":
        try:
            with pymupdf.open(stream=content, filetype="pdf") as pdf:
                for page_number, page in enumerate(pdf, start=1):
                    text = page.get_text().strip()
                    if text:
                        documents.append({
                            "source": safe_name,
                            "page": page_number,
                            "text": text,
                        })
        except Exception as error:
            raise ValueError(f"Could not read PDF '{safe_name}'.") from error

        if not documents:
            raise ValueError(
                f"No selectable text was found in '{safe_name}'. Please upload a text-based PDF."
            )
        return documents

    if ext == ".docx":
        text = _extract_docx_bytes(content)
        if not text:
            raise ValueError(f"No readable text was found in '{safe_name}'.")
        return [{"source": safe_name, "page": 1, "text": text}]

    # Plain-text formats (.txt, .md, .markdown, .csv)
    try:
        decoded = content.decode("utf-8")
    except UnicodeDecodeError:
        decoded = content.decode("latin-1", errors="replace")

    text = decoded.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        raise ValueError(f"No readable text was found in '{safe_name}'.")

    return [{"source": safe_name, "page": 1, "text": text}]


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