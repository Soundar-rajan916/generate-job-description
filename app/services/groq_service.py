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

PROMPT_TEMPLATE = """You are writing a job description for: "{job_title}".

First, identify what category this role falls into:
- TECHNICAL: software engineer, data scientist, DevOps, etc.
- CREATIVE: editor, writer, designer, photographer, videographer, etc.
- OPERATIONS: coordinator, analyst, project manager, HR, finance, etc.
- CUSTOMER-FACING: sales, support, account manager, etc.

Then follow these rules based on the category:

TECHNICAL roles → use precise technical language, name specific tools, frameworks, and stack requirements.

CREATIVE roles → write like a human, not a policy document. Describe what the person actually does on a Tuesday. Name the deliverables (articles, videos, campaigns), the tools they use (Figma, Final Cut, Notion), and the team they sit in. NEVER use: "ensure consistency", "oversee the creation of", "collaborate cross-functionally", "drive engagement", "leverage", "synergies", or any phrase that could appear in any job description for any company.

OPERATIONS roles → be specific about scope. How many people, how much budget, what systems, what cadence. Replace "manage projects" with "run weekly sprint reviews for a 6-person team".

CUSTOMER-FACING roles → describe the actual customer interaction. Inbound or outbound? What's the sales cycle? What does a good day look like?

For ALL roles:
- Responsibilities = what they actually do, not what they "ensure" or "oversee"
- Required skills = things you'd test for in an interview, not personality traits
- Preferred qualifications = specific backgrounds or tools that give a head start, not "strong communication skills"

BAD example (editor role):
"Oversee the creation, refinement, and publication of high-quality written content across multiple platforms."

GOOD example (editor role):
"Edit 8–12 articles per week for grammar, clarity, and voice — catching both line-level errors and structural issues before publication."

Return ONLY this JSON, no markdown, no extra text:
{{
  "job_summary": "3 sentences max. What is this job, who does it report to (if obvious), and what does success look like in 6 months?",
  "responsibilities": ["6–8 items. Each starts with a strong verb. Each describes one specific, observable task."],
  "required_skills": ["5–7 items. Concrete and testable — tools, years of experience, specific domain knowledge."],
  "preferred_qualifications": ["3–5 items. Real differentiators — portfolio types, niche tools, industry background."]
}}"""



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
