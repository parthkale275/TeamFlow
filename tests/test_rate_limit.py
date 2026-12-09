import fakeredis
import pytest
import redis

from teamflow import rate_limit


@pytest.fixture
def fake_redis_client(monkeypatch):
    client = fakeredis.FakeRedis(decode_responses=True)

    monkeypatch.setattr(
        rate_limit,
        "get_redis",
        lambda: client,
    )

    return client


def test_login_rate_limit_blocks_eleventh_request(
    real_auth_postgres_client,
    fake_redis_client,
):
    payload = {
        "email": "unknown@example.com",
        "password": "wrongpassword",
    }

    # First ten requests should reach the authentication service.
    for _ in range(10):
        response = real_auth_postgres_client.post(
            "/auth/login",
            json=payload,
        )
        assert response.status_code == 401

    # The eleventh request should be rate-limited.
    response = real_auth_postgres_client.post(
        "/auth/login",
        json=payload,
    )

    assert response.status_code == 429
    assert response.json()["detail"] == "Too many requests"
    assert int(response.headers["Retry-After"]) >= 1


def test_rate_limits_are_separated_by_scope(
    real_auth_postgres_client,
    fake_redis_client,
):
    login_payload = {
        "email": "unknown@example.com",
        "password": "wrongpassword",
    }

    for _ in range(10):
        response = real_auth_postgres_client.post(
            "/auth/login",
            json=login_payload,
        )
        assert response.status_code == 401

    # Login has reached its limit, but registration has its own counter.
    response = real_auth_postgres_client.post(
        "/auth/register",
        json={
            "email": "scope-test@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 201


def test_redis_connection_error_fails_open(
    real_auth_postgres_client,
    monkeypatch,
):
    class BrokenRedis:
        def pipeline(self):
            raise redis.ConnectionError("Redis unavailable")

    monkeypatch.setattr(
        rate_limit,
        "get_redis",
        lambda: BrokenRedis(),
    )

    response = real_auth_postgres_client.post(
        "/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "wrongpassword",
        },
    )

    # Authentication still runs even though Redis is unavailable.
    assert response.status_code == 401


def test_cloudflare_ip_takes_precedence_over_spoofed_xff(
    real_auth_postgres_client,
    fake_redis_client,
):
    payload = {
        "email": "unknown@example.com",
        "password": "wrongpassword",
    }

    for i in range(10):
        response = real_auth_postgres_client.post(
            "/auth/login",
            json=payload,
            headers={
                "CF-Connecting-IP": "203.0.113.10",
                "X-Forwarded-For": f"9.9.9.{i}",
            },
        )
        assert response.status_code == 401

    response = real_auth_postgres_client.post(
        "/auth/login",
        json=payload,
        headers={
            "CF-Connecting-IP": "203.0.113.10",
            "X-Forwarded-For": "8.8.8.8",
        },
    )

    assert response.status_code == 429


def test_different_cloudflare_ips_have_separate_limits(
    real_auth_postgres_client,
    fake_redis_client,
):
    payload = {
        "email": "unknown@example.com",
        "password": "wrongpassword",
    }

    for ip in ("203.0.113.10", "203.0.113.11"):
        for _ in range(10):
            response = real_auth_postgres_client.post(
                "/auth/login",
                json=payload,
                headers={"CF-Connecting-IP": ip},
            )
            assert response.status_code == 401

    for ip in ("203.0.113.10", "203.0.113.11"):
        response = real_auth_postgres_client.post(
            "/auth/login",
            json=payload,
            headers={"CF-Connecting-IP": ip},
        )
        assert response.status_code == 429


def test_missing_cloudflare_ip_ignores_xff_and_uses_socket_ip(
    real_auth_postgres_client,
    fake_redis_client,
):
    payload = {
        "email": "unknown@example.com",
        "password": "wrongpassword",
    }

    for i in range(10):
        response = real_auth_postgres_client.post(
            "/auth/login",
            json=payload,
            headers={"X-Forwarded-For": f"9.9.9.{i}"},
        )
        assert response.status_code == 401

    response = real_auth_postgres_client.post(
        "/auth/login",
        json=payload,
        headers={"X-Forwarded-For": "8.8.8.8"},
    )

    assert response.status_code == 429


def test_invalid_cloudflare_ip_falls_back_to_socket_ip(
    real_auth_postgres_client,
    fake_redis_client,
):
    payload = {
        "email": "unknown@example.com",
        "password": "wrongpassword",
    }

    for _ in range(10):
        response = real_auth_postgres_client.post(
            "/auth/login",
            json=payload,
            headers={"CF-Connecting-IP": "not-an-ip"},
        )
        assert response.status_code == 401

    response = real_auth_postgres_client.post(
        "/auth/login",
        json=payload,
        headers={"CF-Connecting-IP": "not-an-ip"},
    )

    assert response.status_code == 429


def test_get_redis_returns_none_when_not_configured(monkeypatch):
    monkeypatch.setattr(rate_limit, "_client", None)
    monkeypatch.setattr(rate_limit.settings, "REDIS_URL", None)

    assert rate_limit.get_redis() is None


def test_get_redis_creates_client_when_configured(monkeypatch):
    expected_client = object()

    monkeypatch.setattr(rate_limit, "_client", None)
    monkeypatch.setattr(
        rate_limit.settings,
        "REDIS_URL",
        "redis://localhost:6379/0",
    )
    monkeypatch.setattr(
        rate_limit.redis.Redis,
        "from_url",
        lambda url, **kwargs: expected_client,
    )

    client = rate_limit.get_redis()

    assert client is expected_client


def test_ai_rate_limit_is_shared_across_ips_for_same_user(
    real_auth_postgres_client,
    fake_redis_client,
    monkeypatch,
):
    from teamflow.config.settings import settings

    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)

    client = real_auth_postgres_client
    email = "ai-rate-limit-owner@example.com"

    client.post(
        "/auth/register",
        json={"email": email, "password": "password123"},
    )
    login = client.post(
        "/auth/login",
        json={"email": email, "password": "password123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    workspace = client.post(
        "/workspaces",
        json={"name": "Rate Limit Workspace"},
        headers=headers,
    )
    workspace_id = workspace.json()["workspace_id"]
    url = f"/workspaces/{workspace_id}/tasks/parse"

    for ip in ("203.0.113.10", "203.0.113.11"):
        for _ in range(5):
            response = client.post(
                url,
                json={"text": "Review the pull request"},
                headers={
                    **headers,
                    "CF-Connecting-IP": ip,
                },
            )
            assert response.status_code == 503

    response = client.post(
        url,
        json={"text": "Review the pull request"},
        headers={
            **headers,
            "CF-Connecting-IP": "203.0.113.12",
        },
    )

    assert response.status_code == 429


def test_ai_rate_limit_is_separate_for_different_users(
    real_auth_postgres_client,
    fake_redis_client,
    monkeypatch,
):
    from teamflow.config.settings import settings

    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)

    client = real_auth_postgres_client
    shared_ip = "203.0.113.20"

    for email in (
        "ai-rate-limit-first@example.com",
        "ai-rate-limit-second@example.com",
    ):
        client.post(
            "/auth/register",
            json={"email": email, "password": "password123"},
        )
        login = client.post(
            "/auth/login",
            json={"email": email, "password": "password123"},
        )
        headers = {
            "Authorization": f"Bearer {login.json()['access_token']}",
            "CF-Connecting-IP": shared_ip,
        }

        workspace = client.post(
            "/workspaces",
            json={"name": "Rate Limit Workspace"},
            headers=headers,
        )
        workspace_id = workspace.json()["workspace_id"]
        url = f"/workspaces/{workspace_id}/tasks/parse"

        for _ in range(10):
            response = client.post(
                url,
                json={"text": "Review the pull request"},
                headers=headers,
            )
            assert response.status_code == 503

        response = client.post(
            url,
            json={"text": "Review the pull request"},
            headers=headers,
        )
        assert response.status_code == 429
