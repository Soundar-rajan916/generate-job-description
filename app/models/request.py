from pydantic import BaseModel, Field, field_validator


class JobDescriptionRequest(BaseModel):
    job_title: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Target job title for the generated job description.",
        examples=["Software Engineer"],
    )

    @field_validator("job_title")
    @classmethod
    def validate_job_title(cls, value: str) -> str:
        cleaned_value = value.strip()
        if len(cleaned_value) < 2:
            raise ValueError("job_title must contain at least 2 characters")

        if not any(character.isalpha() for character in cleaned_value):
            raise ValueError("job_title must contain alphabetic characters")

        return cleaned_value
