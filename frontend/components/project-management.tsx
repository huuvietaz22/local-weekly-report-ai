"use client";
import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { ApiError, apiFetch } from "@/lib/api";
import type {
  DepartmentPage,
  Project,
  ProjectPage,
  TagPage,
  User,
  UsersPage,
} from "@/lib/types";
import { AppHeader } from "./app-header";
import { useAuth } from "./auth-provider";
const blank = {
  code: "",
  name: "",
  description: "",
  department_id: "",
  owner_id: "",
  start_date: "",
  end_date: "",
  priority: "medium",
  status: "planned",
  progress: 0,
  tag_ids: [] as string[],
};
const statusLabels = {
  planned: "Dự kiến",
  active: "Đang thực hiện",
  on_hold: "Tạm dừng",
  completed: "Hoàn thành",
  cancelled: "Đã hủy",
};
const priorityLabels = {
  low: "Thấp",
  medium: "Trung bình",
  high: "Cao",
  urgent: "Khẩn cấp",
};
export function ProjectManagement() {
  const { user, loading: authLoading } = useAuth();
  const permissions = new Set(user?.roles.flatMap((r) => r.permissions));
  const isAdmin = user?.roles.some((r) => r.name === "Administrator");
  const canRead = permissions.has("projects.read");
  const [items, setItems] = useState<Project[]>([]),
    [departments, setDepartments] = useState<DepartmentPage | null>(null),
    [tags, setTags] = useState<TagPage | null>(null),
    [users, setUsers] = useState<User[]>([]);
  const [form, setForm] = useState(blank),
    [editing, setEditing] = useState<Project | null>(null),
    [search, setSearch] = useState(""),
    [departmentFilter, setDepartmentFilter] = useState(""),
    [statusFilter, setStatusFilter] = useState(""),
    [priorityFilter, setPriorityFilter] = useState("");
  const [loading, setLoading] = useState(true),
    [submitting, setSubmitting] = useState(false),
    [error, setError] = useState(""),
    [message, setMessage] = useState("");
  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const q = new URLSearchParams({ page_size: "50" });
      if (search) q.set("search", search);
      if (departmentFilter) q.set("department_id", departmentFilter);
      if (statusFilter) q.set("status", statusFilter);
      if (priorityFilter) q.set("priority", priorityFilter);
      if (isAdmin) q.set("include_deleted", "true");
      const [projects, deps, tagResult, userResult] = await Promise.all([
        apiFetch<ProjectPage>(`/projects?${q}`),
        apiFetch<DepartmentPage>("/departments?page_size=100&active_only=true"),
        apiFetch<TagPage>("/tags?page_size=100&is_active=true"),
        isAdmin
          ? apiFetch<UsersPage>("/users?page_size=100")
          : Promise.resolve(null),
      ]);
      setItems(projects.items);
      setDepartments(deps);
      setTags(tagResult);
      setUsers(userResult?.items ?? (user ? [user] : []));
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : "Không thể tải dự án.",
      );
    } finally {
      setLoading(false);
    }
  }, [departmentFilter, isAdmin, priorityFilter, search, statusFilter, user]);
  useEffect(() => {
    if (!authLoading && canRead) void load();
  }, [authLoading, canRead, load]);
  function edit(item: Project) {
    setEditing(item);
    setForm({
      code: item.code,
      name: item.name,
      description: item.description ?? "",
      department_id: item.department_id,
      owner_id: item.owner_id,
      start_date: item.start_date,
      end_date: item.end_date ?? "",
      priority: item.priority,
      status: item.status,
      progress: item.progress,
      tag_ids: item.tags.map((x) => x.id),
    });
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  function toggleTag(id: string) {
    setForm((v) => ({
      ...v,
      tag_ids: v.tag_ids.includes(id)
        ? v.tag_ids.filter((x) => x !== id)
        : [...v.tag_ids, id],
    }));
  }
  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setMessage("");
    if (!form.code || !form.name || !form.department_id || !form.owner_id) {
      setError("Mã, tên, phòng ban và người quản lý là bắt buộc.");
      return;
    }
    if (form.end_date && form.start_date > form.end_date) {
      setError("Ngày bắt đầu không được sau ngày kết thúc.");
      return;
    }
    if (form.progress < 0 || form.progress > 100) {
      setError("Tiến độ phải từ 0 đến 100.");
      return;
    }
    setSubmitting(true);
    try {
      const body = { ...form, end_date: form.end_date || null };
      const saved = await apiFetch<Project>(
        editing ? `/projects/${editing.id}` : "/projects",
        {
          method: editing ? "PATCH" : "POST",
          body: JSON.stringify(
            editing ? { ...body, code: undefined, tag_ids: undefined } : body,
          ),
        },
      );
      if (editing) {
        const current = new Set(saved.tags.map((x) => x.id));
        const desired = new Set(form.tag_ids);
        const add = [...desired].filter((x) => !current.has(x));
        for (const id of [...current].filter((x) => !desired.has(x)))
          await apiFetch(`/projects/${saved.id}/tags/${id}`, {
            method: "DELETE",
          });
        if (add.length)
          await apiFetch(`/projects/${saved.id}/tags`, {
            method: "POST",
            body: JSON.stringify({ tag_ids: add }),
          });
      }
      setMessage(editing ? "Đã cập nhật dự án." : "Đã tạo dự án.");
      setEditing(null);
      setForm(blank);
      await load();
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : "Không thể lưu dự án.",
      );
    } finally {
      setSubmitting(false);
    }
  }
  async function remove(item: Project) {
    if (!window.confirm(`Xóa dự án ${item.name}?`)) return;
    try {
      await apiFetch(`/projects/${item.id}`, { method: "DELETE" });
      setMessage("Đã chuyển dự án vào thùng rác.");
      await load();
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : "Không thể xóa dự án.",
      );
    }
  }
  if (authLoading)
    return <main className="center-state">Đang kiểm tra quyền…</main>;
  if (!canRead)
    return (
      <main className="center-state error-box">
        <h1>403</h1>
        <p>Bạn không có quyền xem dự án.</p>
      </main>
    );
  return (
    <>
      <AppHeader />
      <main className="content-shell">
        <div className="page-heading">
          <div>
            <p className="eyebrow">Công việc</p>
            <h1 className="page-title">Dự án</h1>
          </div>
          <span>{items.length} dự án</span>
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
        {permissions.has("projects.create") && (
          <form className="form-card form-stack" onSubmit={submit}>
            <h2>{editing ? "Chỉnh sửa dự án" : "Tạo dự án"}</h2>
            <div className="form-grid">
              <label>
                Mã
                <input
                  value={form.code}
                  disabled={!!editing}
                  onChange={(e) => setForm({ ...form, code: e.target.value })}
                  required
                />
              </label>
              <label>
                Tên
                <input
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  required
                />
              </label>
              <label>
                Phòng ban
                <select
                  value={form.department_id}
                  onChange={(e) =>
                    setForm({ ...form, department_id: e.target.value })
                  }
                  required
                >
                  <option value="">Chọn phòng ban</option>
                  {departments?.items.map((x) => (
                    <option key={x.id} value={x.id}>
                      {x.name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Người quản lý
                <select
                  value={form.owner_id}
                  onChange={(e) =>
                    setForm({ ...form, owner_id: e.target.value })
                  }
                  required
                >
                  <option value="">Chọn người quản lý</option>
                  {users
                    .filter((x) => x.is_active && !x.is_locked)
                    .map((x) => (
                      <option key={x.id} value={x.id}>
                        {x.full_name}
                      </option>
                    ))}
                </select>
              </label>
              <label>
                Ngày bắt đầu
                <input
                  type="date"
                  value={form.start_date}
                  onChange={(e) =>
                    setForm({ ...form, start_date: e.target.value })
                  }
                  required
                />
              </label>
              <label>
                Ngày kết thúc
                <input
                  type="date"
                  value={form.end_date}
                  onChange={(e) =>
                    setForm({ ...form, end_date: e.target.value })
                  }
                />
              </label>
              <label>
                Ưu tiên
                <select
                  value={form.priority}
                  onChange={(e) =>
                    setForm({ ...form, priority: e.target.value })
                  }
                >
                  {Object.entries(priorityLabels).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Trạng thái
                <select
                  value={form.status}
                  onChange={(e) => setForm({ ...form, status: e.target.value })}
                >
                  {Object.entries(statusLabels).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Tiến độ (%)
                <input
                  type="number"
                  min="0"
                  max="100"
                  value={form.progress}
                  onChange={(e) =>
                    setForm({ ...form, progress: Number(e.target.value) })
                  }
                />
              </label>
              <label className="wide-field">
                Mô tả
                <textarea
                  value={form.description}
                  onChange={(e) =>
                    setForm({ ...form, description: e.target.value })
                  }
                />
              </label>
            </div>
            <fieldset>
              <legend>Tags</legend>
              <div className="tag-picker">
                {tags?.items.map((tag) => (
                  <label className="check-label" key={tag.id}>
                    <input
                      type="checkbox"
                      checked={form.tag_ids.includes(tag.id)}
                      onChange={() => toggleTag(tag.id)}
                    />
                    <span
                      className="tag-badge"
                      style={{ backgroundColor: tag.color }}
                    >
                      {tag.name}
                    </span>
                  </label>
                ))}
              </div>
            </fieldset>
            <div className="button-row">
              <button disabled={submitting}>
                {submitting ? "Đang lưu…" : "Lưu dự án"}
              </button>
              {editing && (
                <button
                  type="button"
                  className="button-secondary"
                  onClick={() => {
                    setEditing(null);
                    setForm(blank);
                  }}
                >
                  Hủy
                </button>
              )}
            </div>
          </form>
        )}
        <section className="list-card">
          <div className="toolbar">
            <input
              aria-label="Tìm dự án"
              placeholder="Tìm mã hoặc tên"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <select
              value={departmentFilter}
              onChange={(e) => setDepartmentFilter(e.target.value)}
            >
              <option value="">Mọi phòng ban</option>
              {departments?.items.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.name}
                </option>
              ))}
            </select>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">Mọi trạng thái</option>
              {Object.entries(statusLabels).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
            <select
              value={priorityFilter}
              onChange={(e) => setPriorityFilter(e.target.value)}
            >
              <option value="">Mọi ưu tiên</option>
              {Object.entries(priorityLabels).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </div>
          {loading ? (
            <div className="skeleton-list">
              <i />
              <i />
              <i />
            </div>
          ) : items.length === 0 ? (
            <p className="empty-state">Chưa có dự án được cấp quyền.</p>
          ) : (
            <div className="project-table" role="table">
              {items.map((item) => (
                <article className="project-row" key={item.id}>
                  <div>
                    <strong>
                      {item.code} — {item.name}
                    </strong>
                    <span>
                      {item.department.name} · {item.owner.full_name}
                    </span>
                    <div className="progress">
                      <i style={{ width: `${item.progress}%` }} />
                      <small>{item.progress}%</small>
                    </div>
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
                      {priorityLabels[item.priority]} ·{" "}
                      {statusLabels[item.status]}
                    </span>
                    <small>
                      {item.start_date} → {item.end_date ?? "Chưa xác định"} ·{" "}
                      {item.member_count} thành viên
                    </small>
                  </div>
                  <div className="row-actions">
                    <Link
                      className="button-link small-button"
                      href={`/projects/${item.id}`}
                    >
                      Chi tiết
                    </Link>
                    {(isAdmin || item.owner_id === user?.id) && (
                      <button
                        className="button-secondary"
                        onClick={() => edit(item)}
                      >
                        Sửa
                      </button>
                    )}
                    {isAdmin && !item.deleted_at && (
                      <button
                        className="button-danger"
                        onClick={() => void remove(item)}
                      >
                        Xóa
                      </button>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>
      </main>
    </>
  );
}
