# Agent Guide: AI Job Description Generator

## 1. Project Overview

`AI Job Description Generator` is a FastAPI application that generates professional, ATS-friendly job descriptions from a user-provided job title using the Groq API.

The core value is turning a short hiring input, such as `Software Engineer`, into a structured job description suitable for job boards, internal hiring workflows, and ATS systems. The API returns JSON fields for the summary, responsibilities, required skills, and preferred qualifications.

Current status: MVP. The project has one production-shaped AI endpoint, basic health checking, request/response validation, environment-based configuration, logging, and Groq SDK integration. It does not currently include authentication, persistence, a database, a vector store, RAG, LangChain, tests, or CI tooling.

## 2. Tech Stack & Dependencies

### Runtime

- Python: `>=3.12`
- FastAPI: current lockfile resolves `fastapi==0.136.3`; project minimum is `fastapi>=0.115.0`
- Uvicorn: current lockfile resolves `uvicorn==0.49.0`; project minimum is `uvicorn>=0.30.0`
- Package manager: `uv` is preferred because `uv.lock` is committed
- Alternate package install path: `pip install -r requirements.txt`

### AI/ML Libraries

- Groq SDK: current lockfile resolves `groq==1.4.0`; project minimum is `groq>=0.18.0`
- LangChain: not installed
- LlamaIndex: not installed
- OpenAI SDK: not installed
- Anthropic SDK: not installed
- HuggingFace libraries: not installed

### LLM Provider

- Active provider: Groq
- Active model setting: `GROQ_MODEL`, default `llama-3.3-70b-versatile`
- API key setting: `GROQ_API_KEY`
- LLM calls live in `app/services/groq_service.py`

### Vector Database And Embeddings

- Vector DB: not implemented
- ChromaDB: not installed
- Pinecone: not installed
- FAISS: not installed
- Weaviate: not installed
- Embedding model: not configured
- RAG: not implemented

If vector search is added later, put vector-store code behind a service module such as `app/services/vector_store_service.py`. Routes must never call vector DB clients directly.

### Database

- Application database: not implemented
- PostgreSQL: not installed
- SQLite: not used
- MongoDB: not installed
- ORM: not installed

### Dev Tooling

- Formatter: not configured
- Linter: not configured
- Type checker: not configured
- Test runner: not configured in dependencies

If tooling is added, prefer the smallest conventional stack:

```text
ruff==X.X.X
pytest==X.X.X
pytest-asyncio==X.X.X
httpx==X.X.X
mypy==X.X.X
```

### Major Packages

Current direct dependencies from `pyproject.toml` and `requirements.txt`:

```text
fastapi>=0.115.0
groq>=0.18.0
pydantic>=2.8.0
python-dotenv>=1.0.1
uvicorn>=0.30.0
```

Current resolved direct dependency versions from `uv.lock`:

```text
fastapi==0.136.3
groq==1.4.0
pydantic==2.13.4
python-dotenv==1.2.2
uvicorn==0.49.0
```

Important resolved transitive packages:

```text
anyio==4.13.0
httpx==0.28.1
starlette==1.2.1
typing-extensions==4.15.0
```

## 3. Project Architecture & Folder Structure

### Current Folder Tree

```text
ai-job-description-generator/
├── app/                              # FastAPI application package
│   ├── __init__.py                   # Marks app as a Python package
│   ├── main.py                       # FastAPI app creation, logging setup, exception handlers, router registration
│   ├── core/                         # Cross-cutting configuration code
│   │   ├── __init__.py               # Marks core as a package
│   │   └── config.py                 # Loads .env values and exposes global settings
│   ├── models/                       # Pydantic request and response models; this project currently uses models/ instead of schemas/
│   │   ├── __init__.py               # Marks models as a package
│   │   ├── request.py                # JobDescriptionRequest validation
│   │   └── response.py               # GeneratedJobDescription and ErrorResponse schemas
│   ├── routes/                       # API router modules
│   │   ├── __init__.py               # Marks routes as a package
│   │   └── job.py                    # POST /generate-job-description endpoint
│   └── services/                     # Business logic and external provider integrations
│       ├── __init__.py               # Marks services as a package
│       └── groq_service.py           # Prompt template, Groq client creation, LLM call, JSON parsing, schema validation
├── .env.example                      # Safe environment variable template
├── .gitignore                        # Git ignore rules
├── README.md                         # Human-facing setup and usage documentation
├── agent.md                          # Agent-facing single source of truth
├── pyproject.toml                    # Project metadata and uv dependencies
├── requirements.txt                  # pip-compatible dependency list
└── uv.lock                           # uv lockfile for reproducible dependency resolution
```

