from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.session import InterviewSession
from app.schemas.session import CreateSessionRequest, CreateSessionResponse


router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.post("", response_model=CreateSessionResponse)
def create_session(payload: CreateSessionRequest, db: Session = Depends(get_db)):
    session = InterviewSession(
        candidate_name=payload.candidate_name,
        target_role=payload.target_role,
        status="created",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return CreateSessionResponse(session_id=session.id, status=session.status)
