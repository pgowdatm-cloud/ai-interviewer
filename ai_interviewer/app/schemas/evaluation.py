from pydantic import BaseModel, Field


class CategoryScores(BaseModel):
    technical_knowledge: int = Field(ge=0, le=5)
    communication: int = Field(ge=0, le=5)
    problem_solving: int = Field(ge=0, le=5)
    resume_project_understanding: int = Field(ge=0, le=5)
    professionalism: int = Field(ge=0, le=5)


class EvaluationOutput(BaseModel):
    category_scores: CategoryScores
    category_explanations: dict[str, str] = Field(default_factory=dict)
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    selected_model_answers: list[str] = Field(default_factory=list)
    recommended_topics: list[str] = Field(default_factory=list)