### Expected Future Layout

Use these directories only when the feature exists. Do not create empty scaffolding.

```text
app/
├── agents/                           # Multi-step agent orchestration; create only if true agents are introduced
├── chains/                           # LLM chain composition; create only if LangChain/LlamaIndex chains are introduced
├── prompts/                          # External .txt or .yaml prompt templates; create when prompts outgrow inline strings
├── schemas/                          # Preferred name for new Pydantic schemas if models/ is intentionally migrated
├── tools/                            # Agent tool/function definitions; create when tool-calling is introduced
├── db/                               # Database connection, sessions, migrations helpers; create when persistence is added
├── utils/                            # Small shared helpers with no business ownership; avoid dumping unrelated code here
└── tests/                            # API, service, and tool tests; create when tests are added
```

### Separation Of Concerns

- `app/main.py` owns app construction, lifespan logging, global exception handlers, and router registration.
- `app/routes/` owns HTTP concerns only: request parsing, response model declaration, status codes, and converting service errors into HTTP errors.
- `app/models/` owns Pydantic data contracts. Keep request and response models explicit and reusable.
- `app/services/` owns business logic and external calls. The Groq API is called only from `GroqService`.
- Prompt templates currently live inline in `app/services/groq_service.py` as `PROMPT_TEMPLATE`.
- Vector store logic does not exist. Add it under `app/services/` if needed.
- LLM calls are made in `app/services/groq_service.py` via `GroqService._create_completion()`.

## 4. API Structure & Routing Conventions

### Current Routes

- Health check: `GET /health`
- Generate job description: `POST /generate-job-description`

### Base URL Pattern

The current MVP does not use a versioned prefix. Existing route paths are root-level.

For new public API groups, prefer a versioned prefix unless preserving backward compatibility with the existing endpoint:

```python
app.include_router(job_router, prefix="/api/v1")
```

Do not move the existing `/generate-job-description` route without an explicit migration decision.

### Router Registration

Routers are registered in `app/main.py`:

```python
from app.routes.job import router as job_router

app.include_router(job_router)
```

When adding a new router, import it in `app/main.py` and call `app.include_router(...)` in the same change.

### Route File Naming

- Use one route file per resource or workflow.
- Use singular workflow names when the endpoint represents an action, such as `job.py`.
- Use noun-based names when the endpoint manages resources, such as `users.py` or `documents.py`.
- Keep route handlers thin. Business logic belongs in `app/services/`.

### Endpoint Function Naming

- Use verb-first function names: `generate_job_description`, `list_documents`, `get_document`, `create_document`.
- Route handlers must be `async def`.
- Add a concrete `response_model` for every successful endpoint.
- Add documented error response models where errors are expected.

### HTTP Method Conventions

- `GET`: read-only retrieval and health checks.
- `POST`: generation, creation, ingestion, and operations with side effects.
- `PUT`: full replacement.
- `PATCH`: partial update.
- `DELETE`: deletion, only when explicitly required.

### Request And Response Schemas

Current schemas live in `app/models/request.py` and `app/models/response.py` using Pydantic v2 `BaseModel`.

Rules:

- Use Pydantic v2 APIs.
- Use `field_validator` instead of Pydantic v1 validators.
- Use `model_validate()` for validation from dictionaries.
- Prefer `model_config = ConfigDict(...)` if model configuration is needed.
- Do not use Pydantic v1 `class Config`.

### Error Handling

Current patterns:

- Request validation errors are normalized to HTTP 400 in `app/main.py`.
- Service-specific Groq failures raise `GroqServiceError` and are converted to HTTP 400 in `app/routes/job.py`.
- Unexpected failures are logged with `logger.exception(...)` and returned as HTTP 500.
- API-facing error payload shape is `{ "detail": "message" }`.

Use `HTTPException` only at the route boundary. Services should raise domain/service exceptions, not FastAPI exceptions.

### Authentication

Authentication is not implemented.

If authentication is added, use the smallest mechanism that satisfies the product requirement:

- Internal/simple API use: API key header, for example `X-API-Key`.
- User-level sessions or authorization: JWT/OAuth2.

Authentication checks should be FastAPI dependencies in `app/core/security.py` or a similarly named module. Do not inline API key checks into every route.

## 5. AI / Agent Architecture

### Current Pipeline

The current AI pipeline is a single service-based LLM call:

