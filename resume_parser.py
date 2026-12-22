
from pypdf import PdfReader
from docx import Document
from pathlib import Path


def extract_text(file_path):
    extension = Path(file_path).suffix.lower()

    if extension == ".pdf":
        reader = PdfReader(file_path)
        text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

    elif extension == ".docx":
        document = Document(file_path)
        text = "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
        )

    elif extension == ".txt":
        with open(file_path, "r", encoding="utf-8") as file:
            text = file.read()

    else:
        raise ValueError("Unsupported file format")

    return text.strip()
