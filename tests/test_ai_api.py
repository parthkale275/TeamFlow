from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from teamflow.api.dependencies import get_ai_task_service
from teamflow.api.main import app
from teamflow.config.settings import settings
from teamflow.repositories.user_repository import UserRepository
from teamflow.repositories.workspace_repository import WorkspaceRepository
from teamflow.services.ai_task_parser import AIServiceError
from teamflow.services.ai_task_service import AITaskService


def create_authenticated_workspace(client, email):
    client.post(
        "/auth/register",
        json={"email": email, "password": "password123"},
    )

    login = client.post(
        "/auth/login",
        json={"email": email, "password": "password123"},
    )
    assert login.status_code == 200

    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    workspace = client.post(
        "/workspaces",
        json={"name": "AI Test Workspace"},
        headers=headers,
    )
    assert workspace.status_code == 201

    return headers, workspace.json()["workspace_id"]


class FakeParser:
    def __init__(self, draft):
        self.draft = draft
        self.calls = []

    def parse(self, text, today):
        self.calls.append({"text": text, "today": today})
        return self.draft


class FailingParser:
    def parse(self, text, today):
        raise AIServiceError("AI service unavailable")


def override_ai_parser(db_session, parser):
    app.dependency_overrides[get_ai_task_service] = lambda: AITaskService(
        parser=parser,
        workspace_repository=WorkspaceRepository(db_session),
        user_repository=UserRepository(db_session),
    )


def test_parse_task_returns_structured_draft(
    real_auth_postgres_client,
    db_session,
):
    client = real_auth_postgres_client

    headers, workspace_id = create_authenticated_workspace(
        client,
        "ai-owner@example.com",
    )
    riya_registration = client.post(
        "/auth/register",
        json={
            "email": "riya@example.com",
            "password": "password123",
        },
    )
    assert riya_registration.status_code == 201
    member = client.post(
        f"/workspaces/{workspace_id}/members",
        json={"email": "riya@example.com"},
        headers=headers,
    )
    assert member.status_code == 201

    override_ai_parser(
        db_session,
        FakeParser(
            {
                "title": "Review the pull request",
                "description": "Check the implementation and tests.",
                "assignee_hint": "riya",
                "due_date": "2026-12-12",
            }
        ),
    )

    try:
        response = client.post(
            f"/workspaces/{workspace_id}/tasks/parse",
            json={"text": "Ask Riya to review the PR by Saturday"},
            headers=headers,
        )
    finally:
        app.dependency_overrides.pop(get_ai_task_service, None)

    assert response.status_code == 200
    assert response.json() == {
        "title": "Review the pull request",
        "description": "Check the implementation and tests.",
        "assignee_id": member.json()["user_id"],
        "due_date": "2026-12-12",
        "warnings": [],
    }


def test_parse_task_requires_authentication(real_auth_postgres_client):
    response = real_auth_postgres_client.post(
        "/workspaces/1/tasks/parse",
        json={"text": "Review the pull request"},
    )

    assert response.status_code == 401


def test_non_member_cannot_parse_workspace_task(
    real_auth_postgres_client,
    monkeypatch,
):
    client = real_auth_postgres_client
    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)

    _, workspace_id = create_authenticated_workspace(
        client,
        "ai-owner@example.com",
    )

    outsider_headers, _ = create_authenticated_workspace(
        client,
        "ai-outsider@example.com",
    )

    response = client.post(
        f"/workspaces/{workspace_id}/tasks/parse",
        json={"text": "Review the pull request"},
        headers=outsider_headers,
    )

    assert response.status_code == 404


def test_parse_task_rejects_text_over_500_characters(
    real_auth_postgres_client,
):
    client = real_auth_postgres_client

    headers, workspace_id = create_authenticated_workspace(
        client,
        "ai-validation@example.com",
    )

    response = client.post(
        f"/workspaces/{workspace_id}/tasks/parse",
        json={"text": "a" * 501},
        headers=headers,
    )

    assert response.status_code == 422


