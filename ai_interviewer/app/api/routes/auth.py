import base64
import hashlib
import hmac
import secrets
import re

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.user import User
from app.schemas.auth import AuthUserResponse, LoginRequest, SignupRequest


router = APIRouter(prefix="/api/auth", tags=["authentication"])


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 390000)
    return "pbkdf2_sha256${}${}".format(
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, encoded: str) -> bool:
    try:
        _, salt_text, digest_text = encoded.split("$", 2)
        salt = base64.b64decode(salt_text)
        expected = base64.b64decode(digest_text)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 390000)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def set_login_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        "ai_auth",
        token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
        path="/",
    )


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get("ai_auth")
    if not token:
        raise HTTPException(status_code=401, detail="Please log in to continue.")
    user = db.query(User).filter_by(session_token=token).first()
    if not user:
        raise HTTPException(status_code=401, detail="Please log in to continue.")
    return user


@router.post("/signup", response_model=AuthUserResponse)
def signup(payload: SignupRequest, response: Response, db: Session = Depends(get_db)):
    name = payload.name.strip()
    email = payload.email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(status_code=400, detail="Enter a valid email address.")
    if len(name) < 2:
        raise HTTPException(status_code=400, detail="Name must be at least 2 characters.")
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    token = secrets.token_urlsafe(32)
    user = User(name=name, email=email, password_hash=hash_password(payload.password), session_token=token)
    db.add(user)
    db.commit()
    db.refresh(user)
    set_login_cookie(response, token)
    return AuthUserResponse(id=user.id, name=user.name, email=user.email)


@router.post("/login", response_model=AuthUserResponse)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter_by(email=email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")

    token = secrets.token_urlsafe(32)
    user.session_token = token
    db.commit()
    set_login_cookie(response, token)
    return AuthUserResponse(id=user.id, name=user.name, email=user.email)


@router.get("/me", response_model=AuthUserResponse)
def me(user: User = Depends(get_current_user)):
    return AuthUserResponse(id=user.id, name=user.name, email=user.email)


@router.post("/logout")
def logout(response: Response, request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("ai_auth")
    if token:
        user = db.query(User).filter_by(session_token=token).first()
        if user:
            user.session_token = None
            db.commit()
    response.delete_cookie("ai_auth", path="/")
    response.delete_cookie("ai_demo", path="/")
    return {"status": "ok"}


@router.get("/demo")
def demo(response: Response):
    redirect = RedirectResponse(url="/dashboard", status_code=302)
    redirect.set_cookie(
        "ai_demo",
        "1",
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24,
        path="/",
    )
    return redirect
