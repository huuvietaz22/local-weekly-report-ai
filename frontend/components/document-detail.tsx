"use client";
import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { ApiError, apiFetch } from "@/lib/api";
import type { DocumentItem, DocumentVersion } from "@/lib/types";
import { AppHeader } from "./app-header";
import { useAuth } from "./auth-provider";
import { DocumentProcessingPanel } from "./document-processing-panel";

export function DocumentDetail({ id }: { id: string }) {
  const { user, loading: authLoading } = useAuth();
  const [item, setItem] = useState<DocumentItem | null>(null),
    [versions, setVersions] = useState<DocumentVersion[]>([]),
    [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(true),
    [error, setError] = useState(""),
    [message, setMessage] = useState("");
  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [document, list] = await Promise.all([
        apiFetch<DocumentItem>(`/documents/${id}`),
        apiFetch<DocumentVersion[]>(`/documents/${id}/versions`),
      ]);
      setItem(document);
      setVersions(list);
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : "Không thể tải tài liệu.",
      );
    } finally {
      setLoading(false);
    }
  }, [id]);
  useEffect(() => {
    if (!authLoading && user) void load();
  }, [authLoading, user, load]);
  async function addVersion(event: FormEvent) {
    event.preventDefault();
    if (!file) return setError("Hãy chọn file phiên bản mới.");
    const body = new FormData();
    body.append("file", file);
    try {
      await apiFetch(`/documents/${id}/versions`, { method: "POST", body });
      setMessage("Đã tạo phiên bản mới.");
      setFile(null);
      await load();
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : "Không thể tạo phiên bản.",
      );
    }
  }
  async function lifecycle(path: string, success: string) {
    try {
      await apiFetch(path, { method: "POST" });
      setMessage(success);
      await load();
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : "Thao tác thất bại.",
      );
    }
  }
  if (authLoading || loading)
    return <main className="center-state">Đang tải tài liệu…</main>;
  if (!item)
    return (
      <main className="center-state error-box">
        <h1>Không thể mở tài liệu</h1>
        <p>{error}</p>
      </main>
    );
  const previewable =
    item.current_version &&
    ["pdf", "png", "jpg", "jpeg", "txt"].includes(
      item.current_version.file_extension,
    );
  return (
    <>
      <AppHeader />
      <main className="content-shell">
        <div className="page-heading">
          <div>
            <p className="eyebrow">Chi tiết tài liệu</p>
            <h1 className="page-title">{item.title}</h1>
          </div>
          <Link href="/documents">Quay lại</Link>
        </div>
        {error && (
          <p role="alert" className="form-error">
            {error}
          </p>
        )}
        {message && (
          <p role="status" className="form-success">
            {message}
          </p>
        )}
        <section className="detail-grid">
          <article className="list-card">
            <h2>Thông tin chung</h2>
            <dl className="metadata-list">
              <dt>Loại</dt>
              <dd>{item.document_type.name}</dd>
              <dt>Phòng ban</dt>
              <dd>{item.department?.name ?? "Không có"}</dd>
              <dt>Dự án</dt>
              <dd>{item.project?.name ?? "Không có"}</dd>
              <dt>Người tải</dt>
              <dd>{item.uploader.full_name}</dd>
              <dt>Bảo mật</dt>
              <dd>{item.confidentiality_level}</dd>
              <dt>Trạng thái</dt>
              <dd>{item.status}</dd>
            </dl>
            <div className="button-row">
              {item.current_version && (
                <a
                  className="button-link"
                  href={`/api/backend/documents/${id}/versions/${item.current_version.id}/download`}
                >
                  Tải file
                </a>
              )}
              {previewable && item.current_version && (
                <a
                  className="button-link"
                  target="_blank"
                  href={`/api/backend/documents/${id}/versions/${item.current_version.id}/preview`}
                >
                  Xem trước
                </a>
              )}
              {item.actions.can_update && item.status !== "archived" && (
                <button
                  className="button-secondary"
                  onClick={() =>
                    void lifecycle(
                      `/documents/${id}/archive`,
                      "Đã lưu trữ tài liệu.",
                    )
                  }
                >
                  Lưu trữ
                </button>
              )}
              {item.actions.can_update && item.status === "archived" && (
                <button
                  onClick={() =>
                    void lifecycle(
                      `/documents/${id}/unarchive`,
                      "Đã bỏ lưu trữ.",
                    )
                  }
                >
                  Bỏ lưu trữ
                </button>
              )}
            </div>
          </article>
          {item.current_version && user && (
            <DocumentProcessingPanel
              documentId={id}
              versionId={item.current_version.id}
              user={user}
            />
          )}
        </section>
        <section className="list-card">
          <h2>Lịch sử phiên bản</h2>
          {versions.map((version) => (
            <div className="version-row" key={version.id}>
              <div>
                <strong>Phiên bản {version.version_number}</strong>
                <span>
                  {version.original_filename} ·{" "}
                  {(version.file_size / 1024).toFixed(1)} KB
                </span>
                <small>SHA-256: {version.sha256}</small>
              </div>
              <div className="row-actions">
                <a
                  className="button-link small-button"
                  href={`/api/backend/documents/${id}/versions/${version.id}/download`}
                >
                  Tải xuống
                </a>
                {["pdf", "png", "jpg", "jpeg", "txt"].includes(
                  version.file_extension,
                ) && (
                  <a
                    className="button-link small-button"
                    target="_blank"
                    href={`/api/backend/documents/${id}/versions/${version.id}/preview`}
                  >
                    Xem trước
                  </a>
                )}
              </div>
            </div>
          ))}
        </section>
        {item.actions.can_manage_versions && (
          <form className="form-card form-stack" onSubmit={addVersion}>
            <h2>Tạo phiên bản mới</h2>
            <input
              type="file"
              required
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            />
            <button>Tải phiên bản mới</button>
          </form>
        )}
      </main>
    </>
  );
}
