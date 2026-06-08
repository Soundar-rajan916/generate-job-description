import logging

from fastapi import APIRouter, HTTPException, status

from app.models.request import JobDescriptionRequest
from app.models.response import ErrorResponse, GeneratedJobDescription
from app.services.groq_service import GroqService, GroqServiceError


logger = logging.getLogger(__name__)
router = APIRouter(tags=["Job Description"])
groq_service = GroqService()


@router.post(
    "/generate-job-description",
    response_model=GeneratedJobDescription,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request or AI output"},
        500: {"model": ErrorResponse, "description": "Server or provider error"},
    },
    summary="Generate a professional job description",
)
async def generate_job_description(
    payload: JobDescriptionRequest,
) -> GeneratedJobDescription:
    logger.info("Generating job description for title: %s", payload.job_title)

    try:
        return await groq_service.generate_job_description(payload.job_title)
    except GroqServiceError as exc:
        logger.warning("Job description generation failed: %s", exc)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - defensive error handling
        logger.exception("Unexpected server error during job description generation")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while generating the job description.",
        ) from exc
