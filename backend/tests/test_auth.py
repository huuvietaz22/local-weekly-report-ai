from httpx import AsyncClient


async def login(client: AsyncClient, username: str, password: str) -> tuple[int, dict[str, object]]:
    response = await client.post(
        "/api/auth/login", json={"username": username, "password": password}
    )
    return response.status_code, response.json()


async def test_login_success_does_not_expose_secret(client: AsyncClient) -> None:
    status_code, body = await login(client, "admin", "Admin123!Test")
    assert status_code == 200
    assert body["user"]["username"] == "admin"  # type: ignore[index]
    user = body["user"]
    assert isinstance(user, dict)
    assert "password_hash" not in user
    assert "token" not in body
    assert "auth_session" in client.cookies
    assert "csrf_token" in client.cookies


async def test_login_with_wrong_password(client: AsyncClient) -> None:
    status_code, body = await login(client, "admin", "wrong-password")
    assert status_code == 401
    assert body["error"]["code"] == "INVALID_CREDENTIALS"  # type: ignore[index]


async def test_locked_account_cannot_login(client: AsyncClient) -> None:
    status_code, body = await login(client, "locked", "Locked123!Test")
    assert status_code == 423
    assert body["error"]["code"] == "ACCOUNT_LOCKED"  # type: ignore[index]


async def test_change_password_and_login_again(client: AsyncClient) -> None:
    await login(client, "editor", "Editor123!Test")
    csrf_token = client.cookies["csrf_token"]
    response = await client.post(
        "/api/auth/change-password",
        headers={"X-CSRF-Token": str(csrf_token)},
        json={
            "current_password": "Editor123!Test",
            "new_password": "Changed123!Test",
            "confirm_password": "Changed123!Test",
        },
    )
    assert response.status_code == 200
    await client.post("/api/auth/logout", headers={"X-CSRF-Token": str(csrf_token)})
    status_code, _ = await login(client, "editor", "Changed123!Test")
    assert status_code == 200


async def test_first_login_requires_password_change(client: AsyncClient) -> None:
    await login(client, "firstlogin", "Initial123!Test")
    response = await client.get("/api/users")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "PASSWORD_CHANGE_REQUIRED"
    csrf_token = client.cookies["csrf_token"]
    changed = await client.post(
        "/api/auth/change-password",
        headers={"X-CSRF-Token": str(csrf_token)},
        json={
            "current_password": "Initial123!Test",
            "new_password": "Changed123!First",
            "confirm_password": "Changed123!First",
        },
    )
    assert changed.status_code == 200
    me = await client.get("/api/auth/me")
    assert me.json()["must_change_password"] is False


async def test_administrator_can_access_user_management(client: AsyncClient) -> None:
    await login(client, "admin", "Admin123!Test")
    response = await client.get("/api/users")
    assert response.status_code == 200
    assert response.json()["total"] == 5


async def test_editor_and_viewer_cannot_manage_users(client: AsyncClient) -> None:
    for username, password in (
        ("editor", "Editor123!Test"),
        ("viewer", "Viewer123!Test"),
    ):
        client.cookies.clear()
        await login(client, username, password)
        response = await client.get("/api/users")
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "PERMISSION_DENIED"


async def test_unauthenticated_user_cannot_access_protected_api(client: AsyncClient) -> None:
    response = await client.get("/api/users")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "NOT_AUTHENTICATED"
