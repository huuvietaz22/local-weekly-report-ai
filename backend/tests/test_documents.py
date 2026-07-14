import hashlib
from pathlib import Path

from httpx import AsyncClient, Response

from app.config import get_settings


async def login(client: AsyncClient, username: str, password: str) -> None:
    response = await client.post(
        "/api/auth/login", json={"username": username, "password": password}
    )
    assert response.status_code == 200


def csrf(client: AsyncClient) -> dict[str, str]:
    return {"X-CSRF-Token": str(client.cookies["csrf_token"])}


async def setup_refs(client: AsyncClient) -> tuple[str, str, str]:
    department = await client.post(
        "/api/departments", headers=csrf(client), json={"code": "DOC", "name": "Phòng tài liệu"}
    )
    users = (await client.get("/api/users?page_size=100")).json()["items"]
    admin_id = next(item["id"] for item in users if item["username"] == "admin")
    project = await client.post(
        "/api/projects",
        headers=csrf(client),
        json={
            "code": "DOC-P",
            "name": "Dự án tài liệu",
            "department_id": department.json()["id"],
            "owner_id": admin_id,
            "start_date": "2026-07-01",
        },
    )
    document_type = await client.post(
        "/api/document-types", headers=csrf(client), json={"code": "REPORT", "name": "Báo cáo"}
    )
    return department.json()["id"], project.json()["id"], document_type.json()["id"]


async def upload_pdf(
    client: AsyncClient, project_id: str, type_id: str, content: bytes = b"%PDF-1.7\nTest"
) -> Response:
    return await client.post(
        "/api/documents/upload",
        headers=csrf(client),
        data={
            "title": "Báo cáo tuần",
            "document_type_id": type_id,
            "project_id": project_id,
            "confidentiality_level": "internal",
        },
        files={"file": ("bao-cao.pdf", content, "application/pdf")},
    )


async def test_upload_checksum_duplicate_version_download_and_lifecycle(
    client: AsyncClient, tmp_path: Path
) -> None:
    settings = get_settings()
    old_path = settings.document_storage_path
    settings.document_storage_path = str(tmp_path)
    try:
        await login(client, "admin", "Admin123!Test")
        _, project_id, type_id = await setup_refs(client)
        content = b"%PDF-1.7\nNoi dung kiem thu"
        uploaded = await upload_pdf(client, project_id, type_id, content)
        assert uploaded.status_code == 201, uploaded.text
        body = uploaded.json()
        assert body["current_version"]["sha256"] == hashlib.sha256(content).hexdigest()
        assert "storage_path" not in uploaded.text
        duplicate = await upload_pdf(client, project_id, type_id, content)
        assert duplicate.status_code == 409
        new_content = b"%PDF-1.7\nPhien ban hai"
        version = await client.post(
            f"/api/documents/{body['id']}/versions",
            headers=csrf(client),
            files={"file": ("v2.pdf", new_content, "application/pdf")},
        )
        assert version.status_code == 201 and version.json()["version_number"] == 2
        download = await client.get(
            f"/api/documents/{body['id']}/versions/{version.json()['id']}/download"
        )
        assert download.status_code == 200 and download.content == new_content
        assert "filename*=UTF-8''v2.pdf" in download.headers["content-disposition"]
        assert (
            await client.post(f"/api/documents/{body['id']}/archive", headers=csrf(client))
        ).json()["status"] == "archived"
        assert (
            await client.post(f"/api/documents/{body['id']}/unarchive", headers=csrf(client))
        ).json()["status"] == "uploaded"
        assert (
            await client.delete(f"/api/documents/{body['id']}", headers=csrf(client))
        ).status_code == 204
        restored = await client.post(f"/api/documents/{body['id']}/restore", headers=csrf(client))
        assert restored.status_code == 200
    finally:
        settings.document_storage_path = old_path


async def test_file_validation_permissions_search_and_http_codes(
    client: AsyncClient, tmp_path: Path
) -> None:
    settings = get_settings()
    old_path = settings.document_storage_path
    settings.document_storage_path = str(tmp_path)
    try:
        assert (await client.get("/api/documents")).status_code == 401
        await login(client, "admin", "Admin123!Test")
        _, project_id, type_id = await setup_refs(client)
        empty = await client.post(
            "/api/documents/upload",
            headers=csrf(client),
            data={"title": "Rỗng", "document_type_id": type_id, "project_id": project_id},
            files={"file": ("empty.pdf", b"", "application/pdf")},
        )
        assert empty.status_code == 422
        unsupported = await client.post(
            "/api/documents/upload",
            headers=csrf(client),
            data={"title": "Exe", "document_type_id": type_id, "project_id": project_id},
            files={"file": ("bad.exe", b"MZ", "application/octet-stream")},
        )
        assert unsupported.status_code == 415
        traversal = await client.post(
            "/api/documents/upload",
            headers=csrf(client),
            data={"title": "Sai", "document_type_id": type_id, "project_id": project_id},
            files={"file": ("../bad.pdf", b"%PDF-1.7", "application/pdf")},
        )
        assert traversal.status_code == 400
        uploaded = await upload_pdf(client, project_id, type_id)
        assert uploaded.status_code == 201
        listing = await client.get("/api/documents?search=Báo&page=1&page_size=1")
        assert listing.status_code == 200 and listing.json()["meta"]["total"] == 1
        client.cookies.clear()
        await login(client, "viewer", "Viewer123!Test")
        denied = await client.post(
            "/api/documents/upload",
            headers=csrf(client),
            data={"title": "Không", "document_type_id": type_id},
            files={"file": ("x.pdf", b"%PDF-1.7", "application/pdf")},
        )
        assert denied.status_code == 403
        assert (await client.get(f"/api/documents/{uploaded.json()['id']}")).status_code == 403
    finally:
        settings.document_storage_path = old_path
