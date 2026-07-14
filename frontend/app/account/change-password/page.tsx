"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

import { AppHeader } from "@/components/app-header";
import { useAuth } from "@/components/auth-provider";
import { ApiError, apiFetch } from "@/lib/api";

export default function ChangePasswordPage() {
  const { user, loading, refresh } = useAuth();
  const router = useRouter();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setMessage("");
    if (newPassword.length < 12) {
      setError("Mật khẩu mới phải có ít nhất 12 ký tự.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("Mật khẩu xác nhận không khớp.");
      return;
    }
    setSubmitting(true);
    try {
      const result = await apiFetch<{ message: string }>(
        "/auth/change-password",
        {
          method: "POST",
          body: JSON.stringify({
            current_password: currentPassword,
            new_password: newPassword,
            confirm_password: confirmPassword,
          }),
        },
      );
      setMessage(result.message);
      await refresh();
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      window.setTimeout(() => router.replace("/account"), 700);
    } catch (requestError) {
      setError(
        requestError instanceof ApiError
          ? requestError.message
          : "Không thể đổi mật khẩu.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) return <main className="center-state">Đang tải…</main>;
  return (
    <>
      {!user?.must_change_password && <AppHeader />}
      <main className="content-shell narrow-shell">
        <p className="eyebrow">Bảo mật tài khoản</p>
        <h1 className="page-title">Đổi mật khẩu</h1>
        {user?.must_change_password && (
          <p className="notice-warning">
            Đây là lần đăng nhập đầu tiên. Bạn phải đổi mật khẩu trước khi sử
            dụng hệ thống.
          </p>
        )}
        <form className="form-card form-stack" onSubmit={submit} noValidate>
          <label>
            Mật khẩu hiện tại
            <input
              type="password"
              autoComplete="current-password"
              value={currentPassword}
              onChange={(event) => setCurrentPassword(event.target.value)}
              required
            />
          </label>
          <label>
            Mật khẩu mới
            <input
              type="password"
              autoComplete="new-password"
              value={newPassword}
              onChange={(event) => setNewPassword(event.target.value)}
              minLength={12}
              required
            />
            <small>
              Ít nhất 12 ký tự, gồm chữ hoa, chữ thường, số và ký tự đặc biệt.
            </small>
          </label>
          <label>
            Xác nhận mật khẩu mới
            <input
              type="password"
              autoComplete="new-password"
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
              required
            />
          </label>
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
          <button type="submit" disabled={submitting}>
            {submitting ? "Đang lưu…" : "Lưu mật khẩu mới"}
          </button>
        </form>
      </main>
    </>
  );
}
