import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.message import InterviewMessage
from app.models.resume import ResumeProfile as ResumeProfileModel
from app.models.session import InterviewSession
from app.schemas.interview import (
    InterviewMessageRequest,
    InterviewMessageResponse,
    InterviewStartRequest,
    InterviewStartResponse,
)
from app.schemas.resume import ResumeProfile
from app.services.avatar_service import AvatarService
from app.services.interview_service import InterviewService


router = APIRouter(prefix="/api/sessions", tags=["interview"])


def get_session(db: Session, session_id: str) -> InterviewSession:
    session = db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    return session


def get_profile(db: Session, session_id: str) -> ResumeProfile:
    record = db.query(ResumeProfileModel).filter_by(session_id=session_id).first()
    if not record:
        raise HTTPException(status_code=409, detail="Upload and process a resume before starting.")
    return ResumeProfile.model_validate_json(record.structured_profile_json)


@router.post("/{session_id}/interview/start", response_model=InterviewStartResponse)
async def start_interview(
    session_id: str,
    payload: InterviewStartRequest,
    db: Session = Depends(get_db),
):
    session = get_session(db, session_id)
    profile = get_profile(db, session_id)
    if payload.mode == "video":
        try:
            AvatarService().create_session()
        except RuntimeError as exc:
            raise HTTPException(
                status_code=503,
                detail=f"{exc}. Select text mode to continue.",
            ) from exc
    plan = await InterviewService().create_plan(session.target_role, profile)
    first_question = plan.questions[0].question
    session.interview_mode = payload.mode
    session.interview_plan_json = plan.model_dump_json()
    session.current_question_number = 1
    session.status = "in_progress"
    db.add(InterviewMessage(
        session_id=session_id,
        speaker="interviewer",
        message_text=first_question,
        question_number=1,
    ))
    db.commit()
    return InterviewStartResponse(
        session_id=session_id,
        question_number=1,
        question=first_question,
    )


@router.post("/{session_id}/interview/message", response_model=InterviewMessageResponse)
async def submit_answer(
    session_id: str,
    payload: InterviewMessageRequest,
    db: Session = Depends(get_db),
):
    session = get_session(db, session_id)
    if session.status not in {"in_progress", "resume_processed"}:
        raise HTTPException(status_code=409, detail="The interview is not in progress.")
    answer = payload.answer.strip()
    if not answer:
        raise HTTPException(status_code=422, detail="Answer cannot be blank.")
    profile = get_profile(db, session_id)
    if not session.interview_plan_json:
        raise HTTPException(status_code=409, detail="Start the interview before submitting answers.")
    plan = json.loads(session.interview_plan_json)
    questions = plan["questions"]
    current_number = max(1, min(session.current_question_number, 8))
    current_question = questions[current_number - 1]["question"]

    db.add(InterviewMessage(
        session_id=session_id,
        speaker="candidate",
        message_text=answer,
        question_number=current_number,
    ))

    next_number = current_number + 1
    if next_number <= len(questions):
        next_question = await InterviewService().next_turn(
            session.target_role,
            profile,
            current_question,
            answer,
            next_number,
        )
        if next_number == len(questions) or "question" not in next_question.lower():
            next_question = questions[next_number - 1]["question"]
    else:
        next_question = "Thank you. The interview is complete. You can now view your evaluation."

    db.add(InterviewMessage(
        session_id=session_id,
        speaker="interviewer",
        message_text=next_question,
        question_number=min(next_number, len(questions)),
    ))
    session.current_question_number = min(next_number, len(questions))
    db.commit()
    return InterviewMessageResponse(
        question_number=min(next_number, len(questions)),
        interviewer_message=next_question,
    )


