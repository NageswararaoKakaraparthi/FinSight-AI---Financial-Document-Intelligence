import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from pypdf import PdfReader

from app.utils.logger import get_logger

logger = get_logger("pdf_utils")


@dataclass
class ExtractedPage:
    page_number: int
    text: str


def compute_file_hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def validate_pdf_bytes(filename: str, content: bytes, max_size_mb: int = 50) -> None:
    if not filename or not filename.lower().endswith(".pdf"):
        raise ValueError("Invalid file type. Only PDF (.pdf) documents are supported.")
    if not content:
        raise ValueError("Uploaded PDF file is empty.")
    max_bytes = max_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise ValueError(f"File exceeds maximum allowed size of {max_size_mb} MB.")
    if not content[:1024].lstrip().startswith(b"%PDF-"):
        raise ValueError("Invalid PDF signature. The file does not appear to be a valid PDF document.")


def clean_financial_text(raw_text: str) -> str:
    """Clean extracted PDF text while preserving numbers, currency symbols, and table lines."""
    if not raw_text:
        return ""
    text = raw_text.replace("\x00", " ")
    # Rejoin words split across line wraps with hyphenation (only letters, not negative numbers)
    text = re.sub(r"([A-Za-z])-\s*\r?\n\s*([A-Za-z])", r"\1\2", text)
    # Normalize carriage returns and collapse excessive spaces per line
    lines = []
    for line in text.splitlines():
        normalized = re.sub(r"[ \t]+", " ", line).strip()
        if normalized:
            lines.append(normalized)
    cleaned = "\n".join(lines)
    # Collapse 3+ consecutive newlines into 2
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def extract_pages_from_pdf(pdf_path: Path) -> list[ExtractedPage]:
    """Extract and clean text page by page from a PDF using PyPDF."""
    reader = PdfReader(str(pdf_path))
    if getattr(reader, "is_encrypted", False):
        try:
            reader.decrypt("")
        except Exception as exc:
            raise ValueError("Encrypted PDF cannot be read without a password.") from exc

    pages: list[ExtractedPage] = []
    for idx, page in enumerate(reader.pages, start=1):
        try:
            raw = page.extract_text() or ""
        except Exception as exc:
            logger.warning(f"Failed extracting text from {pdf_path.name} page {idx}: {exc}")
            raw = ""
        cleaned = clean_financial_text(raw)
        if cleaned:
            pages.append(ExtractedPage(page_number=idx, text=cleaned))

    if not pages:
        raise ValueError(
            "No extractable text found in PDF. Scanned image-only PDFs require OCR before indexing."
        )

    logger.info(f"Extracted {len(pages)} non-empty pages from {pdf_path.name} (total PDF pages: {len(reader.pages)})")
    return pages


def detect_document_category(filename: str, pages: list[ExtractedPage]) -> str:
    """Infer financial document category from filename and first few pages."""
    sample = f"{filename} " + " ".join(p.text[:800] for p in pages[:3])
    low = sample.lower()
    if "balance sheet" in low or ("total assets" in low and "total liabilities" in low):
        if "annual report" in low or "10-k" in low or "management discussion" in low:
            return "Annual Report"
        return "Balance Sheet"
    if "income statement" in low or "statement of operations" in low or "profit and loss" in low:
        if "annual report" in low or "10-k" in low:
            return "Annual Report"
        return "Income Statement"
    if "cash flow" in low or "statement of cash flows" in low:
        if "annual report" in low or "10-k" in low:
            return "Annual Report"
        return "Cash Flow Statement"
    if "annual report" in low or "10-k" in low or "form 10-q" in low:
        return "Annual Report"
    if "equity research" in low or "analyst" in low or "target price" in low or "research report" in low:
        return "Financial Research Report"
    return "Financial Report"
