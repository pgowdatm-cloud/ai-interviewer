import asyncio
import json
import os
import sys
import time
from pathlib import Path

import streamlit as st

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

try:
    for key in (
        "GROQ_API_KEY",
        "GROQ_MODEL",
        "BEYOND_PRESENCE_API_KEY",
        "MAX_RESUME_SIZE_MB",
        "INTERVIEW_QUESTION_LIMIT",
        "CORS_ORIGINS",
    ):
        if key not in os.environ:
            try:
                os.environ[key] = str(st.secrets[key])
            except Exception:
                pass

            os.environ["DATABASE_URL"] = "sqlite:////tmp/ai_interviewer.db"
except Exception:
    pass

from app.database.connection import Base, engine, SessionLocal
from app.models.message import InterviewMessage
from app.models.resume import ResumeProfile as ResumeProfileModel
from app.models.result import InterviewResult
from app.models.session import InterviewSession
from app.schemas.resume import ResumeProfile
from app.services.avatar_service import AvatarService
from app.services.evaluation_service import EvaluationService
from app.services.interview_service import InterviewService
from app.services.resume_service import ResumeService


st.set_page_config(
    page_title="AI Interviewer",
    page_icon="AI",
    layout="wide",
)

Base.metadata.create_all(bind=engine)

st.markdown(
    """
    <style>
    :root { --blue:#2563eb; --navy:#0f172a; --muted:#64748b; --border:#e2e8f0; }
    .stApp { background:linear-gradient(180deg,#fff 0%,#f8fbff 100%); }
    header[data-testid="stHeader"] { background:rgba(255,255,255,.96); }
    [data-testid="stSidebar"] { display:none; }
    .block-container { max-width:1180px; padding-top:2rem; }
    h1,h2,h3,p,label { color:#111827 !important; }
    .brand-row { display:flex; align-items:center; justify-content:space-between;
      min-height:76px; border-bottom:1px solid var(--border); margin-bottom:24px; }
    .brand { display:flex; align-items:center; gap:11px; }
    .brand-mark { width:42px;height:42px;border-radius:11px;display:grid;place-items:center;
      background:var(--navy);color:white;font-size:14px;font-weight:900; }
    .brand-name strong { display:block;font-size:17px; }
    .brand-name small { color:var(--muted); }
    .priya-avatar { width:58px;height:58px;border-radius:50%;display:grid;place-items:center;
      background:linear-gradient(135deg,#dbeafe,#93c5fd);border:4px solid #dbeafe;
      color:#1e3a8a;font-weight:900;font-size:20px; }
    .stButton>button { border-radius:9px !important; min-height:48px; font-weight:800; }
    .stButton>button[kind="primary"] { background:#2563eb; border-color:#2563eb; }
    </style>
    """,
    unsafe_allow_html=True,
)

if "step" not in st.session_state:
    st.session_state.step = "welcome"
if "transcript" not in st.session_state:
    st.session_state.transcript = []


def run_async(coro):
    return asyncio.run(coro)


