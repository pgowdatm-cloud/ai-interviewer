import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.message import InterviewMessage
from app.models.resume import ResumeProfile as ResumeProfileModel
from app.models.result import InterviewResult
from app.models.session import InterviewSession
from app.schemas.resume import ResumeProfile
from app.services.evaluation_service import EvaluationService


router = APIRouter(prefix="/api/sessions", tags=["results"])


@router.post("/{session_id}/interview/end")
async def evaluate_and_end(session_id: str, db: Session = Depends(get_db)):
    session = db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    resume_record = db.query(ResumeProfileModel).filter_by(session_id=session_id).first()
    profile = ResumeProfile.model_validate_json(resume_record.structured_profile_json) if resume_record else ResumeProfile()

    messages = db.query(InterviewMessage).filter_by(session_id=session_id).order_by(InterviewMessage.created_at).all()
    transcript = [(message.speaker, message.message_text) for message in messages]
    scores, explanations, strengths, improvements, topics, overall = await EvaluationService().evaluate(
        session.target_role,
        profile,
        transcript,
    )

    existing = db.query(InterviewResult).filter_by(session_id=session_id).first()
    if existing:
        db.delete(existing)
    result = InterviewResult(
        session_id=session_id,
        overall_score=overall,
        category_scores_json=json.dumps(scores),
        strengths_json=json.dumps(strengths),
        improvements_json=json.dumps(improvements),
        recommendations_json=json.dumps(topics),
        rubric_version="rubric-v1",
    )
    session.status = "completed"
    session.completed_at = datetime.now(timezone.utc)
    db.add(result)
    db.commit()
    return {"session_id": session_id, "status": "completed", "overall_score": overall}


@router.get("/{session_id}/result")
def get_result(session_id: str, db: Session = Depends(get_db)):
    session = db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    result = db.query(InterviewResult).filter_by(session_id=session_id).first()
    if not result:
        raise HTTPException(status_code=409, detail="Interview has not been evaluated yet.")
    return {
        "candidate_name": session.candidate_name,
        "target_role": session.target_role,
        "interview_mode": session.interview_mode,
        "completion_date": session.completed_at.isoformat() if session.completed_at else None,
        "overall_score": result.overall_score,
        "category_scores": json.loads(result.category_scores_json),
        "strengths": json.loads(result.strengths_json),
        "improvements": json.loads(result.improvements_json),
        "recommended_topics": json.loads(result.recommendations_json),
        "rubric_version": result.rubric_version,
        "disclaimer": "AI-generated practice feedback; not a hiring decision.",
    }
