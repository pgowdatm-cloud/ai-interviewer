from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import sessions, resume, interview, results, auth
from app.core.config import get_settings
from app.database.connection import Base, engine, get_db
from app.models.user import User
from sqlalchemy.orm import Session


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Interviewer",
    description="Resume-aware text and video mock interview platform",
    version="1.0.0",
)

settings = get_settings()
origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sessions.router)
app.include_router(resume.router)
app.include_router(interview.router)
app.include_router(results.router)
app.include_router(auth.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "groq_configured": bool(settings.groq_api_key)}


frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(frontend_dir / "landing.html")


@app.get("/dashboard", include_in_schema=False)
def dashboard(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("ai_auth")
    authenticated = bool(token and db.query(User).filter_by(session_token=token).first())
    if not authenticated and not request.cookies.get("ai_demo"):
        return RedirectResponse(url="/login", status_code=302)
    return FileResponse(frontend_dir / "index.html")


@app.get("/login", include_in_schema=False)
def login_page():
    return FileResponse(frontend_dir / "login.html")


@app.get("/signup", include_in_schema=False)
def signup_page():
    return FileResponse(frontend_dir / "signup.html")
