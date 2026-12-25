# AI Interviewer

AI Interviewer is a resume-aware mock interview platform built with FastAPI, SQLite, Groq, and a responsive HTML/CSS/JavaScript frontend.

## Features

- Candidate and target-role setup
- Text-based PDF resume upload and parsing
- Resume-aware, eight-question interview plans
- Text chat interview with provider-independent fallbacks
- Rubric-based weighted scoring and structured feedback
- Optional Beyond Presence video mode with text fallback

## Setup

1. Create a virtual environment and install dependencies:

```bash
cd ai_interviewer
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Copy the environment template:

```bash
cp .env.example .env
```

Set `GROQ_API_KEY` to a valid key. The Groq model name and database location are configurable. Text mode uses deterministic fallback questions and feedback if Groq is unavailable.

3. Start the application:

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000`.

## Environment

| Variable | Purpose |
|---|---|
| `GROQ_API_KEY` | Groq API key; kept only on the backend |
| `GROQ_MODEL` | Groq chat model |
| `BEYOND_PRESENCE_API_KEY` | Optional Beyond Presence credential |
| `DATABASE_URL` | SQLAlchemy database URL |
| `MAX_RESUME_SIZE_MB` | Maximum uploaded PDF size |
| `INTERVIEW_QUESTION_LIMIT` | Interview question limit |
| `CORS_ORIGINS` | Comma-separated frontend origins |

Never commit `.env` or real API keys.

## API

- `POST /api/sessions`
- `POST /api/sessions/{session_id}/resume`
- `GET /api/sessions/{session_id}/resume`
- `POST /api/sessions/{session_id}/interview/start`
- `POST /api/sessions/{session_id}/interview/message`
- `POST /api/sessions/{session_id}/interview/end`
- `GET /api/sessions/{session_id}/result`
- `GET /api/health`

## Beyond Presence

The provider integration is credential-gated. The repository does not assume an undocumented endpoint or SDK. Connect the Beyond Presence-approved browser SDK only after confirming account access and the current provider documentation. Provider failures preserve the session and the frontend offers text mode.

## Tests

```bash
pytest
```

## Privacy and limitations

- Resume files are processed without a public URL.
- Temporary resume text can be retained in SQLite according to the configured application retention policy.
- Camera and microphone are only used by an explicitly selected, provider-supported video workflow.
- AI scores are practice feedback, not hiring decisions.
- Scanned/image-only PDFs require OCR and are not supported by the MVP.
