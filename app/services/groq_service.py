import json
import logging
from typing import Any

from fastapi.concurrency import run_in_threadpool
from groq import Groq
from groq.types.chat import ChatCompletion
from pydantic import ValidationError

from app.core.config import settings
from app.models.response import GeneratedJobDescription


logger = logging.getLogger(__name__)

PROMPT_TEMPLATE = """You are an expert HR manager and recruitment specialist.

Generate a professional job description for the given job title.

Return ONLY valid JSON with the following fields:
{{
  \"job_summary\": \"\",
  \"responsibilities\": [],
  \"required_skills\": [],
  \"preferred_qualifications\": []
}}

Job Title: {job_title}

Ensure the description is realistic, industry-standard, ATS-friendly, and suitable for posting on a professional job board. Make the job_summary slightly more detailed, around 3 to 5 sentences."""



class GroqServiceError(Exception):
    pass


class GroqService:
    def __init__(self) -> None:
        self._client: Groq | None = None

    def _get_client(self) -> Groq:
        if not settings.groq_api_key:
            raise GroqServiceError("GROQ_API_KEY is not configured.")

        if self._client is None:
            self._client = Groq(api_key=settings.groq_api_key)

        return self._client

    async def generate_job_description(self, job_title: str) -> GeneratedJobDescription:
        completion = await run_in_threadpool(self._create_completion, job_title)
        content = self._extract_content(completion)
        payload = self._parse_json(content)
        payload["job_title"] = job_title

        try:
            return GeneratedJobDescription.model_validate(payload)
        except ValidationError as exc:
            logger.error("Groq response failed schema validation: %s", exc)
            raise GroqServiceError("The AI response could not be validated.") from exc

    def _create_completion(self, job_title: str) -> ChatCompletion:
        client = self._get_client()

        try:
            return client.chat.completions.create(
                model=settings.groq_model,
                temperature=0.6,
                messages=[
                    {
                        "role": "system",
                        "content": "Return only valid JSON for the requested job description.",
                    },
                    {"role": "user", "content": PROMPT_TEMPLATE.format(job_title=job_title)},
                ],
                response_format={"type": "json_object"},
            )
        except Exception as exc:
            logger.error("Groq API request failed: %s", exc)
            raise GroqServiceError("Failed to generate content from the Groq API.") from exc

    @staticmethod
    def _extract_content(completion: ChatCompletion) -> str:
        if not completion.choices:
            raise GroqServiceError("The Groq API returned no choices.")

        message = completion.choices[0].message
        if not message.content:
            raise GroqServiceError("The Groq API returned an empty response.")

        return message.content

    @staticmethod
    def _parse_json(content: str) -> dict[str, Any]:
        try:
            parsed_content = json.loads(content)
        except json.JSONDecodeError as exc:
            logger.error("Failed to parse Groq JSON response: %s", content)
            raise GroqServiceError("The AI response was not valid JSON.") from exc

        expected_fields = {
            "job_summary",
            "responsibilities",
            "required_skills",
            "preferred_qualifications",
        }

        missing_fields = expected_fields.difference(parsed_content.keys())
        if missing_fields:
            raise GroqServiceError(
                f"The AI response is missing required fields: {', '.join(sorted(missing_fields))}."
            )

        return parsed_content
