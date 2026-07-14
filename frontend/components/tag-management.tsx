"use client";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { AppHeader } from "./app-header";
import { useAuth } from "./auth-provider";
import { ApiError, apiFetch } from "@/lib/api";
import type { Tag, TagPage } from "@/lib/types";
const blank = {
  name: "",
  slug: "",
  description: "",
  color: "#16735B",
  is_active: true,
};
export function TagManagement() {
  const { user, loading: authLoading } = useAuth();
  const canManage = user?.roles
    .flatMap((x) => x.permissions)
    .includes("tags.manage");
  const [items, setItems] = useState<Tag[]>([]),
    [form, setForm] = useState(blank),
    [editing, setEditing] = useState<Tag | null>(null),
    [loading, setLoading] = useState(true),
    [error, setError] = useState(""),
    [message, setMessage] = useState("");
  const load = useCallback(async () => {
    setLoading(true);
    try {
      const result = await apiFetch<TagPage>(
        "/tags?page_size=100&include_deleted=true",
      );
      setItems(result.items);
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : "Không thể tải tags.",
      );
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => {
    if (!authLoading && canManage) void load();
  }, [authLoading, canManage, load]);
  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      await apiFetch(editing ? `/tags/${editing.id}` : "/tags", {
        method: editing ? "PATCH" : "POST",
        body: JSON.stringify(form),
      });
      setMessage(editing ? "Đã cập nhật tag." : "Đã tạo tag.");
      setEditing(null);
      setForm(blank);
      await load();
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : "Không thể lưu tag.",
      );
    }
  }
  async function change(item: Tag) {
    if (!item.deleted_at && !window.confirm(`Xóa tag ${item.name}?`)) return;
    try {
      await apiFetch(`/tags/${item.id}${item.deleted_at ? "/restore" : ""}`, {
        method: item.deleted_at ? "POST" : "DELETE",
      });
      setMessage(item.deleted_at ? "Đã khôi phục tag." : "Đã xóa mềm tag.");
      await load();
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : "Không thể thay đổi tag.",
      );
    }
  }
  if (authLoading)
    return <main className="center-state">Đang kiểm tra quyền…</main>;
  if (!canManage)
    return (
      <main className="center-state error-box">
        <h1>403</h1>
        <p>Bạn không có quyền quản lý tags.</p>
      </main>
    );
  return (
    <>
      <AppHeader />
      <main className="content-shell">
        <p className="eyebrow">Quản trị</p>
        <h1 className="page-title">Tags</h1>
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
        <section className="admin-grid">
          <form className="form-card form-stack" onSubmit={submit}>
            <h2>{editing ? "Chỉnh sửa tag" : "Tạo tag"}</h2>
            <label>
              Tên
              <input
                value={form.name}
                minLength={2}
                required
                onChange={(e) => setForm({ ...form, name: e.target.value })}
              />
            </label>
            <label>
              Slug
              <input
                value={form.slug}
                pattern="[a-z0-9-]*"
                onChange={(e) => setForm({ ...form, slug: e.target.value })}
              />
            </label>
            <label>
              Màu
              <input
                type="color"
                value={form.color}
                onChange={(e) => setForm({ ...form, color: e.target.value })}
              />
            </label>
            <label>
              Mô tả
              <textarea
                value={form.description}
                onChange={(e) =>
                  setForm({ ...form, description: e.target.value })
                }
              />
            </label>
            <button>Lưu tag</button>
          </form>
          <section className="list-card">
            <h2>Danh sách tags</h2>
            {loading ? (
              <div className="skeleton-list">
                <i />
                <i />
              </div>
            ) : items.length === 0 ? (
              <p className="empty-state">Chưa có tag.</p>
            ) : (
              <div className="data-list">
                {items.map((item) => (
                  <article className="data-row" key={item.id}>
                    <div>
                      <span
                        className="tag-badge"
                        style={{ backgroundColor: item.color }}
                      >
                        {item.name}
                      </span>
                      <small>
                        /{item.slug} ·{" "}
                        {item.deleted_at
                          ? "Đã xóa"
                          : item.is_active
                            ? "Hoạt động"
                            : "Ngừng hoạt động"}
                      </small>
                    </div>
                    <div className="row-actions">
                      <button
                        className="button-secondary"
                        onClick={() => {
                          setEditing(item);
                          setForm({
                            name: item.name,
                            slug: item.slug,
                            description: item.description ?? "",
                            color: item.color,
                            is_active: item.is_active,
                          });
                        }}
                      >
                        Sửa
                      </button>
                      <button
                        className={
                          item.deleted_at ? "button-secondary" : "button-danger"
                        }
                        onClick={() => void change(item)}
                      >
                        {item.deleted_at ? "Khôi phục" : "Xóa"}
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>
        </section>
      </main>
    </>
  );
}
