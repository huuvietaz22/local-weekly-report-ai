"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { ApiError, apiFetch } from "@/lib/api";
import { validateDocumentFiles } from "@/lib/document-validation";
import type {
  DepartmentPage,
  DocumentItem,
  DocumentPage,
  DocumentType,
  ProjectPage,
} from "@/lib/types";
import { AppHeader } from "./app-header";
import { useAuth } from "./auth-provider";

const formatSize = (size: number) =>
  size < 1024 * 1024
    ? `${Math.ceil(size / 1024)} KB`
    : `${(size / 1024 / 1024).toFixed(1)} MB`;

export function DocumentManagement() {
  const { user, loading: authLoading } = useAuth();
  const permissions = new Set(user?.roles.flatMap((role) => role.permissions));
  const canRead = permissions.has("documents.read");
  const canUpload = permissions.has("documents.upload");
  const isAdmin = user?.roles.some((role) => role.name === "Administrator");
  const [items, setItems] = useState<DocumentItem[]>([]);
  const [types, setTypes] = useState<DocumentType[]>([]);
  const [departments, setDepartments] = useState<DepartmentPage | null>(null);
  const [projects, setProjects] = useState<ProjectPage | null>(null);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [confidentiality, setConfidentiality] = useState("");
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const query = new URLSearchParams({
        page: String(page),
        page_size: "20",
      });
      if (search) query.set("search", search);
      if (status) query.set("status", status);
      if (confidentiality) query.set("confidentiality_level", confidentiality);
      if (isAdmin) query.set("include_deleted", "true");
      const [documents, documentTypes, deps, projs] = await Promise.all([
        apiFetch<DocumentPage>(`/documents?${query}`),
        apiFetch<DocumentType[]>("/document-types"),
        apiFetch<DepartmentPage>("/departments?page_size=100&active_only=true"),
        apiFetch<ProjectPage>("/projects?page_size=100"),
      ]);
      setItems(documents.items);
      setPages(documents.meta.pages);
      setTypes(documentTypes);
      setDepartments(deps);
      setProjects(projs);
    } catch (cause) {
      setError(
        cause instanceof ApiError
          ? cause.message
          : "Không thể tải danh sách tài liệu.",
      );
    } finally {
      setLoading(false);
    }
  }, [confidentiality, isAdmin, page, search, status]);

  useEffect(() => {
    if (!authLoading && canRead) void load();
  }, [authLoading, canRead, load]);

  async function action(
    path: string,
    method: "DELETE" | "POST",
    success: string,
  ) {
    setError("");
    try {
      await apiFetch(path, { method });
      setMessage(success);
      await load();
    } catch (cause) {
      setError(
        cause instanceof ApiError
          ? cause.message
          : "Thao tác không thành công.",
      );
    }
  }

  if (authLoading)
    return <main className="center-state">Đang kiểm tra quyền…</main>;
  if (!canRead)
    return (
      <main className="center-state error-box">
        <h1>403</h1>
        <p>Bạn không có quyền xem tài liệu.</p>
      </main>
    );
  return (
    <>
      <AppHeader />
      <main className="content-shell">
        <div className="page-heading">
          <div>
            <p className="eyebrow">Kho dữ liệu nội bộ</p>
            <h1 className="page-title">Tài liệu</h1>
          </div>
          {canUpload && (
            <Link className="button-link" href="/documents/upload">
              Tải tài liệu lên
            </Link>
          )}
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
        <section className="list-card">
          <div className="toolbar">
            <input
              aria-label="Tìm tài liệu"
              placeholder="Tên tài liệu hoặc tên file"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
            <select value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="">Mọi trạng thái</option>
              <option value="uploaded">Đã tải lên</option>
              <option value="archived">Đã lưu trữ</option>
              <option value="processing_failed">Xử lý lỗi</option>
            </select>
            <select
              value={confidentiality}
              onChange={(e) => setConfidentiality(e.target.value)}
            >
              <option value="">Mọi mức bảo mật</option>
              <option value="public">Công khai</option>
              <option value="internal">Nội bộ</option>
              <option value="confidential">Mật</option>
              <option value="restricted">Hạn chế</option>
            </select>
          </div>
          {loading ? (
            <div className="skeleton-list">
              <i />
              <i />
              <i />
            </div>
          ) : items.length === 0 ? (
            <p className="empty-state">Chưa có tài liệu phù hợp.</p>
          ) : (
            <div className="project-table">
              {items.map((item) => (
                <article className="project-row" key={item.id}>
                  <div>
                    <strong>{item.title}</strong>
                    <span>
                      {item.current_version?.original_filename ??
                        "Chưa có file"}{" "}
                      · {item.document_type.name}
                    </span>
                    <small>
                      {item.department?.name ?? "Không có phòng ban"} ·{" "}
                      {item.project?.name ?? "Không có dự án"}
                    </small>
                    <div>
                      {item.tags.map((tag) => (
                        <span
                          className="tag-badge"
                          style={{ backgroundColor: tag.color }}
                          key={tag.id}
                        >
                          {tag.name}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div>
                    <span>
                      {item.confidentiality_level} · {item.status}
                    </span>
                    <small>
                      {item.current_version
                        ? formatSize(item.current_version.file_size)
                        : "0 KB"}{" "}
                      · {item.version_count} phiên bản ·{" "}
                      {new Date(item.created_at).toLocaleDateString("vi-VN")}
                    </small>
                  </div>
                  <div className="row-actions">
                    <Link
                      className="button-link small-button"
                      href={`/documents/${item.id}`}
                    >
                      Chi tiết
                    </Link>
                    {item.actions.can_download && item.current_version && (
                      <a
                        className="button-link small-button"
                        href={`/api/backend/documents/${item.id}/versions/${item.current_version.id}/download`}
                      >
                        Tải xuống
                      </a>
                    )}
                    {item.actions.can_delete && !item.deleted_at && (
                      <button
                        className="button-danger"
                        onClick={() =>
                          window.confirm("Chuyển tài liệu vào thùng rác?") &&
                          void action(
                            `/documents/${item.id}`,
                            "DELETE",
                            "Đã chuyển tài liệu vào thùng rác.",
                          )
                        }
                      >
                        Xóa
                      </button>
                    )}
                    {item.actions.can_restore && item.deleted_at && (
                      <button
                        onClick={() =>
                          void action(
                            `/documents/${item.id}/restore`,
                            "POST",
                            "Đã khôi phục tài liệu.",
                          )
                        }
                      >
                        Khôi phục
                      </button>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}
          <div className="button-row">
            <button
              className="button-secondary"
              disabled={page <= 1}
              onClick={() => setPage(page - 1)}
            >
              Trang trước
            </button>
            <span>
              Trang {page}/{Math.max(pages, 1)}
            </span>
            <button
              className="button-secondary"
              disabled={page >= pages}
              onClick={() => setPage(page + 1)}
            >
              Trang sau
            </button>
          </div>
        </section>
        <span hidden>
          {types.length +
            (departments?.items.length ?? 0) +
            (projects?.items.length ?? 0)}
        </span>
      </main>
    </>
  );
}

export function DocumentUpload() {
  const { user, loading } = useAuth();
  const permissions = new Set(user?.roles.flatMap((role) => role.permissions));
  const canUpload = permissions.has("documents.upload");
  const [files, setFiles] = useState<File[]>([]);
  const [types, setTypes] = useState<DocumentType[]>([]);
  const [departments, setDepartments] = useState<DepartmentPage | null>(null);
  const [projects, setProjects] = useState<ProjectPage | null>(null);
  const [title, setTitle] = useState("");
  const [typeId, setTypeId] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [projectId, setProjectId] = useState("");
  const [level, setLevel] = useState("internal");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [results, setResults] = useState<
    { filename: string; success: boolean; error?: { message: string } }[]
  >([]);
  useEffect(() => {
    if (!loading && canUpload)
      void Promise.all([
        apiFetch<DocumentType[]>("/document-types"),
        apiFetch<DepartmentPage>("/departments?page_size=100&active_only=true"),
        apiFetch<ProjectPage>("/projects?page_size=100"),
      ])
        .then(([t, d, p]) => {
          setTypes(t);
          setDepartments(d);
          setProjects(p);
        })
        .catch(() => setError("Không thể tải dữ liệu biểu mẫu."));
  }, [canUpload, loading]);
  function choose(selected: File[]) {
    const validationError = validateDocumentFiles(selected);
    if (validationError) {
      setError(validationError);
      return;
    }
    setError("");
    setFiles(selected);
  }
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!files.length || !title || !typeId) {
      setError("Tên tài liệu, loại tài liệu và ít nhất một file là bắt buộc.");
      return;
    }
    setSubmitting(true);
    setResults([]);
    setError("");
    const body = new FormData();
    files.forEach((file) => body.append("files", file));
    body.append("title", title);
    body.append("document_type_id", typeId);
    if (departmentId) body.append("department_id", departmentId);
    if (projectId) body.append("project_id", projectId);
    body.append("confidentiality_level", level);
    try {
      const response = await apiFetch<{
        results: {
          filename: string;
          success: boolean;
          error?: { message: string };
        }[];
      }>("/documents/upload-multiple", { method: "POST", body });
      setResults(response.results);
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : "Không thể tải file.",
      );
    } finally {
      setSubmitting(false);
    }
  }
  if (loading)
    return <main className="center-state">Đang kiểm tra quyền…</main>;
  if (!canUpload)
    return (
      <main className="center-state error-box">
        <h1>403</h1>
        <p>Bạn không có quyền upload tài liệu.</p>
      </main>
    );
  return (
    <>
      <AppHeader />
      <main className="content-shell">
        <div className="page-heading">
          <div>
            <p className="eyebrow">Tài liệu</p>
            <h1 className="page-title">Tải tài liệu lên</h1>
          </div>
          <Link href="/documents">Quay lại</Link>
        </div>
        {error && (
          <p role="alert" className="form-error">
            {error}
          </p>
        )}
        <form className="form-card form-stack" onSubmit={submit}>
          <label
            className="drop-zone"
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              choose(Array.from(e.dataTransfer.files));
            }}
          >
            Kéo thả file vào đây hoặc chọn file
            <input
              type="file"
              multiple
              accept=".pdf,.docx,.xlsx,.pptx,.txt,.md,.csv,.png,.jpg,.jpeg"
              onChange={(e) => choose(Array.from(e.target.files ?? []))}
            />
          </label>
          <div className="selected-files">
            {files.length === 0 ? (
              <p className="empty-state">Chưa chọn file.</p>
            ) : (
              files.map((file) => (
                <div key={`${file.name}-${file.size}`}>
                  <span>
                    {file.name} · {formatSize(file.size)}
                  </span>
                  <button
                    type="button"
                    className="button-secondary"
                    onClick={() =>
                      setFiles(files.filter((item) => item !== file))
                    }
                  >
                    Loại
                  </button>
                </div>
              ))
            )}
          </div>
          <div className="form-grid">
            <label>
              Tên tài liệu
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
              />
            </label>
            <label>
              Loại tài liệu
              <select
                value={typeId}
                onChange={(e) => setTypeId(e.target.value)}
                required
              >
                <option value="">Chọn loại</option>
                {types.map((type) => (
                  <option key={type.id} value={type.id}>
                    {type.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Phòng ban
              <select
                value={departmentId}
                onChange={(e) => setDepartmentId(e.target.value)}
              >
                <option value="">Không chọn</option>
                {departments?.items.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Dự án
              <select
                value={projectId}
                onChange={(e) => {
                  setProjectId(e.target.value);
                  const project = projects?.items.find(
                    (item) => item.id === e.target.value,
                  );
                  if (project) setDepartmentId(project.department_id);
                }}
              >
                <option value="">Không chọn</option>
                {projects?.items.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Mức độ bảo mật
              <select value={level} onChange={(e) => setLevel(e.target.value)}>
                <option value="public">Công khai</option>
                <option value="internal">Nội bộ</option>
                <option value="confidential">Mật</option>
                <option value="restricted">Hạn chế</option>
              </select>
            </label>
          </div>
          <button disabled={submitting}>
            {submitting ? "Đang tải file thật…" : "Tải lên"}
          </button>
        </form>
        {results.length > 0 && (
          <section className="list-card">
            <h2>Kết quả</h2>
            {results.map((result, index) => (
              <p
                className={result.success ? "form-success" : "form-error"}
                key={`${result.filename}-${index}`}
              >
                {result.filename}:{" "}
                {result.success
                  ? "Thành công"
                  : (result.error?.message ?? "Thất bại")}
              </p>
            ))}
          </section>
        )}
      </main>
    </>
  );
}
