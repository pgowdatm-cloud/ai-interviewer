from pydantic import BaseModel, Field


class EducationItem(BaseModel):
    qualification: str = ""
    institution: str = ""
    details: str = ""


class ProjectItem(BaseModel):
    name: str = ""
    description: str = ""
    technologies: list[str] = Field(default_factory=list)


class ExperienceItem(BaseModel):
    role: str = ""
    organization: str = ""
    details: str = ""


class ResumeProfile(BaseModel):
    summary: str = ""
    education: list[EducationItem] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    experience: list[ExperienceItem] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class ResumeUploadResponse(BaseModel):
    status: str
    summary: str
