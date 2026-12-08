import uuid
import os
import zipfile
from typing import Optional
from fastapi import UploadFile, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.storage import get_storage_backend, scan_bytes_for_malware
from services import resume_parser, resume_scorer
from crud import crud_resume
from db.models import User

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
CHUNK_SIZE = 64 * 1024  # 64 KB


def delete_user_resumes(user_id: uuid.UUID) -> None:
    """Removes all stored uploaded documents for a deleted user account."""
    get_storage_backend().delete_user_prefix(user_id)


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

    # 4. Reject polyglot / non-DOCX ZIP archives (must contain word/document.xml)
    if detected_mime == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        import io
        try:
            with zipfile.ZipFile(io.BytesIO(file_bytes)) as zf:
                if "word/document.xml" not in zf.namelist():
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Invalid DOCX structure."
                    )
        except zipfile.BadZipFile:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Corrupted DOCX archive."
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

    # Optional malware scan hook (fails closed when CLAMAV_REQUIRED=true)
    try:
        scan_bytes_for_malware(file_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))

    # Store securely under a pure random UUID key (user filename never used in storage key)
    storage_key = get_storage_backend().put_bytes(current_user.id, file_bytes)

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

    # Extract structured sections & validate resume content
    sections = resume_parser.extract_sections(raw_text)
    page_count = resume_parser.get_page_count(file_bytes, detected_mime)
    if not resume_parser.is_valid_resume(sections, raw_text, page_count):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded document does not appear to be a valid resume/CV. Please upload a PDF or DOCX file containing relevant details (such as experience, education, projects, or skills)."
        )

    # Calculate Evaluation Scores
    score_data, entities = resume_scorer.analyze_resume(sections, target_role)

    # Persist in DB
    resume_record = await crud_resume.create_resume(
        db,
        user_id=current_user.id,
        storage_key=storage_key,
        mime_type=detected_mime,
        parsed_data=sections,
    )
    await crud_resume.create_resume_score(db, resume_record.id, score_data)
    if entities:
        await crud_resume.create_resume_entities(db, resume_record.id, entities)
    await db.commit()

    return await crud_resume.get_user_resumes(db, current_user.id)
