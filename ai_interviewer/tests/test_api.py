from fastapi.testclient import TestClient
from uuid import uuid4

from app.database.connection import Base, engine
from app.main import app


client = TestClient(app)


def setup_module():
    Base.metadata.create_all(bind=engine)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_session_validates_blank_fields():
    response = client.post("/api/sessions", json={"candidate_name": " ", "target_role": ""})
    assert response.status_code == 422


def test_create_session():
    response = client.post(
        "/api/sessions",
        json={"candidate_name": "Asha", "target_role": "Python Developer"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "created"
    assert response.json()["session_id"]


def test_signup_login_and_wrong_password():
    email = f"auth-{uuid4()}@example.com"
    signup = client.post(
        "/api/auth/signup",
        json={"name": "Auth Test", "email": email, "password": "StrongPass123"},
    )
    assert signup.status_code == 200
    assert signup.json()["email"] == email

    wrong = client.post(
        "/api/auth/login",
        json={"email": email, "password": "WrongPassword123"},
    )
    assert wrong.status_code == 401

    correct = client.post(
        "/api/auth/login",
        json={"email": email, "password": "StrongPass123"},
    )
    assert correct.status_code == 200