def brand_header():
    st.markdown(
        """
        <div class="brand-row">
          <div class="brand">
            <div class="brand-mark">AI</div>
            <div class="brand-name"><strong>AI Interviewer</strong><small>Practice. Improve. Get Hired.</small></div>
          </div>
          <div style="color:#64748b;font-size:13px;font-weight:700;">Interview session</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def reset_app():
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()


brand_header()

if st.session_state.step == "welcome":
    left, right = st.columns([1.15, 0.85], gap="large")
    with left:
        st.markdown('<p style="color:#2563eb;font-weight:900;letter-spacing:.12em;font-size:12px;">PRACTICE WITH PURPOSE</p>', unsafe_allow_html=True)
        st.markdown("# Prepare for your next interview.")
        st.write("Upload your resume and practice role-specific questions with evidence-based feedback.")
    with right:
        st.markdown("### Candidate details")
        candidate_name = st.text_input("Candidate name", placeholder="Asha")
        target_role = st.text_input("Target role", placeholder="Python Developer")
        if st.button("Continue", type="primary", use_container_width=True):
            if len(candidate_name.strip()) < 2 or len(target_role.strip()) < 2:
                st.error("Enter a candidate name and target role.")
            else:
                db = SessionLocal()
                session = InterviewSession(candidate_name=candidate_name.strip(), target_role=target_role.strip(), status="created")
                db.add(session)
                db.commit()
                db.refresh(session)
                st.session_state.session_id = session.id
                st.session_state.candidate_name = candidate_name.strip()
                st.session_state.target_role = target_role.strip()
                db.close()
                st.session_state.step = "resume"
                st.rerun()

elif st.session_state.step == "resume":
    st.markdown('<p style="color:#2563eb;font-weight:900;font-size:12px;">STEP 2 OF 4</p>', unsafe_allow_html=True)
    st.markdown("## Upload your resume")
    uploaded = st.file_uploader("Choose a text-based PDF", type=["pdf"])
    if uploaded:
        if st.button("Process resume", type="primary"):
            content = uploaded.getvalue()
            if not content.startswith(b"%PDF-"):
                st.error("The uploaded file is not a valid PDF.")
            elif len(content) > 5 * 1024 * 1024:
                st.error("PDF exceeds the 5 MB limit.")
            else:
                try:
                    with st.spinner("Analyzing your resume..."):
                        resume_service = ResumeService()
                        profile = run_async(resume_service.create_profile(resume_service.extract_text(content)))
                    db = SessionLocal()
                    existing = db.query(ResumeProfileModel).filter_by(session_id=st.session_state.session_id).first()
                    if existing:
                        db.delete(existing)
                    record = ResumeProfileModel(
                        session_id=st.session_state.session_id,
                        extracted_text=resume_service.extract_text(content),
                        structured_profile_json=profile.model_dump_json(),
                        parse_status="processed",
                    )
                    db.add(record)
                    session = db.get(InterviewSession, st.session_state.session_id)
                    session.status = "resume_processed"
                    db.commit()
                    db.close()
                    st.session_state.resume_summary = profile.summary
                    st.success("Resume processed successfully.")
                except Exception as exc:
                    st.error(str(exc))

    if "resume_summary" in st.session_state:
        st.info(st.session_state.resume_summary)
        if st.button("Continue", type="primary"):
            st.session_state.step = "mode"
            st.rerun()

elif st.session_state.step == "mode":
    st.markdown('<p style="text-align:center;color:#2563eb;font-weight:900;font-size:12px;">STEP 3 OF 4</p>', unsafe_allow_html=True)
    st.markdown("<h2 style='text-align:center;'>Choose an interview mode</h2>", unsafe_allow_html=True)
    text_col, video_col = st.columns(2)
    mode = text_col.radio("Interview mode", ["text", "video"], format_func=lambda value: "Text Interview" if value == "text" else "Video Interview", horizontal=True)
    if mode == "video":
        availability = AvatarService().availability()
        st.caption(availability["message"])
    if st.button("Start interview", type="primary", use_container_width=True):
        if mode == "video" and not AvatarService().availability()["available"]:
            st.error("Video mode is unavailable. Choose text mode to continue.")
        else:
            db = SessionLocal()
            session = db.get(InterviewSession, st.session_state.session_id)
            record = db.query(ResumeProfileModel).filter_by(session_id=session.id).first()
            profile = ResumeProfile.model_validate_json(record.structured_profile_json)
            plan = run_async(InterviewService().create_plan(session.target_role, profile))
            first_question = plan.questions[0].question
            session.interview_mode = mode
            session.interview_plan_json = plan.model_dump_json()
            session.current_question_number = 1
            session.status = "in_progress"
            db.add(InterviewMessage(session_id=session.id, speaker="interviewer", message_text=first_question, question_number=1))
            db.commit()
            db.close()
            st.session_state.mode = mode
            st.session_state.question_number = 1
            st.session_state.transcript = [{"speaker": "interviewer", "text": first_question}]
            st.session_state.step = "interview"
            st.rerun()

elif st.session_state.step == "interview":
    header_left, header_right = st.columns([1, 0.35])
    with header_left:
        st.markdown(
            f"<div style='display:flex;align-items:center;gap:12px;'>"
            f"<div class='priya-avatar'>P</div>"
            f"<div><strong style='font-size:16px;'>Priya</strong><br>"
            f"<span style='color:#64748b;font-size:12px;'>● {'Video' if st.session_state.mode == 'video' else 'Text'} mode</span></div></div>",
            unsafe_allow_html=True,
        )
    with header_right:
        st.caption(f"Question {st.session_state.question_number} of 8")
        if st.button("End interview"):
            st.session_state.step = "results"
            st.rerun()

    for message in st.session_state.transcript:
        if message["speaker"] == "candidate":
            st.chat_message("user").write(message["text"])
        else:
            st.chat_message("assistant", avatar="P").write(message["text"])

    answer = st.chat_input("Type your answer...")
    if answer:
        st.session_state.transcript.append({"speaker": "candidate", "text": answer})
        db = SessionLocal()
        session = db.get(InterviewSession, st.session_state.session_id)
        record = db.query(ResumeProfileModel).filter_by(session_id=session.id).first()
        profile = ResumeProfile.model_validate_json(record.structured_profile_json)
        plan = json.loads(session.interview_plan_json)
        current_number = max(1, min(session.current_question_number, 8))
        current_question = plan["questions"][current_number - 1]["question"]
        db.add(InterviewMessage(session_id=session.id, speaker="candidate", message_text=answer, question_number=current_number))
        next_number = current_number + 1
        if next_number <= len(plan["questions"]):
            next_question = run_async(
                InterviewService().next_turn(
                    session.target_role,
                    profile,
                    current_question,
                    answer,
                    next_number,
                )
            )
            if next_number == len(plan["questions"]) or "question" not in next_question.lower():
                next_question = plan["questions"][next_number - 1]["question"]
        else:
            next_question = "Thank you. The interview is complete. You can now view your evaluation."
        db.add(InterviewMessage(
            session_id=session.id,
            speaker="interviewer",
            message_text=next_question,
            question_number=min(next_number, len(plan["questions"])),
        ))
        session.current_question_number = min(next_number, len(plan["questions"]))
        db.commit()
        db.close()
        st.session_state.question_number = min(next_number, 8)
        typing_placeholder = st.empty()
        typing_placeholder.chat_message("assistant", avatar="P").write("Priya is typing...")
        time.sleep(1.5)
        typing_placeholder.empty()
        st.session_state.transcript.append({"speaker": "interviewer", "text": next_question})
        st.rerun()

elif st.session_state.step == "results":
    db = SessionLocal()
    session = db.get(InterviewSession, st.session_state.session_id)
    resume_record = db.query(ResumeProfileModel).filter_by(session_id=session.id).first()
    profile = ResumeProfile.model_validate_json(resume_record.structured_profile_json) if resume_record else ResumeProfile()
    messages = db.query(InterviewMessage).filter_by(session_id=session.id).order_by(InterviewMessage.created_at).all()
    transcript = [(message.speaker, message.message_text) for message in messages]
    scores, explanations, strengths, improvements, topics, overall = run_async(
        EvaluationService().evaluate(session.target_role, profile, transcript)
    )
    existing = db.query(InterviewResult).filter_by(session_id=session.id).first()
    if existing:
        db.delete(existing)
    result = InterviewResult(
        session_id=session.id,
        overall_score=overall,
        category_scores_json=json.dumps(scores),
        strengths_json=json.dumps(strengths),
        improvements_json=json.dumps(improvements),
        recommendations_json=json.dumps(topics),
        rubric_version="rubric-v1",
    )
    session.status = "completed"
    db.add(result)
    db.commit()

    st.markdown("## Interview complete")
    st.metric("Overall score", f"{round(overall)} / 100")
    st.caption("AI-generated practice feedback; not a hiring decision.")

    for label, key in (
        ("Technical knowledge", "technical_knowledge"),
        ("Communication", "communication"),
        ("Problem-solving", "problem_solving"),
        ("Resume / projects", "resume_project_understanding"),
        ("Professionalism", "professionalism"),
    ):
        st.write(label)
        st.progress(scores[key] / 5)
        st.caption(f"{scores[key]} / 5")

    one, two = st.columns(2)
    with one:
        st.markdown("### Strengths")
        for item in strengths:
            st.write(f"- {item}")
    with two:
        st.markdown("### Areas to improve")
        for item in improvements:
            st.write(f"- {item}")
    st.markdown("### Recommended practice")
    for item in topics:
        st.write(f"- {item}")
    db.close()
    if st.button("Start another interview", type="primary"):
        reset_app()