```text
HTTP POST /generate-job-description
→ JobDescriptionRequest validation
→ GroqService.generate_job_description(job_title)
→ Groq chat completion with JSON response_format
→ JSON parse
→ GeneratedJobDescription.model_validate(...)
→ HTTP JSON response
```

There is no multi-agent system, tool-calling loop, memory layer, vector store, or RAG pipeline in the current code.

### Agent Initialization And Invocation

No agent framework is currently used.

The route module creates one service instance:

```python
groq_service = GroqService()
```

`GroqService` lazily initializes the Groq SDK client in `_get_client()` when the first request needs it. This avoids creating a provider client before configuration is required.

### Tool Definitions And Registration

No tools/functions are currently registered with an LLM provider.

If tool-calling is added:

- Put tool definitions under `app/tools/`.
- Keep each tool small and typed.
- Validate tool inputs with Pydantic models.
- Register tools in the service or agent module that invokes the LLM.
- Add tests for every new tool.

### Memory And Conversation History

No conversation history is stored.

The current endpoint is stateless: every request contains only `job_title`, and every generation starts fresh.

If memory is added:

- Store memory through a service layer.
- Define retention and deletion behavior before storing user content.
- Do not store provider API keys, secrets, or raw authorization headers.

### Vector Store Loading, Updates, And Queries

Vector store functionality is not implemented.

If RAG is added, use this path:

```text
route
→ retrieval/generation service
→ embedding provider
→ vector store service
→ prompt builder
→ LLM provider service
→ response schema validation
```

Rules:

- Upsert/query/delete operations must go through a service module.
- Routes must not instantiate vector DB clients.
- Embedding model name and vector DB connection settings must come from settings, not hardcoded strings.
- Return typed Pydantic models from the retrieval service.

### Prompt Structure

Current prompt location:

- `app/services/groq_service.py`
- Constant: `PROMPT_TEMPLATE`

Current prompt output contract:

```json
{
  "job_summary": "",
  "responsibilities": [],
  "required_skills": [],
  "preferred_qualifications": []
}
```

Prompt rules:

- Keep prompts deterministic enough to satisfy response schema validation.
- Preserve `response_format={"type": "json_object"}` when using Groq JSON output.
- If prompts become long or reused, move them to `app/prompts/*.txt` and load them from the service layer.
- Prompt changes must be tested with at least one endpoint/service check.

### LLM Provider Selection And API Keys

Current provider selection is fixed to Groq through `GroqService` and `settings.groq_model`.

Current configuration keys:

- `GROQ_API_KEY`
- `GROQ_MODEL`

Rules:

- Never hardcode provider API keys.
- Read API keys from environment-backed settings.
- If multiple providers are added, route selection must come from settings or explicit request parameters validated by schemas.
- When unsure which LLM to call, use the provider already configured in settings.

## 6. Coding Conventions & Style Rules

### Python And FastAPI

- Use `async def` for every FastAPI route handler.
- Keep route handlers thin; call a service for business logic.
- Do not mix sync and async code in the same execution path unless the sync call is isolated with `run_in_threadpool()`.
- The current Groq SDK call is synchronous and correctly isolated with `fastapi.concurrency.run_in_threadpool`.
- Use FastAPI dependency injection with `Depends()` when adding shared dependencies such as auth, settings, database sessions, or service factories.

### Typing

- Type hints are mandatory on all functions and class attributes.
- Use built-in generics such as `dict[str, str]` and `list[str]`.
- Avoid `Any` except at unavoidable external boundaries such as parsed provider JSON.
- Public functions should declare return types.

### Pydantic V2

- Use Pydantic v2 style only.
- Use `field_validator` for field validation.
- Use `model_validate()` for validating parsed dictionaries.
- Use `model_config = ConfigDict(...)` when configuration is needed.
- Do not add `class Config`.

### Configuration And Secrets

- Never hardcode API keys.
- Current config uses `python-dotenv`, `os.getenv()`, and a `Settings` model in `app/core/config.py`.
- Prefer a cached settings factory if configuration grows.
- If migrating to `pydantic-settings`, add `pydantic-settings` to dependencies in the same change.

### Logging

- Use Python `logging`; `structlog` is not installed.
- Do not use `print()` in production code.
- Use `logger.info(...)` for expected lifecycle or business events.
- Use `logger.warning(...)` for handled failures.
- Use `logger.error(...)` for provider or parsing failures that are handled.
- Use `logger.exception(...)` for unexpected exceptions where stack traces are needed.
- Do not log secrets, API keys, full authorization headers, or sensitive user data.

### Error Handling For AI Calls

