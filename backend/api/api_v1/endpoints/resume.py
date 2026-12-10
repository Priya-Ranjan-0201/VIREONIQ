from typing import List
import uuid
from fastapi import APIRouter, Depends, UploadFile, File, Form, Request, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from db.session import get_db
from schemas.resume import ResumeUploadResponse, ResumeHistoryResponse
from services import resume_service
from api import deps
from db.models import Resume, User
from crud import crud_resume
from core.rate_limit import limiter
from core.storage import get_storage_backend

router = APIRouter()

@router.post("/upload", response_model=List[ResumeUploadResponse])
@limiter.limit("10/minute")
async def upload_resume(
    request: Request,
    file: UploadFile = File(...),
    target_role: str = Form(...),
    current_user: User = Depends(deps.get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload a PDF/DOCX resume, parse it, run NLP gap analysis, 
    and return the ATS scores.
    """
    resumes = await resume_service.process_and_score_resume(db, file, target_role, current_user)
    return resumes

@router.get("/history", response_model=ResumeHistoryResponse)
async def get_resume_history(
    current_user: User = Depends(deps.get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all previously uploaded resumes and their scores.
    """
    resumes = await crud_resume.get_user_resumes(db, current_user.id)
    return {"resumes": resumes}


@router.delete("/{resume_id}", status_code=status.HTTP_200_OK)
async def delete_resume(
    resume_id: uuid.UUID,
    current_user: User = Depends(deps.get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """User-initiated deletion of an uploaded resume and its stored object."""
    stmt = select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id)
    resume = (await db.execute(stmt)).scalars().first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    storage_key = getattr(resume, "file_url", None) or getattr(resume, "storage_key", None)
    if storage_key:
        try:
            get_storage_backend().delete_object(storage_key)
        except Exception:
            pass
    await db.delete(resume)
    await db.commit()
    return {"status": "deleted", "resume_id": str(resume_id)}


# ─── ATS SCORING, JD MATCHING & SECTION REWRITER ───

@router.post("/extract-text")
@limiter.limit("20/minute")
async def extract_resume_text_endpoint(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(deps.get_current_active_user),
):
    """
    Extract plain text from an uploaded PDF, DOCX, TXT, or MD resume using the isolated server-side parser.
    """
    from services import resume_parser
    from core.storage import scan_bytes_for_malware

    filename = (file.filename or "").lower()
    if filename.endswith(".txt") or filename.endswith(".md"):
        raw = await file.read(resume_service.MAX_FILE_SIZE + 1)
        if len(raw) > resume_service.MAX_FILE_SIZE:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File size exceeds the 5MB limit.")
        extracted = resume_parser.strip_hidden_text(raw.decode("utf-8", errors="replace")).strip()
        return {"filename": file.filename, "text": extracted, "word_count": len(extracted.split())}

    file_bytes, detected_mime = await resume_service.read_and_validate_file_stream(file)
    try:
        scan_bytes_for_malware(file_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"File rejected by malware scanner: {exc}")

    try:
        extracted = resume_parser.parse_document_isolated(file_bytes, detected_mime)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except TimeoutError as exc:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail=str(exc))

    extracted = (extracted or "").strip()
    if not extracted:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Could not extract readable text from this file. If it is a scanned image PDF, please paste the text or export a text-based PDF/DOCX.",
        )

    return {
        "filename": file.filename,
        "text": extracted,
        "word_count": len(extracted.split()),
    }


@router.post("/ats-score")
async def compute_ats_score_endpoint(
    payload: dict,
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Computes an ATS resume score and section-by-section breakdown.
    """
    from services.resume_scorer import compute_ats_compatibility_score
    from services.github_cv_verifier import verify_cv_with_github

    cv_text = payload.get("cv_text", "")
    skills = payload.get("skills", [])
    job_description = payload.get("job_description", "")
    github_url = payload.get("github_url", "")

    result = compute_ats_compatibility_score(
        cv_text=cv_text,
        candidate_skills=skills,
        job_description=job_description,
        github_url=github_url,
    )
    gh_verification = await verify_cv_with_github(
        cv_text=cv_text,
        detected_skills=result.get("detected_skills", []),
        github_url=github_url,
    )
    result["github_verification"] = gh_verification
    if gh_verification.get("status") == "verified" and gh_verification.get("suggested_project_block"):
        result.setdefault("ats_rewrites", []).append({
            "section": f"GitHub-Verified Projects Block (@{gh_verification['username']})",
            "reason": f"Cross-checked {gh_verification['public_repos']} public repos on GitHub; {len(gh_verification.get('verified_skills', []))} CV skills verified in code.",
            "original": "Unverified or plain project text without live GitHub links",
            "rewritten": gh_verification["suggested_project_block"],
        })
    return result


@router.post("/jd-match")
async def match_jd_endpoint(
    payload: dict,
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Computes semantic and lexical alignment between candidate CV and target Job Description.
    """
    from services.role_comparison_service import match_job_description
    cv_text = payload.get("cv_text", "")
    jd = payload.get("job_description", "")
    skills = payload.get("candidate_skills", [])
    return match_job_description(cv_text=cv_text, job_description=jd, candidate_skills=skills)


@router.post("/rewrite")
async def rewrite_section_endpoint(
    payload: dict,
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Rewrites a resume section using Tier-1 action verbs and STAR methodology.
    """
    from services.resume_builder_service import rewrite_resume_section
    section = payload.get("section", "Summary")
    content = payload.get("content", "")
    target_role = payload.get("target_role", "Software Engineer")
    return rewrite_resume_section(section=section, content=content, target_role=target_role)
