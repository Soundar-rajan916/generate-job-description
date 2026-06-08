# AI Job Description Generator

`AI Job Description Generator` is a FastAPI application that uses the Groq API to generate professional, ATS-friendly job descriptions from a user-provided job title.

## Features

- FastAPI REST API with Swagger UI documentation
- Async endpoint for job description generation
- Official Groq Python SDK integration
- Pydantic request and response validation
- Environment variable configuration with `.env`
- Dedicated Groq service layer
- Structured JSON output
- Logging and error handling

## Tech Stack

- Python 3.12+
- FastAPI
- Groq API
- UV package manager
- Pydantic
- Uvicorn
- Python-dotenv

## Project Structure

```text
ai-job-description-generator/
├── app/
│   ├── core/
│   │   └── config.py
│   ├── models/
│   │   ├── request.py
│   │   └── response.py
│   ├── routes/
│   │   └── job.py
│   ├── services/
│   │   └── groq_service.py
│   └── main.py
├── .env
├── .env.example
├── pyproject.toml
├── requirements.txt
├── README.md
└── uv.lock
```

## API Endpoint

### `POST /generate-job-description`

Generates a professional job description based on the submitted job title.

Request:

```json
{
  "job_title": "Software Engineer"
}
```

Response:

```json
{
  "job_title": "Software Engineer",
  "job_summary": "We are seeking a Software Engineer to design, build, and maintain reliable software solutions that support business goals and user needs. This role works closely with cross-functional teams to deliver scalable features, improve system performance, and maintain code quality. The ideal candidate brings strong problem-solving skills, technical depth, and a collaborative mindset to a fast-paced engineering environment.",
  "responsibilities": [
    "Design, build, test, and maintain software applications and backend services.",
    "Collaborate with product managers, designers, and engineers to ship new features.",
    "Review code, troubleshoot issues, and improve application performance.",
    "Write clean, maintainable, and well-documented code following engineering best practices."
  ],
  "required_skills": [
    "Strong experience with Python or another modern programming language.",
    "Knowledge of REST API design and backend development principles.",
    "Familiarity with version control systems such as Git.",
    "Understanding of debugging, testing, and software design fundamentals."
  ],
  "preferred_qualifications": [
    "Experience with cloud platforms such as AWS, Azure, or GCP.",
    "Familiarity with CI/CD pipelines and container-based deployments.",
    "Bachelor's degree in Computer Science or a related field."
  ]
}
```

## Setup

### 1. Create a virtual environment

```bash
uv venv
```

### 2. Activate the environment

Linux / macOS:

```bash
source .venv/bin/activate
```

Windows Command Prompt:

```bat
.venv\Scripts\activate.bat
```

Windows PowerShell:

```powershell
& ".venv\Scripts\Activate.ps1"
```

### 3. Install dependencies

Using `uv`:

```bash
uv sync
```

Or using `requirements.txt`:

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and set your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
APP_NAME=AI Job Description Generator
APP_ENV=development
LOG_LEVEL=INFO
```

## Run the Application

```bash
uv run uvicorn app.main:app --reload
```

Application URLs:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- Health Check: `http://127.0.0.1:8000/health`

## cURL Example

```bash
curl -X POST "http://127.0.0.1:8000/generate-job-description" \
  -H "Content-Type: application/json" \
  -d '{"job_title": "Software Engineer"}'
```

## Python Example

```python
import requests

response = requests.post(
    "http://127.0.0.1:8000/generate-job-description",
    json={"job_title": "Software Engineer"},
    timeout=30,
)

print(response.status_code)
print(response.json())
```

## Validation and Errors

- `job_title` is required
- `job_title` must be at least 2 characters long
- `job_title` must contain alphabetic characters
- Missing `GROQ_API_KEY` returns a `400` error
- Invalid model output returns a `400` error
- Unexpected server errors return a `500` error

Example error response:

```json
{
  "detail": "GROQ_API_KEY is not configured."
}
```

## Notes About Generation

- The application asks Groq to return valid JSON only
- The `job_summary` is prompted to be slightly more detailed, around 3 to 5 sentences
- The Groq SDK call is run in a threadpool so the FastAPI endpoint remains async

## Deployment

Run in production mode:

```bash
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Recommended production setup:

- Store `GROQ_API_KEY` as a secret in your deployment platform
- Put the app behind Nginx, Caddy, or a cloud load balancer
- Use `uv sync --frozen` for reproducible installs

## Files of Interest

- `app/main.py`: app entry point
- `app/routes/job.py`: API route
- `app/services/groq_service.py`: Groq integration
- `app/models/request.py`: request validation
- `app/models/response.py`: response schema
- `app/core/config.py`: environment-based settings
