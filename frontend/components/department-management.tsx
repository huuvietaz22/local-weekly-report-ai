"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { ApiError, apiFetch } from "@/lib/api";
import type {
  Department,
  DepartmentNode,
  DepartmentPage,
  User,
  UsersPage,
} from "@/lib/types";
import { AppHeader } from "./app-header";
import { useAuth } from "./auth-provider";

const blank = {
  code: "",
  name: "",
  description: "",
  parent_id: "",
  manager_id: "",
  email: "",
  phone: "",
  address: "",
  is_active: true,
};

function Tree({ nodes }: { nodes: DepartmentNode[] }) {
  if (!nodes.length)
    return <p className="empty-state">Chưa có cây phòng ban.</p>;
  return (
    <ul className="tree-list">
      {nodes.map((node) => (
        <li key={node.id}>
          <Link href={`/departments/${node.id}`}>
            {node.code} — {node.name}
          </Link>
          {node.children.length > 0 && <Tree nodes={node.children} />}
        </li>
      ))}
    </ul>
  );
}

export function DepartmentManagement() {
  const { user, loading: authLoading } = useAuth();
  const permissions = new Set(user?.roles.flatMap((role) => role.permissions));
  const canManage = permissions.has("departments.create");
  const canRead = permissions.has("departments.read");
  const [items, setItems] = useState<Department[]>([]);
  const [tree, setTree] = useState<DepartmentNode[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [form, setForm] = useState(blank);
  const [editing, setEditing] = useState<Department | null>(null);
  const [search, setSearch] = useState("");
  const [active, setActive] = useState("");
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(0);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const query = new URLSearchParams({
        page: String(page),
        page_size: "10",
        sort_by: "name",
      });
      if (search) query.set("search", search);
      if (active) query.set("is_active", active);
      if (canManage) query.set("include_deleted", "true");
      const requests: [
        Promise<DepartmentPage>,
        Promise<DepartmentNode[]>,
        Promise<UsersPage> | null,
      ] = [
        apiFetch(`/departments?${query}`),
        apiFetch("/departments/tree"),
        canManage ? apiFetch("/users?page_size=100") : null,
      ];
      const [result, treeResult, usersResult] = await Promise.all([
        requests[0],
        requests[1],
        requests[2] ?? Promise.resolve(null),
      ]);
      setItems(result.items);
      setPages(result.meta.pages);
      setTree(treeResult);
      if (usersResult) setUsers(usersResult.items);
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : "Không thể tải phòng ban.",
      );
    } finally {
      setLoading(false);
    }
  }, [active, canManage, page, search]);
  useEffect(() => {
    if (!authLoading && canRead) void load();
  }, [authLoading, canRead, load]);

  function edit(item: Department) {
    setEditing(item);
    setForm({
      code: item.code,
      name: item.name,
      description: item.description ?? "",
      parent_id: item.parent_id ?? "",
      manager_id: item.manager_id ?? "",
      email: item.email ?? "",
      phone: item.phone ?? "",
      address: item.address ?? "",
      is_active: item.is_active,
    });
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setMessage("");
    if (form.code.trim().length < 2 || form.name.trim().length < 2) {
      setError("Mã và tên phòng ban là bắt buộc.");
      return;
    }
    if (editing && form.parent_id === editing.id) {
      setError("Không thể chọn chính phòng ban làm đơn vị cha.");
      return;
    }
    setSubmitting(true);
    try {
      const body = {
        ...form,
        parent_id: form.parent_id || null,
        manager_id: form.manager_id || null,
        email: form.email || null,
        phone: form.phone || null,
        address: form.address || null,
      };
      await apiFetch(editing ? `/departments/${editing.id}` : "/departments", {
        method: editing ? "PATCH" : "POST",
        body: JSON.stringify(editing ? { ...body, code: undefined } : body),
      });
      setMessage(editing ? "Đã cập nhật phòng ban." : "Đã tạo phòng ban.");
      setEditing(null);
      setForm(blank);
      await load();
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : "Không thể lưu phòng ban.",
      );
    } finally {
      setSubmitting(false);
    }
  }
  async function changeDeleted(item: Department) {
    if (!item.deleted_at && !window.confirm(`Xóa phòng ban ${item.name}?`))
      return;
    try {
      await apiFetch(
        `/departments/${item.id}${item.deleted_at ? "/restore" : ""}`,
        { method: item.deleted_at ? "POST" : "DELETE" },
      );
      setMessage(
        item.deleted_at
          ? "Đã khôi phục phòng ban."
          : "Đã chuyển phòng ban vào thùng rác.",
      );
      await load();
    } catch (cause) {
      setError(
        cause instanceof ApiError
          ? cause.message
          : "Không thể thay đổi phòng ban.",
      );
    }
  }
  if (authLoading)
    return <main className="center-state">Đang kiểm tra quyền…</main>;
  if (!canRead)
    return (
      <main className="center-state error-box">
        <h1>403</h1>
        <p>Bạn không có quyền xem phòng ban.</p>
      </main>
    );
  return (
    <>
      <AppHeader />
      <main className="content-shell">
        <div className="page-heading">
          <div>
            <p className="eyebrow">Tổ chức</p>
            <h1 className="page-title">Phòng ban</h1>
          </div>
          <span>{items.length} kết quả</span>
        </div>
        {error && (
          <p className="form-error" role="alert">
            {error}
          </p>
        )}
        {message && (
          <p className="form-success" role="status">
            {message}
          </p>
        )}
        {canManage && (
          <form className="form-card form-stack" onSubmit={submit}>
            <h2>{editing ? "Chỉnh sửa phòng ban" : "Tạo phòng ban"}</h2>
            <div className="form-grid">
              <label>
                Mã
                <input
                  value={form.code}
                  disabled={Boolean(editing)}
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
                Phòng ban cha
                <select
                  value={form.parent_id}
                  onChange={(e) =>
                    setForm({ ...form, parent_id: e.target.value })
                  }
                >
                  <option value="">Không có</option>
                  {items
                    .filter((x) => x.id !== editing?.id && !x.deleted_at)
                    .map((x) => (
                      <option key={x.id} value={x.id}>
                        {x.name}
                      </option>
                    ))}
                </select>
              </label>
              <label>
                Trưởng phòng
                <select
                  value={form.manager_id}
                  onChange={(e) =>
                    setForm({ ...form, manager_id: e.target.value })
                  }
                >
                  <option value="">Chưa chọn</option>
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
                Email
                <input
                  type="email"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                />
              </label>
              <label>
                Điện thoại
                <input
                  value={form.phone}
                  pattern="[0-9+(). -]{7,30}"
                  onChange={(e) => setForm({ ...form, phone: e.target.value })}
                />
              </label>
              <label className="wide-field">
                Địa chỉ
                <input
                  value={form.address}
                  onChange={(e) =>
                    setForm({ ...form, address: e.target.value })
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
              <label className="check-label">
                <input
                  type="checkbox"
                  checked={form.is_active}
                  onChange={(e) =>
                    setForm({ ...form, is_active: e.target.checked })
                  }
                />
                Đang hoạt động
              </label>
            </div>
            <div className="button-row">
              <button disabled={submitting}>
                {submitting ? "Đang lưu…" : "Lưu phòng ban"}
              </button>
              {editing && (
                <button
                  className="button-secondary"
                  type="button"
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
        <section className="module-grid">
          <div className="list-card">
            <div className="toolbar">
              <input
                aria-label="Tìm phòng ban"
                placeholder="Tìm mã hoặc tên"
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
              />
              <select
                aria-label="Lọc trạng thái"
                value={active}
                onChange={(e) => setActive(e.target.value)}
              >
                <option value="">Mọi trạng thái</option>
                <option value="true">Hoạt động</option>
                <option value="false">Ngừng hoạt động</option>
              </select>
            </div>
            {loading ? (
              <div className="skeleton-list" aria-label="Đang tải">
                <i />
                <i />
                <i />
              </div>
            ) : items.length === 0 ? (
              <p className="empty-state">Chưa có phòng ban phù hợp.</p>
            ) : (
              <div className="data-list">
                {items.map((item) => (
                  <article className="data-row" key={item.id}>
                    <div>
                      <strong>
                        {item.code} — {item.name}
                      </strong>
                      <span>
                        {item.manager?.full_name ?? "Chưa có trưởng phòng"} ·{" "}
                        {item.project_count} dự án
                      </span>
                      <small>
                        {item.deleted_at
                          ? "Đã xóa"
                          : item.is_active
                            ? "Đang hoạt động"
                            : "Ngừng hoạt động"}
                      </small>
                    </div>
                    <div className="row-actions">
                      <Link
                        className="button-link small-button"
                        href={`/departments/${item.id}`}
                      >
                        Chi tiết
                      </Link>
                      {canManage && (
                        <>
                          <button
                            className="button-secondary"
                            onClick={() => edit(item)}
                          >
                            Sửa
                          </button>
                          <button
                            className={
                              item.deleted_at
                                ? "button-secondary"
                                : "button-danger"
                            }
                            onClick={() => void changeDeleted(item)}
                          >
                            {item.deleted_at ? "Khôi phục" : "Xóa"}
                          </button>
                        </>
                      )}
                    </div>
                  </article>
                ))}
              </div>
            )}
            <div className="pagination">
              <button disabled={page <= 1} onClick={() => setPage(page - 1)}>
                Trước
              </button>
              <span>
                Trang {page}/{Math.max(pages, 1)}
              </span>
              <button
                disabled={page >= pages}
                onClick={() => setPage(page + 1)}
              >
                Sau
              </button>
            </div>
          </div>
          <aside className="list-card">
            <h2>Cây phòng ban</h2>
            <Tree nodes={tree} />
          </aside>
        </section>
      </main>
    </>
  );
}
