from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import validate_pdf_upload
from app.database.connection import get_db
from app.models.resume import ResumeProfile as ResumeProfileModel
from app.models.session import InterviewSession
from app.schemas.resume import ResumeUploadResponse
from app.services.resume_service import ResumeService


router = APIRouter(prefix="/api/sessions", tags=["resume"])


def get_session(db: Session, session_id: str) -> InterviewSession:
    session = db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    return session


@router.post("/{session_id}/resume", response_model=ResumeUploadResponse)
async def upload_resume(
    session_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    session = get_session(db, session_id)
    content = await file.read()
    try:
        validate_pdf_upload(file.filename or "", content, get_settings().max_resume_size_mb)
        profile = await ResumeService().create_profile(ResumeService().extract_text(content))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Resume processing failed.") from exc

    existing = db.query(ResumeProfileModel).filter_by(session_id=session_id).first()
    if existing:
        db.delete(existing)
    record = ResumeProfileModel(
        session_id=session_id,
        extracted_text=ResumeService().extract_text(content),
        structured_profile_json=profile.model_dump_json(),
        parse_status="processed",
    )
    db.add(record)
    session.status = "resume_processed"
    db.commit()
    return ResumeUploadResponse(status="processed", summary=profile.summary)


@router.get("/{session_id}/resume")
def get_resume(session_id: str, db: Session = Depends(get_db)):
    get_session(db, session_id)
    record = db.query(ResumeProfileModel).filter_by(session_id=session_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Resume profile not found.")
    return {"status": record.parse_status, "profile": record.structured_profile_json}
