"""Smoke tests for the Learning Tutor Flask app.

These tests exercise the app without requiring any LLM API keys; the agent
falls back to the keyword router in that case.
"""

from __future__ import annotations

import pytest


@pytest.fixture()
def client(monkeypatch):
    # Make sure no real LLM provider is selected for tests.
    monkeypatch.setenv("LLM_PROVIDER", "none")

    from app.api import create_app

    app = create_app()
    app.config.update(TESTING=True)
    with app.test_client() as c:
        yield c


def test_app_starts(monkeypatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "none")
    from app.api import create_app

    app = create_app()
    assert app is not None
    assert app.name


def test_health_endpoint(client) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["status"] == "healthy"
    assert payload["service"] == "learning-tutor"
    assert "timestamp" in payload
    assert "llm_enabled" in payload


def test_list_subjects(client) -> None:
    resp = client.get("/api/subjects")
    assert resp.status_code == 200
    payload = resp.get_json()
    assert "subjects" in payload
    assert isinstance(payload["subjects"], list)
    assert len(payload["subjects"]) >= 1
    first = payload["subjects"][0]
    for field in ("id", "name", "category", "description"):
        assert field in first


def test_chat_keyword_fallback(client) -> None:
    resp = client.post(
        "/api/chat",
        json={"session_id": "smoke", "message": "Learn algebra"},
    )
    assert resp.status_code == 200
    payload = resp.get_json()
    assert "response" in payload
    assert isinstance(payload["response"], str)
    assert payload["response"].strip()
    # With LLM_PROVIDER=none the agent must operate in fallback mode.
    assert payload.get("llm_enabled") is False


def test_subject_detail(client) -> None:
    resp = client.get("/api/subjects/algebra")
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["id"] == "algebra"
    assert isinstance(payload["topics"], list)
    assert len(payload["topics"]) >= 1


def test_practice_endpoint(client) -> None:
    resp = client.post(
        "/api/practice",
        json={"subject_id": "algebra", "concept_id": "alg_variables", "count": 2},
    )
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["subject_id"] == "algebra"
    assert payload["concept_id"] == "alg_variables"
    assert isinstance(payload["problems"], list)
    assert len(payload["problems"]) >= 1
    assert "question" in payload["problems"][0]


def test_check_answer_endpoint(client) -> None:
    resp = client.post(
        "/api/check-answer",
        json={
            "subject_id": "algebra",
            "concept_id": "alg_variables",
            "problem_index": 0,
            "user_answer": "2x - 3",
        },
    )
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["is_correct"] is True
    assert "feedback" in payload