- Wrap all AI provider calls in `try/except`.
- Convert provider exceptions into service-specific exceptions.
- Validate provider output with Pydantic before returning it.
- Routes should translate service exceptions into `HTTPException`.
- Unexpected route-level failures should return HTTP 500 with a generic message.

### File Responsibility

- One responsibility per file.
- Do not create God files.
- Do not add abstractions for a single implementation unless they remove real duplication.
- New files must have a module-level docstring explaining their purpose.
- Public functions and classes must have Google-style docstrings.

## 7. Environment & Configuration

### Required Environment Variables

```text
GROQ_API_KEY=your_groq_api_key_here
```

Description: API key for the Groq provider. Required for `POST /generate-job-description`. If unset, the service raises `GroqServiceError` and the API returns HTTP 400.

### Optional Environment Variables

```text
GROQ_MODEL=llama-3.3-70b-versatile
APP_NAME=AI Job Description Generator
APP_ENV=development
LOG_LEVEL=INFO
```

Descriptions:

- `GROQ_MODEL`: Groq chat model used for job description generation.
- `APP_NAME`: FastAPI title and health-check app name.
- `APP_ENV`: Environment label logged during app startup.
- `LOG_LEVEL`: Python logging level, such as `DEBUG`, `INFO`, `WARNING`, or `ERROR`.

### Current Settings Loading

Current implementation in `app/core/config.py`:

```python
import os

from dotenv import load_dotenv
from pydantic import BaseModel, Field


load_dotenv()


class Settings(BaseModel):
    app_name: str = Field(default=os.getenv("APP_NAME", "AI Job Description Generator"))
    app_env: str = Field(default=os.getenv("APP_ENV", "development"))
    log_level: str = Field(default=os.getenv("LOG_LEVEL", "INFO"))
    groq_api_key: str = Field(default=os.getenv("GROQ_API_KEY", ""))
    groq_model: str = Field(default=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"))


settings = Settings()
```

If configuration grows, prefer a cached settings factory:

```python
from functools import lru_cache


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide application settings."""
    return Settings()
```

### `.env.example` Contents

Keep `.env.example` safe to commit. It must not contain real secrets.

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
APP_NAME=AI Job Description Generator
APP_ENV=development
LOG_LEVEL=INFO
```

## 8. Running the Project

### Install Dependencies With uv

```bash
uv sync
```

### Install Dependencies With pip

```bash
pip install -r requirements.txt
```

### Configure Environment

Create `.env` from `.env.example` and set a real Groq API key:

```env
GROQ_API_KEY=your_real_groq_api_key
GROQ_MODEL=llama-3.3-70b-versatile
APP_NAME=AI Job Description Generator
APP_ENV=development
LOG_LEVEL=INFO
```

### Run The Development Server

Preferred with uv:

```bash
uv run uvicorn app.main:app --reload
```

Alternative:

```bash
uvicorn app.main:app --reload
```

### Run In Production Mode

```bash
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### API Documentation URLs

```text
Swagger UI: http://127.0.0.1:8000/docs
ReDoc:      http://127.0.0.1:8000/redoc
Health:     http://127.0.0.1:8000/health
```

### Run Tests

Tests are not currently configured.

When tests are added, the expected command should be:

```bash
pytest -v
```

Add these packages before adding tests that depend on them:

```text
pytest==X.X.X
pytest-asyncio==X.X.X
httpx==X.X.X
```

### Pre-run Setup

- No database initialization is required.
- No vector store ingestion is required.
- No local model download is required.
- A valid `GROQ_API_KEY` is required before calling the generation endpoint.

## 9. Agent Behavior Rules & Constraints

These rules are strict for any coding agent working on this repository:

- NEVER delete or overwrite existing working code without being explicitly asked.
- ALWAYS check if a function, class, route, schema, or service already exists before creating a new one.
- When adding a new route, register it in `app/main.py` immediately.
- When modifying Pydantic schemas, update all dependent route, service, README, and test code.
- Do NOT mix sync and async code in the same execution path. If a provider SDK is sync-only, wrap it with `run_in_threadpool()`.
- When in doubt about which LLM to call, use the provider already configured in settings.
- Vector store operations such as upsert, query, and delete must go through the service layer. Never call vector DB clients directly from a route.
- Every new file must have a module-level docstring explaining its purpose.
- Tests must be written for every new endpoint and every new agent tool once a test stack exists.
- If a task requires a new dependency, add it to `pyproject.toml` or `requirements.txt`, update `uv.lock` when using uv, and document it in this file.
- Do not commit `.env` or any real secret.
- Do not log secrets or raw provider responses if they may contain sensitive user data.
- Keep API error responses stable unless the user explicitly asks for a breaking change.
- Preserve the existing `/generate-job-description` endpoint unless explicitly asked to version or rename it.
- Keep prompt output compatible with `GeneratedJobDescription` unless the schema is intentionally changed.

