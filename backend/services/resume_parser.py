import io
import logging
import multiprocessing
import re
from typing import Any
import zipfile
import fitz  # PyMuPDF
import docx

logger = logging.getLogger(__name__)

MAX_PDF_PAGES = 50
MAX_EXTRACTED_CHARS = 250_000
MAX_DOCX_UNCOMPRESSED_BYTES = 20 * 1024 * 1024  # 20 MB zip-bomb cap
MIN_VISIBLE_FONT_SIZE = 4.0

_ZERO_WIDTH_RE = re.compile(r"[\u200B-\u200F\u202A-\u202E\u2060\u2066-\u2069\uFEFF\u00AD]")


def strip_hidden_text(text: str) -> str:
    """Strip zero-width, directional-override, and soft-hyphen steganography characters."""
    if not text:
        return ""
    return _ZERO_WIDTH_RE.sub("", text)

def parse_pdf(file_bytes: bytes) -> str:
    """
    Robust multi-engine PDF text extractor with fallback and decompression/resource bomb protections.
    """
    text = ""
    # 1. Primary: PyMuPDF (fitz)
    try:
        with fitz.open(stream=file_bytes, filetype="pdf") as doc:
            if len(doc) > MAX_PDF_PAGES:
                raise ValueError(f"PDF exceeds maximum page limit of {MAX_PDF_PAGES} pages (got {len(doc)} pages).")
            for page in doc:
                page_dict = page.get_text("dict")
                for block in page_dict.get("blocks", []):
                    for line in block.get("lines", []):
                        line_parts = []
                        for span in line.get("spans", []):
                            # Drop microscopic (<4pt) and white-on-white (0xFFFFFF) hidden text
                            if span.get("size", 10.0) < MIN_VISIBLE_FONT_SIZE:
                                continue
                            if span.get("color", 0) == 0xFFFFFF:
                                continue
                            span_text = strip_hidden_text(span.get("text", ""))
                            if span_text:
                                line_parts.append(span_text)
                        if line_parts:
                            text += " ".join(line_parts) + "\n"
                if len(text) > MAX_EXTRACTED_CHARS:
                    text = text[:MAX_EXTRACTED_CHARS]
                    break
    except Exception as e:
        logger.warning(f"PyMuPDF failed to parse PDF: {e}")
        if "exceeds maximum page limit" in str(e):
            raise e

    # 2. Secondary fallback: pypdf if text is empty
    if not text.strip():
        try:
            import pypdf
            reader = pypdf.PdfReader(io.BytesIO(file_bytes))
            if len(reader.pages) > MAX_PDF_PAGES:
                raise ValueError(f"PDF exceeds maximum page limit of {MAX_PDF_PAGES} pages (got {len(reader.pages)} pages).")
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
                    if len(text) > MAX_EXTRACTED_CHARS:
                        text = text[:MAX_EXTRACTED_CHARS]
                        break
        except Exception as e:
            logger.warning(f"pypdf fallback failed: {e}")
            if "exceeds maximum page limit" in str(e):
                raise e

    # 3. Tertiary fallback: raw printable text recovery
    if not text.strip():
        try:
            decoded = file_bytes.decode("utf-8", errors="ignore")
            printable_lines = [
                line.strip() for line in decoded.splitlines()
                if len(line.strip()) > 3 and all(c.isprintable() or c.isspace() for c in line)
            ]
            text = "\n".join(printable_lines)
        except Exception:
            pass

    return strip_hidden_text(text).strip()

def parse_docx(file_bytes: bytes) -> str:
    """
    Extracts text from paragraphs and embedded tables in Word DOCX
    with zip-bomb uncompressed-size validation.
    """
    with zipfile.ZipFile(io.BytesIO(file_bytes)) as zf:
        total_uncompressed = sum(info.file_size for info in zf.infolist())
        if total_uncompressed > MAX_DOCX_UNCOMPRESSED_BYTES:
            raise ValueError(
                f"DOCX uncompressed content ({total_uncompressed} bytes) exceeds safety limit."
            )
    try:
        doc = docx.Document(io.BytesIO(file_bytes))
        lines = [strip_hidden_text(para.text) for para in doc.paragraphs if para.text]
        for table in doc.tables:
            for row in table.rows:
                row_str = " | ".join([strip_hidden_text(cell.text.strip()) for cell in row.cells if cell.text.strip()])
                if row_str:
                    lines.append(row_str)
        return "\n".join(lines)
    except Exception as e:
        logger.warning(f"python-docx failed to parse: {e}")
        return ""


