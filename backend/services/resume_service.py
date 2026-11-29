import uuid
import os
import shutil
from typing import Optional
from fastapi import UploadFile, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from services import resume_parser, resume_scorer
from crud import crud_resume
from db.models import User

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
CHUNK_SIZE = 64 * 1024  # 64 KB

os.makedirs(UPLOAD_DIR, exist_ok=True)


def delete_user_resumes(user_id: uuid.UUID) -> None:
    """Removes all stored uploaded documents for a deleted user account."""
    user_dir = os.path.join(UPLOAD_DIR, str(user_id))
    if os.path.exists(user_dir):
        shutil.rmtree(user_dir, ignore_errors=True)


async def read_and_validate_file_stream(file: UploadFile) -> tuple[bytes, str]:
    """
    Streams file bytes with hard 5MB limit before buffering.
    Validates magic bytes for PDF (%PDF-) and DOCX (PK\x03\x04).
    """
    # 1. Early Content-Length header rejection if provided
    content_length = file.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="File size exceeds the 5MB limit."
                )
        except ValueError:
            pass

    # 2. Chunked stream reading with hard byte cap
    total_bytes = 0
    chunks = []
    while True:
        chunk = await file.read(CHUNK_SIZE)
        if not chunk:
            break
        total_bytes += len(chunk)
        if total_bytes > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="File size exceeds the 5MB limit."
            )
        chunks.append(chunk)

    if total_bytes == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty."
        )

    file_bytes = b"".join(chunks)

    # 3. Magic bytes validation (PDF %PDF- or ZIP PK\x03\x04 for DOCX)
    detected_mime: Optional[str] = None
    if file_bytes.startswith(b"%PDF-"):
        detected_mime = "application/pdf"
    elif file_bytes.startswith(b"PK\x03\x04"):
        detected_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else:
        # Fallback to python-magic if available in environment
        try:
            import magic  # type: ignore
            detected_mime = magic.from_buffer(file_bytes, mime=True)
        except Exception:
            detected_mime = "unknown"

    allowed_mimes = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ]
    if detected_mime not in allowed_mimes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF and DOCX files are allowed."
        )

    return file_bytes, detected_mime


async def process_and_score_resume(
    db: AsyncSession, 
    file: UploadFile, 
    target_role: str, 
    current_user: User
) -> list:
    """
    Stream file bytes, validate size and magic MIME type,
    extract text sections, and calculate resume evaluation score.
    """
    file_bytes, detected_mime = await read_and_validate_file_stream(file)

    # Store Securely in user-scoped directory
    safe_filename = os.path.basename(file.filename or "resume.pdf")
    # Sanitize filename of path separators and unsafe characters
    safe_filename = "".join(c for c in safe_filename if c.isalnum() or c in "._-")
    user_dir = os.path.join(UPLOAD_DIR, str(current_user.id))
    os.makedirs(user_dir, exist_ok=True)

    storage_key = f"{uuid.uuid4()}_{safe_filename}"
    file_path = os.path.join(user_dir, storage_key)
    with open(file_path, "wb") as f:
        f.write(file_bytes)

    # Parse Text
    try:
        if detected_mime == "application/pdf":
            raw_text = resume_parser.parse_pdf(file_bytes)
        else:
            raw_text = resume_parser.parse_docx(file_bytes)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to extract text from resume: {str(exc)}"
        )

    # Heuristic content guard
    if not resume_parser.looks_like_resume(raw_text):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded document does not appear to be a valid resume/CV. Please upload a PDF or DOCX file containing relevant details (such as experience, education, projects, or skills)."
        )

    # Calculate Evaluation Scores
    score_data = resume_scorer.score_resume(raw_text, target_role)

    # Persist in DB
    resume_record = await crud_resume.create_resume(
        db,
        user_id=current_user.id,
        filename=safe_filename,
        storage_key=storage_key,
        raw_text=raw_text,
        score_data=score_data
    )

    return [
        {
            "id": resume_record.id,
            "filename": safe_filename,
            "target_role": target_role,
            "ats_score": score_data.get("overall_score", 0),
            "matched_keywords": score_data.get("matched_skills", []),
            "missing_keywords": score_data.get("missing_skills", []),
            "formatting_issues": score_data.get("formatting_feedback", []),
            "created_at": resume_record.created_at
        }
    ]
