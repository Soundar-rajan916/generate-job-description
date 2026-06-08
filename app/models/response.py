from pydantic import BaseModel, Field


class GeneratedJobDescription(BaseModel):
    job_title: str = Field(..., examples=["Software Engineer"])
    job_summary: str = Field(..., examples=["We are seeking a skilled Software Engineer..."])
    responsibilities: list[str] = Field(..., examples=[["Build scalable APIs", "Collaborate with product teams"]])
    required_skills: list[str] = Field(..., examples=[["Python", "FastAPI", "REST API design"]])
    preferred_qualifications: list[str] = Field(..., examples=[["Cloud platform experience", "Startup background"]])


class ErrorResponse(BaseModel):
    detail: str
