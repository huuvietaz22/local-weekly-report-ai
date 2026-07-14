from typing import cast

from httpx import AsyncClient


async def login(client: AsyncClient, username: str, password: str) -> None:
    response = await client.post(
        "/api/auth/login", json={"username": username, "password": password}
    )
    assert response.status_code == 200


def headers(client: AsyncClient) -> dict[str, str]:
    return {"X-CSRF-Token": str(client.cookies["csrf_token"])}


async def create_department(
    client: AsyncClient, code: str = "IT", parent_id: str | None = None
) -> dict[str, object]:
    response = await client.post(
        "/api/departments",
        headers=headers(client),
        json={"code": code, "name": f"Phòng {code}", "parent_id": parent_id},
    )
    assert response.status_code == 201, response.text
    return cast(dict[str, object], response.json())


async def create_project(client: AsyncClient, department_id: str) -> dict[str, object]:
    users = (await client.get("/api/users?page_size=100")).json()["items"]
    admin_id = next(user["id"] for user in users if user["username"] == "admin")
    response = await client.post(
        "/api/projects",
        headers=headers(client),
        json={
            "code": "PRJ-1",
            "name": "Dự án kiểm thử",
            "department_id": department_id,
            "owner_id": admin_id,
            "start_date": "2026-07-01",
            "end_date": "2026-12-01",
            "priority": "high",
            "status": "active",
            "progress": 20,
        },
    )
    assert response.status_code == 201, response.text
    return cast(dict[str, object], response.json())


async def test_department_crud_duplicate_cycle_and_pagination(client: AsyncClient) -> None:
    await login(client, "admin", "Admin123!Test")
    parent = await create_department(client)
    child = await create_department(client, "OPS", str(parent["id"]))
    duplicate = await client.post(
        "/api/departments", headers=headers(client), json={"code": "IT", "name": "Trùng"}
    )
    assert duplicate.status_code == 409
    cycle = await client.patch(
        f"/api/departments/{parent['id']}", headers=headers(client), json={"parent_id": child["id"]}
    )
    assert cycle.status_code == 409
    page = await client.get("/api/departments?search=IT&sort_by=code&page=1&page_size=1")
    assert page.status_code == 200 and page.json()["meta"]["total"] == 1


async def test_editor_cannot_delete_department_and_viewer_can_only_read(
    client: AsyncClient,
) -> None:
    await login(client, "admin", "Admin123!Test")
    department = await create_department(client)
    for username, password in (("editor", "Editor123!Test"), ("viewer", "Viewer123!Test")):
        client.cookies.clear()
        await login(client, username, password)
        assert (await client.get("/api/departments")).status_code == 200
        assert (
            await client.delete(f"/api/departments/{department['id']}", headers=headers(client))
        ).status_code == 403
        assert (
            await client.post(
                "/api/departments", headers=headers(client), json={"code": "NO", "name": "Không"}
            )
        ).status_code == 403


async def test_project_validation_members_idor_and_permissions(client: AsyncClient) -> None:
    await login(client, "admin", "Admin123!Test")
    department = await create_department(client)
    users = (await client.get("/api/users?page_size=100")).json()["items"]
    admin_id = next(x["id"] for x in users if x["username"] == "admin")
    invalid_date = await client.post(
        "/api/projects",
        headers=headers(client),
        json={
            "code": "BAD-DATE",
            "name": "Sai ngày",
            "department_id": department["id"],
            "owner_id": admin_id,
            "start_date": "2026-08-01",
            "end_date": "2026-07-01",
            "progress": 0,
        },
    )
    assert invalid_date.status_code == 422
    invalid_progress = await client.post(
        "/api/projects",
        headers=headers(client),
        json={
            "code": "BAD-PROGRESS",
            "name": "Sai tiến độ",
            "department_id": department["id"],
            "owner_id": admin_id,
            "start_date": "2026-07-01",
            "progress": 101,
        },
    )
    assert invalid_progress.status_code == 422
    project = await create_project(client, str(department["id"]))
    editor_id = next(x["id"] for x in users if x["username"] == "editor")
    added = await client.post(
        f"/api/projects/{project['id']}/members",
        headers=headers(client),
        json={"user_id": editor_id, "project_role": "coordinator"},
    )
    assert added.status_code == 201
    duplicate = await client.post(
        f"/api/projects/{project['id']}/members",
        headers=headers(client),
        json={"user_id": editor_id, "project_role": "member"},
    )
    assert duplicate.status_code == 409
    client.cookies.clear()
    await login(client, "viewer", "Viewer123!Test")
    assert (await client.get(f"/api/projects/{project['id']}")).status_code == 403
    assert (
        await client.patch(
            f"/api/projects/{project['id']}", headers=headers(client), json={"name": "Không được"}
        )
    ).status_code == 403
    client.cookies.clear()
    await login(client, "editor", "Editor123!Test")
    assert (
        await client.patch(
            f"/api/projects/{project['id']}", headers=headers(client), json={"progress": 30}
        )
    ).status_code == 200


async def test_tags_soft_delete_restore_and_conflict(client: AsyncClient) -> None:
    await login(client, "admin", "Admin123!Test")
    created = await client.post(
        "/api/tags", headers=headers(client), json={"name": "Nội bộ", "color": "#123ABC"}
    )
    assert created.status_code == 201
    tag = created.json()
    assert tag["slug"] == "noi-bo"
    duplicate = await client.post(
        "/api/tags",
        headers=headers(client),
        json={"name": "Nội bộ", "slug": tag["slug"], "color": "#123ABC"},
    )
    assert duplicate.status_code == 409
    assert (
        await client.delete(f"/api/tags/{tag['id']}", headers=headers(client))
    ).status_code == 204
    assert (await client.get(f"/api/tags/{tag['id']}")).status_code == 404
    restored = await client.post(f"/api/tags/{tag['id']}/restore", headers=headers(client))
    assert restored.status_code == 200 and restored.json()["deleted_at"] is None


async def test_project_soft_delete_restore_and_http_codes(client: AsyncClient) -> None:
    assert (await client.get("/api/projects")).status_code == 401
    await login(client, "admin", "Admin123!Test")
    department = await create_department(client)
    project = await create_project(client, str(department["id"]))
    assert (
        await client.delete(f"/api/projects/{project['id']}", headers=headers(client))
    ).status_code == 204
    assert (await client.get(f"/api/projects/{project['id']}")).status_code == 404
    restored = await client.post(f"/api/projects/{project['id']}/restore", headers=headers(client))
    assert restored.status_code == 200
    assert (
        await client.get("/api/projects/00000000-0000-0000-0000-000000000000")
    ).status_code == 404
