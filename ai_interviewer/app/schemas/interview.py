from pydantic import BaseModel, Field


class InterviewStartRequest(BaseModel):
    mode: str = Field(pattern="^(text|video)$")


class InterviewStartResponse(BaseModel):
    session_id: str
    question_number: int
    question: str


class InterviewMessageRequest(BaseModel):
    answer: str = Field(min_length=1, max_length=5000)


class InterviewMessageResponse(BaseModel):
    question_number: int
    interviewer_message: str


class InterviewQuestion(BaseModel):
    category: str
    question: str


class InterviewPlan(BaseModel):
    questions: list[InterviewQuestion]
