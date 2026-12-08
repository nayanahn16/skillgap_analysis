"""Resume text extraction for PDF and DOCX files with clean fallbacks."""

import os
import re

import pdfplumber
from PyPDF2 import PdfReader
from docx import Document


def clean_extracted_text(raw_text: str) -> str:
    """Normalize whitespace and non-printable artifacts from extracted resume text."""
    if not raw_text:
        return ""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from a PDF file using pdfplumber with PyPDF2 fallback."""
    pages_text = []
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                content = page.extract_text() or ""
                if content.strip():
                    pages_text.append(content)
    except Exception:
        pages_text = []

    if not pages_text:
        reader = PdfReader(file_path)
        for page in reader.pages:
            content = page.extract_text() or ""
            if content.strip():
                pages_text.append(content)

    return clean_extracted_text("\n".join(pages_text))


def extract_text_from_docx(file_path: str) -> str:
    """Extract text from paragraphs and tables inside a DOCX resume."""
    doc = Document(file_path)
    chunks = []

    for para in doc.paragraphs:
        if para.text and para.text.strip():
            chunks.append(para.text.strip())

    for table in doc.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text and cell.text.strip()]
            if row_cells:
                chunks.append(" | ".join(row_cells))

    return clean_extracted_text("\n".join(chunks))


def extract_resume_text(file_path: str) -> tuple[str, str]:
    """Dispatch extraction by extension and return (cleaned_text, file_type)."""
    ext = os.path.splitext(file_path)[1].lower().lstrip(".")
    if ext == "pdf":
        return extract_text_from_pdf(file_path), "PDF"
    if ext == "docx":
        return extract_text_from_docx(file_path), "DOCX"
    if ext == "txt":
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return clean_extracted_text(f.read()), "TXT"
    raise ValueError(f"Unsupported file format '.{ext}'. Please upload a PDF or DOCX resume.")