def test_parse_task_returns_503_when_ai_is_not_configured(
    real_auth_postgres_client,
    monkeypatch,
):
    client = real_auth_postgres_client
    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)

    headers, workspace_id = create_authenticated_workspace(
        client,
        "ai-unconfigured@example.com",
    )

    response = client.post(
        f"/workspaces/{workspace_id}/tasks/parse",
        json={"text": "Review the pull request"},
        headers=headers,
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "AI feature not configured"


def test_parse_task_returns_503_when_provider_fails(
    real_auth_postgres_client,
    db_session,
):
    client = real_auth_postgres_client

    headers, workspace_id = create_authenticated_workspace(
        client,
        "ai-failure@example.com",
    )

    override_ai_parser(db_session, FailingParser())

    try:
        response = client.post(
            f"/workspaces/{workspace_id}/tasks/parse",
            json={"text": "Review the pull request"},
            headers=headers,
        )
    finally:
        app.dependency_overrides.pop(get_ai_task_service, None)

    assert response.status_code == 503
    assert response.json()["detail"] == "AI service unavailable"


def test_invalid_date_and_unknown_assignee_return_warnings(
    real_auth_postgres_client,
    db_session,
):
    client = real_auth_postgres_client
    headers, workspace_id = create_authenticated_workspace(
        client,
        "ai-edge-owner@example.com",
    )

    override_ai_parser(
        db_session,
        FakeParser(
            {
                "title": "Review the pull request",
                "description": "Check the implementation.",
                "assignee_hint": "unknown-person",
                "due_date": "not-a-date",
            }
        ),
    )

    try:
        response = client.post(
            f"/workspaces/{workspace_id}/tasks/parse",
            json={"text": "Review the PR"},
            headers=headers,
        )
    finally:
        app.dependency_overrides.pop(get_ai_task_service, None)

    assert response.status_code == 200
    assert response.json()["assignee_id"] is None
    assert response.json()["due_date"] is None
    assert response.json()["warnings"] == [
        "Could not understand the due date",
        "Assignee could not be matched",
    ]


def test_ambiguous_assignee_returns_warning(
    real_auth_postgres_client,
    db_session,
):
    client = real_auth_postgres_client
    headers, workspace_id = create_authenticated_workspace(
        client,
        "ai-ambiguous-owner@example.com",
    )

    for email in ["riya@example.com", "riya@another.com"]:
        registration = client.post(
            "/auth/register",
            json={"email": email, "password": "password123"},
        )
        assert registration.status_code == 201

        member = client.post(
            f"/workspaces/{workspace_id}/members",
            json={"email": email},
            headers=headers,
        )
        assert member.status_code == 201

    override_ai_parser(
        db_session,
        FakeParser(
            {
                "title": "Review the pull request",
                "description": "Check the implementation.",
                "assignee_hint": "riya",
                "due_date": None,
            }
        ),
    )

    try:
        response = client.post(
            f"/workspaces/{workspace_id}/tasks/parse",
            json={"text": "Ask Riya to review the PR"},
            headers=headers,
        )
    finally:
        app.dependency_overrides.pop(get_ai_task_service, None)

    assert response.status_code == 200
    assert response.json()["assignee_id"] is None
    assert response.json()["warnings"] == ["Assignee could not be matched"]


@pytest.mark.parametrize(
    ("draft", "expected_detail"),
    [
        ([], "AI returned invalid task data"),
        ({}, "AI returned an invalid title"),
        (
            {"title": "Review the PR"},
            "AI returned an invalid description",
        ),
        (
            {"title": "", "description": "Check the implementation."},
            "AI returned invalid task data",
        ),
    ],
)
def test_malformed_ai_draft_returns_503(
    real_auth_postgres_client,
    db_session,
    draft,
    expected_detail,
):
    client = real_auth_postgres_client
    headers, workspace_id = create_authenticated_workspace(
        client,
        "ai-malformed-owner@example.com",
    )

    override_ai_parser(db_session, FakeParser(draft))

    try:
        response = client.post(
            f"/workspaces/{workspace_id}/tasks/parse",
            json={"text": "Review the PR"},
            headers=headers,
        )
    finally:
        app.dependency_overrides.pop(get_ai_task_service, None)

    assert response.status_code == 503
    assert response.json()["detail"] == expected_detail


def test_parse_task_uses_india_timezone_by_default(
    real_auth_postgres_client,
    db_session,
):
    client = real_auth_postgres_client
    headers, workspace_id = create_authenticated_workspace(
        client,
        "ai-timezone-default@example.com",
    )

    parser = FakeParser(
        {
            "title": "Review the PR",
            "description": "Check the implementation.",
            "due_date": None,
        }
    )
    override_ai_parser(db_session, parser)

    try:
        response = client.post(
            f"/workspaces/{workspace_id}/tasks/parse",
            json={"text": "Review the PR"},
            headers=headers,
        )
    finally:
        app.dependency_overrides.pop(get_ai_task_service, None)

    expected_today = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()

    assert response.status_code == 200
    assert parser.calls[0]["today"] == expected_today


def test_parse_task_respects_explicit_timezone(
    real_auth_postgres_client,
    db_session,
):
    client = real_auth_postgres_client
    headers, workspace_id = create_authenticated_workspace(
        client,
        "ai-timezone-utc@example.com",
    )

    parser = FakeParser(
        {
            "title": "Review the PR",
            "description": "Check the implementation.",
            "due_date": None,
        }
    )
    override_ai_parser(db_session, parser)

    try:
        response = client.post(
            f"/workspaces/{workspace_id}/tasks/parse",
            json={
                "text": "Review the PR",
                "timezone": "UTC",
            },
            headers=headers,
        )
    finally:
        app.dependency_overrides.pop(get_ai_task_service, None)

    expected_today = datetime.now(ZoneInfo("UTC")).date().isoformat()

    assert response.status_code == 200
    assert parser.calls[0]["today"] == expected_today


def test_parse_task_rejects_invalid_timezone(
    real_auth_postgres_client,
):
    client = real_auth_postgres_client
    headers, workspace_id = create_authenticated_workspace(
        client,
        "ai-timezone-invalid@example.com",
    )

    response = client.post(
        f"/workspaces/{workspace_id}/tasks/parse",
        json={
            "text": "Review the PR",
            "timezone": "Invalid/Timezone",
        },
        headers=headers,
    )

    assert response.status_code == 422
