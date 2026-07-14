"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";

import { ApiError, apiFetch } from "@/lib/api";
import type { Role, User, UsersPage } from "@/lib/types";
import { AppHeader } from "./app-header";
import { useAuth } from "./auth-provider";

interface UserFormState {
  username: string;
  full_name: string;
  email: string;
  password: string;
  role_ids: string[];
}
const emptyForm: UserFormState = {
  username: "",
  full_name: "",
  email: "",
  password: "",
  role_ids: [],
};

export function UserManagement() {
  const { user: currentUser, loading: authLoading } = useAuth();
  const [users, setUsers] = useState<User[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [form, setForm] = useState<UserFormState>(emptyForm);
  const [editing, setEditing] = useState<User | null>(null);

  const isAdministrator = currentUser?.roles.some(
    (role) => role.name === "Administrator",
  );
  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [userPage, availableRoles] = await Promise.all([
        apiFetch<UsersPage>("/users?page=1&page_size=100"),
        apiFetch<Role[]>("/roles"),
      ]);
      setUsers(userPage.items);
      setRoles(availableRoles);
    } catch (requestError) {
      setError(
        requestError instanceof ApiError
          ? requestError.message
          : "Không thể tải danh sách người dùng.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!authLoading && isAdministrator) void loadData();
    else if (!authLoading) setLoading(false);
  }, [authLoading, isAdministrator, loadData]);

  function toggleRole(roleId: string) {
    setForm((value) => ({
      ...value,
      role_ids: value.role_ids.includes(roleId)
        ? value.role_ids.filter((id) => id !== roleId)
        : [...value.role_ids, roleId],
    }));
  }

  function startEdit(user: User) {
    setEditing(user);
    setForm({
      username: user.username,
      full_name: user.full_name,
      email: user.email ?? "",
      password: "",
      role_ids: user.roles.map((role) => role.id),
    });
    setError("");
    setMessage("");
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setMessage("");
    if (
      form.full_name.trim().length < 2 ||
      form.role_ids.length === 0 ||
      (!editing &&
        (form.username.trim().length < 3 || form.password.length < 12))
    ) {
      setError("Vui lòng nhập đủ thông tin và chọn ít nhất một vai trò.");
      return;
    }
    setSubmitting(true);
    try {
      if (editing) {
        await apiFetch<User>(`/users/${editing.id}`, {
          method: "PATCH",
          body: JSON.stringify({
            full_name: form.full_name,
            email: form.email || null,
            role_ids: form.role_ids,
            version: editing.version,
          }),
        });
        setMessage("Cập nhật người dùng thành công.");
      } else {
        await apiFetch<User>("/users", {
          method: "POST",
          body: JSON.stringify({ ...form, email: form.email || null }),
        });
        setMessage(
          "Tạo người dùng thành công. Người dùng phải đổi mật khẩu khi đăng nhập lần đầu.",
        );
      }
      setEditing(null);
      setForm(emptyForm);
      await loadData();
    } catch (requestError) {
      setError(
        requestError instanceof ApiError
          ? requestError.message
          : "Không thể lưu người dùng.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function toggleLock(user: User) {
    setError("");
    setMessage("");
    try {
      await apiFetch<User>(
        `/users/${user.id}/${user.is_locked ? "unlock" : "lock"}`,
        { method: "POST" },
      );
      setMessage(
        user.is_locked ? "Đã mở khóa tài khoản." : "Đã khóa tài khoản.",
      );
      await loadData();
    } catch (requestError) {
      setError(
        requestError instanceof ApiError
          ? requestError.message
          : "Không thể thay đổi trạng thái khóa.",
      );
    }
  }

  if (authLoading)
    return <main className="center-state">Đang kiểm tra quyền…</main>;
  if (!isAdministrator)
    return (
      <main className="center-state error-box">
        <div>
          <h1>403</h1>
          <p>Bạn không có quyền quản lý người dùng.</p>
        </div>
      </main>
    );

  return (
    <>
      <AppHeader />
      <main className="content-shell">
        <div className="page-heading">
          <div>
            <p className="eyebrow">Quản trị</p>
            <h1 className="page-title">Người dùng</h1>
          </div>
          <span>{users.length} tài khoản</span>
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
        <section className="admin-grid">
          <form className="form-card form-stack" onSubmit={submit}>
            <h2>{editing ? "Sửa người dùng" : "Thêm người dùng"}</h2>
            <label>
              Tên đăng nhập
              <input
                value={form.username}
                disabled={Boolean(editing)}
                onChange={(event) =>
                  setForm({ ...form, username: event.target.value })
                }
                required
              />
            </label>
            <label>
              Họ và tên
              <input
                value={form.full_name}
                onChange={(event) =>
                  setForm({ ...form, full_name: event.target.value })
                }
                required
              />
            </label>
            <label>
              Email
              <input
                type="email"
                value={form.email}
                onChange={(event) =>
                  setForm({ ...form, email: event.target.value })
                }
              />
            </label>
            {!editing && (
              <label>
                Mật khẩu ban đầu
                <input
                  type="password"
                  value={form.password}
                  minLength={12}
                  onChange={(event) =>
                    setForm({ ...form, password: event.target.value })
                  }
                  required
                />
                <small>
                  Người dùng bắt buộc đổi mật khẩu khi đăng nhập lần đầu.
                </small>
              </label>
            )}
            <fieldset>
              <legend>Vai trò</legend>
              {roles.map((role) => (
                <label className="check-label" key={role.id}>
                  <input
                    type="checkbox"
                    checked={form.role_ids.includes(role.id)}
                    onChange={() => toggleRole(role.id)}
                  />
                  {role.name}
                </label>
              ))}
            </fieldset>
            <div className="button-row">
              <button type="submit" disabled={submitting}>
                {submitting
                  ? "Đang lưu…"
                  : editing
                    ? "Lưu thay đổi"
                    : "Tạo người dùng"}
              </button>
              {editing && (
                <button
                  className="button-secondary"
                  type="button"
                  onClick={() => {
                    setEditing(null);
                    setForm(emptyForm);
                  }}
                >
                  Hủy
                </button>
              )}
            </div>
          </form>
          <section className="list-card" aria-busy={loading}>
            <h2>Danh sách tài khoản</h2>
            {loading ? (
              <p>Đang tải danh sách…</p>
            ) : users.length === 0 ? (
              <p className="empty-state">Chưa có người dùng.</p>
            ) : (
              <div className="user-list">
                {users.map((user) => (
                  <article key={user.id} className="user-row">
                    <div>
                      <strong>{user.full_name}</strong>
                      <span>
                        @{user.username} ·{" "}
                        {user.roles.map((role) => role.name).join(", ")}
                      </span>
                      <small>
                        {user.is_locked
                          ? "Đang bị khóa"
                          : user.is_active
                            ? "Đang hoạt động"
                            : "Đã vô hiệu hóa"}
                      </small>
                    </div>
                    <div className="row-actions">
                      <button
                        className="button-secondary"
                        type="button"
                        onClick={() => startEdit(user)}
                      >
                        Sửa
                      </button>
                      <button
                        className={
                          user.is_locked ? "button-secondary" : "button-danger"
                        }
                        type="button"
                        onClick={() => void toggleLock(user)}
                        disabled={user.id === currentUser?.id}
                      >
                        {user.is_locked ? "Mở khóa" : "Khóa"}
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
