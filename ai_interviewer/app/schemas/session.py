from pydantic import BaseModel, Field, field_validator


class CreateSessionRequest(BaseModel):
    candidate_name: str = Field(min_length=1, max_length=100)
    target_role: str = Field(min_length=1, max_length=150)

    @field_validator("candidate_name", "target_role")
    @classmethod
    def trim_and_require(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Value cannot be blank")
        return value


class CreateSessionResponse(BaseModel):
    session_id: str
    status: str