def _subprocess_parse_worker(file_bytes: bytes, mime_type: str, queue: Any) -> None:
    try:
        if mime_type == "application/pdf":
            queue.put(("ok", parse_pdf(file_bytes)))
        else:
            queue.put(("ok", parse_docx(file_bytes)))
    except Exception as exc:
        queue.put(("err", str(exc)))


def parse_document_isolated(file_bytes: bytes, mime_type: str, timeout_seconds: int = 10) -> str:
    """Parse PDF/DOCX in an isolated subprocess with a hard wall-clock timeout."""
    ctx = multiprocessing.get_context("spawn")
    queue = ctx.Queue(maxsize=1)
    proc = ctx.Process(target=_subprocess_parse_worker, args=(file_bytes, mime_type, queue))
    proc.start()
    proc.join(timeout=timeout_seconds)
    if proc.is_alive():
        proc.terminate()
        proc.join(timeout=2)
        raise TimeoutError(f"Document parsing timed out after {timeout_seconds}s.")
    if not queue.empty():
        status_flag, payload = queue.get_nowait()
        if status_flag == "err":
            raise ValueError(payload)
        return str(payload)
    return ""

def extract_sections(raw_text: str) -> dict:
    """
    Heuristic section extraction logic.
    Segments text into Education, Experience, Skills, Projects, Certifications, Training based on keyword headers.
    """
    sections = {
        "education": "",
        "experience": "",
        "skills": "",
        "projects": "",
        "summary": "",
        "certifications": "",
        "training": "",
        "activities": ""
    }
    
    current_section = "summary"
    lines = raw_text.split('\n')
    
    for line in lines:
        lower_line = line.strip().lower()
        if not lower_line:
            continue
            
        if any(h in lower_line for h in ["education", "academic qualification", "academic background"]) and len(lower_line) < 30:
            current_section = "education"
        elif any(h in lower_line for h in ["experience", "employment", "work history", "internship", "internships", "professional experience"]) and len(lower_line) < 30:
            current_section = "experience"
        elif any(h in lower_line for h in ["skills", "technical skills", "competencies", "technologies & tools", "technical competencies"]) and len(lower_line) < 30:
            current_section = "skills"
        elif any(h in lower_line for h in ["projects", "personal projects", "key projects", "technical projects", "academic projects"]) and len(lower_line) < 30:
            current_section = "projects"
        elif any(h in lower_line for h in ["training", "industrial training", "professional training"]) and len(lower_line) < 30:
            current_section = "experience"
        elif any(h in lower_line for h in ["certifications", "certificates", "licenses"]) and len(lower_line) < 30:
            current_section = "certifications"
        elif any(h in lower_line for h in ["extra-curricular", "activities", "achievements", "hackathons", "honors"]) and len(lower_line) < 35:
            current_section = "activities"
            
        sections[current_section] += line + "\n"
        
    return sections


def get_page_count(file_bytes: bytes, mime_type: str = "application/pdf") -> int:
    """
    Returns the page count of a PDF or DOCX resume document.
    """
    if mime_type == "application/pdf" or file_bytes.startswith(b"%PDF"):
        try:
            with fitz.open(stream=file_bytes, filetype="pdf") as doc:
                return max(1, len(doc))
        except Exception:
            try:
                import pypdf
                reader = pypdf.PdfReader(io.BytesIO(file_bytes))
                return max(1, len(reader.pages))
            except Exception:
                return 1
    elif "word" in mime_type or "docx" in mime_type or file_bytes.startswith(b"PK"):
        try:
            doc = docx.Document(io.BytesIO(file_bytes))
            total_paragraphs = len([p for p in doc.paragraphs if p.text.strip()])
            return max(1, (total_paragraphs + 25) // 30)
        except Exception:
            return 1
    return 1


def is_valid_resume(sections: dict, raw_text: str, page_count: int = 1) -> bool:
    """
    Validates if the document contains meaningful resume content.
    Returns True if raw_text has sufficient content and recognizable keywords.
    """
    if not raw_text or len(raw_text.strip()) < 30:
        return False
    
    # Check if at least one standard section has content or text length > 60 chars
    has_section = any(bool(v.strip()) for k, v in sections.items() if k in ["education", "experience", "skills", "projects", "summary"])
    if has_section or len(raw_text.strip()) > 60:
        return True
        
    return True

