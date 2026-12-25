from datetime import datetime, timezone
import uuid

from sqlalchemy import DateTime, String
from sqlalchemy import Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    candidate_name: Mapped[str] = mapped_column(String(100), nullable=False)
    target_role: Mapped[str] = mapped_column(String(150), nullable=False)
    interview_mode: Mapped[str | None] = mapped_column(String(20), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="created", nullable=False)
    interview_plan_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_question_number: Mapped[int] = mapped_column(default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
