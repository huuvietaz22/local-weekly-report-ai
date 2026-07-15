"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiError, apiFetch } from "@/lib/api";
import type {
  ChunkPage,
  ContentRevision,
  ContentSearchPage,
  DocumentChunk,
  ProcessingStatus,
  User,
} from "@/lib/types";

const terminal = new Set(["completed", "failed", "cancelled"]);

export function DocumentProcessingPanel({
  documentId,
  versionId,
  user,
}: {
  documentId: string;
  versionId: string;
  user: User;
}) {
  const permissions = new Set(user.roles.flatMap((role) => role.permissions));
  const canRun = permissions.has("document_processing.run");
  const canEdit = permissions.has("document_content.update");
  const [status, setStatus] = useState<ProcessingStatus | null>(null);
  const [chunks, setChunks] = useState<ChunkPage | null>(null);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState<ContentSearchPage | null>(null);
  const [editing, setEditing] = useState<DocumentChunk | null>(null);
  const [content, setContent] = useState("");
  const [revisions, setRevisions] = useState<ContentRevision[]>([]);
  const [pollKey, setPollKey] = useState(0);

  const loadStatus = useCallback(async () => {
    const value = await apiFetch<ProcessingStatus>(
      `/documents/${documentId}/versions/${versionId}/processing-status`,
    );
    setStatus(value);
    return value;
  }, [documentId, versionId]);
  const loadChunks = useCallback(async () => {
    try {
      setChunks(
        await apiFetch<ChunkPage>(
          `/documents/${documentId}/versions/${versionId}/chunks?page=1&page_size=50`,
        ),
      );
    } catch (cause) {
      if (!(cause instanceof ApiError) || cause.status !== 404) throw cause;
    }
  }, [documentId, versionId]);

  useEffect(() => {
    let active = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const poll = async () => {
      try {
        const value = await loadStatus();
        if (!active) return;
        if (value.latest_job && !terminal.has(value.latest_job.status))
          timer = setTimeout(poll, 3000);
        else await loadChunks();
      } catch (cause) {
        if (active)
          setError(
            cause instanceof ApiError
              ? cause.message
              : "Không thể tải trạng thái xử lý.",
          );
      }
    };
    void poll();
    return () => {
      active = false;
      if (timer) clearTimeout(timer);
    };
  }, [loadChunks, loadStatus, pollKey]);

  async function run(reprocess: boolean) {
    setError("");
    await apiFetch(
      `/documents/${documentId}/versions/${versionId}/${reprocess ? "reprocess" : "process"}`,
      {
        method: "POST",
      },
    );
    setPollKey((value) => value + 1);
  }
  async function find() {
    if (!query.trim()) return setSearch(null);
    setSearch(
      await apiFetch<ContentSearchPage>(
        `/documents/${documentId}/versions/${versionId}/content/search?q=${encodeURIComponent(query)}`,
      ),
    );
  }
  async function openEdit(chunk: DocumentChunk) {
    setEditing(chunk);
    setContent(chunk.content);
    setRevisions(
      await apiFetch<ContentRevision[]>(
        `/documents/${documentId}/versions/${versionId}/chunks/${chunk.id}/revisions`,
      ),
    );
  }
  async function save() {
    if (!editing || !content.trim()) return;
    await apiFetch(
      `/documents/${documentId}/versions/${versionId}/chunks/${editing.id}`,
      {
        method: "PATCH",
        body: JSON.stringify({
          content,
          expected_revision: editing.revision_count,
          revision_reason: "Chỉnh sửa từ giao diện",
        }),
      },
    );
    setEditing(null);
    await loadChunks();
  }

  const job = status?.latest_job;
  return (
    <section className="list-card">
      <h2>Trạng thái và nội dung trích xuất</h2>
      {error && (
        <p role="alert" className="form-error">
          {error}
        </p>
      )}
      {!status && <p className="empty-state">Đang tải trạng thái…</p>}
      {status && (
        <div className="form-stack">
          <p>
            <strong>{status.processing_status}</strong>
            {job ? ` · ${job.current_step}` : " · Chưa có tác vụ"}
          </p>
          {job && (
            <>
              <progress max={100} value={job.progress} />
              <small>
                {job.progress}% · lần thử {job.attempt_count}/{job.max_attempts}
              </small>
            </>
          )}
          {job?.error_message && (
            <p className="form-error">
              {job.error_code}: {job.error_message}
            </p>
          )}
          {canRun && (
            <div className="button-row">
              <button onClick={() => void run(false)}>Xử lý</button>
              <button
                className="button-secondary"
                onClick={() => void run(true)}
              >
                Xử lý lại
              </button>
            </div>
          )}
        </div>
      )}
      {chunks && (
        <>
          <div className="button-row">
            <input
              aria-label="Tìm trong nội dung"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Tìm trong nội dung"
            />
            <button onClick={() => void find()}>Tìm</button>
          </div>
          {search && <p>{search.meta.total} kết quả</p>}
          {(search?.items ?? chunks.items).map((entry) => {
            const chunk =
              "chunk_index" in entry
                ? entry
                : chunks.items.find((item) => item.id === entry.chunk_id);
            return (
              <article
                className="version-row"
                key={"id" in entry ? entry.id : entry.chunk_id}
              >
                <div>
                  <strong>
                    {entry.page_number
                      ? `Trang ${entry.page_number}`
                      : entry.slide_number
                        ? `Slide ${entry.slide_number}`
                        : entry.sheet_name
                          ? `Sheet ${entry.sheet_name}`
                          : entry.source_type}
                  </strong>
                  <p>{entry.content}</p>
                  {"is_revised" in entry && entry.is_revised && (
                    <small>
                      Đã chỉnh sửa · {entry.revision_count} phiên bản
                    </small>
                  )}
                </div>
                {canEdit && chunk && (
                  <button
                    className="small-button"
                    onClick={() => void openEdit(chunk)}
                  >
                    Chỉnh sửa
                  </button>
                )}
              </article>
            );
          })}
        </>
      )}
      {editing && (
        <div className="form-card form-stack">
          <h3>Chỉnh sửa nội dung</h3>
          <textarea
            rows={8}
            value={content}
            onChange={(event) => setContent(event.target.value)}
          />
          <p>{revisions.length} bản trong lịch sử</p>
          <div className="button-row">
            <button onClick={() => void save()}>Lưu revision</button>
            <button
              className="button-secondary"
              onClick={() => setEditing(null)}
            >
              Hủy
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
