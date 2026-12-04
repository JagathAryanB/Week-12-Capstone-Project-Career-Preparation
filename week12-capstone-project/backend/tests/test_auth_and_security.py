"""Unit and integration tests for authentication, OAuth2, JWT refresh, and security controls."""

from utils.rate_limiter import rate_limiter
from utils.security import hash_password, verify_password


def test_password_hashing_unit():
    hashed = hash_password("MySecretPass99!")
    assert hashed != "MySecretPass99!"
    assert verify_password("MySecretPass99!", hashed) is True
    assert verify_password("WrongPass!", hashed) is False
    assert verify_password("anything", "") is False


def test_register_login_refresh_and_me(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@example.com",
            "username": "alice_dev",
            "full_name": "Alice Dev",
            "password": "Password123!",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["user"]["username"] == "alice_dev"

    # Duplicate email or username returns 409
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@example.com",
            "username": "alice_dev",
            "full_name": "Alice Duplicate",
            "password": "Password123!",
        },
    )
    assert dup.status_code == 409

    # Invalid login returns 401
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"username_or_email": "alice_dev", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Valid login
    login = client.post(
        "/api/v1/auth/login",
        json={"username_or_email": "alice@example.com", "password": "Password123!"},
    )
    assert login.status_code == 200
    tokens = login.json()

    # Protected /me endpoint
    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"

    # Token refresh
    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refreshed.status_code == 200
    assert refreshed.json()["access_token"]

    # Unauthenticated request rejected
    unauth = client.get("/api/v1/auth/me")
    assert unauth.status_code == 401


def test_oauth_provider_login(client):
    resp = client.post(
        "/api/v1/auth/oauth/github",
        json={"email": "octocat@github.example.com", "full_name": "Octo Cat"},
    )
    assert resp.status_code == 200
    assert resp.json()["user"]["oauth_provider"] == "github"

    bad = client.post(
        "/api/v1/auth/oauth/unknown",
        json={"email": "octocat@github.example.com", "full_name": "Octo Cat"},
    )
    assert bad.status_code == 400


def test_security_headers_and_rate_limiting(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.headers["X-Content-Type-Options"] == "nosniff"
    assert health.headers["X-Frame-Options"] == "DENY"

    # Temporarily lower limit to verify 429 behavior
    original_limit = rate_limiter.limit_per_minute
    rate_limiter.limit_per_minute = 3
    rate_limiter.reset()
    try:
        for _ in range(3):
            assert client.get("/api/v1/auth/me").status_code == 401
        blocked = client.get("/api/v1/auth/me")
        assert blocked.status_code == 429
    finally:
        rate_limiter.limit_per_minute = original_limit
        rate_limiter.reset()