## 10. Common Patterns & Code Snippets

### FastAPI Router With One GET And One POST Endpoint

```python
"""Document routes for creating and reading generated documents."""

import logging

from fastapi import APIRouter, HTTPException, status

from app.models.response import ErrorResponse


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/documents", tags=["Documents"])


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    responses={404: {"model": ErrorResponse, "description": "Document not found"}},
    summary="Get a generated document",
)
async def get_document(document_id: str) -> DocumentResponse:
    """Return one generated document by ID."""
    document = await document_service.get_document(document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    return document


@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorResponse, "description": "Invalid document request"}},
    summary="Create a generated document",
)
async def create_document(payload: DocumentCreateRequest) -> DocumentResponse:
    """Create and return a generated document."""
    try:
        return await document_service.create_document(payload)
    except DocumentServiceError as exc:
        logger.warning("Document creation failed: %s", exc)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
```

Register the router in `app/main.py`:

```python
from app.routes.documents import router as documents_router

app.include_router(documents_router)
```

### Pydantic V2 Request/Response Schema Pair

```python
"""Schemas for document generation requests and responses."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DocumentCreateRequest(BaseModel):
    """Request body for creating a generated document."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(..., min_length=2, max_length=120, examples=["Backend Engineer"])
    tone: str = Field(default="professional", examples=["professional"])

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        """Ensure the title contains at least one alphabetic character."""
        if not any(character.isalpha() for character in value):
            raise ValueError("title must contain alphabetic characters")

        return value


class DocumentResponse(BaseModel):
    """Generated document returned by the API."""

    id: str = Field(..., examples=["doc_123"])
    title: str = Field(..., examples=["Backend Engineer"])
    content: str = Field(..., examples=["We are seeking a Backend Engineer..."])
```

### LangChain Tool Definition

LangChain is not installed. Add and document it before using this pattern.

```python
"""LangChain tools for job-description generation agents."""

from langchain_core.tools import tool


@tool
async def normalize_job_title(job_title: str) -> str:
    """Normalize a user-provided job title for prompt input.

    Args:
        job_title: Raw job title from the user.

    Returns:
        A stripped, title-cased job title.
    """
    cleaned_title = " ".join(job_title.strip().split())
    if not cleaned_title:
        raise ValueError("job_title cannot be empty")

    return cleaned_title.title()
```

### RAG Query Function

RAG is not implemented. Use this shape only after adding an embedding provider and vector store service.

```python
"""RAG service functions for grounded generation."""

import logging

from app.models.response import GeneratedJobDescription


logger = logging.getLogger(__name__)


async def generate_grounded_job_description(job_title: str) -> GeneratedJobDescription:
    """Generate a job description using retrieved context.

    Args:
        job_title: Validated job title from the API layer.

    Returns:
        A schema-validated generated job description.
    """
    try:
        query_embedding = await embedding_service.embed_text(job_title)
        matches = await vector_store_service.query(embedding=query_embedding, limit=5)
        context = "\n\n".join(match.text for match in matches)
        prompt = rag_prompt_builder.build_job_description_prompt(job_title=job_title, context=context)
        raw_response = await llm_service.generate_json(prompt)
        payload = raw_response | {"job_title": job_title}
        return GeneratedJobDescription.model_validate(payload)
    except Exception:
        logger.exception("Grounded job description generation failed")
        raise
```

### Settings Class Using pydantic-settings

`pydantic-settings` is not currently installed. If using this snippet, add `pydantic-settings==X.X.X` to dependencies first.

```python
"""Application settings loaded from environment variables."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed application settings."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field(default="AI Job Description Generator", validation_alias="APP_NAME")
    app_env: str = Field(default="development", validation_alias="APP_ENV")
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")
    groq_api_key: str = Field(default="", validation_alias="GROQ_API_KEY")
    groq_model: str = Field(default="llama-3.3-70b-versatile", validation_alias="GROQ_MODEL")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings for the current process."""
    return Settings()
```

Use with FastAPI dependencies when needed:

```python
from typing import Annotated

from fastapi import Depends

from app.core.config import Settings, get_settings


SettingsDep = Annotated[Settings, Depends(get_settings)]
```
