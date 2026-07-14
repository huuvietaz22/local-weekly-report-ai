"use client";

import Link from "next/link";
import { useState } from "react";

import { useAuth } from "./auth-provider";

export function AppHeader() {
  const { user, logout } = useAuth();
  const [error, setError] = useState("");
  const isAdministrator = user?.roles.some(
    (role) => role.name === "Administrator",
  );
  const permissions = new Set(user?.roles.flatMap((role) => role.permissions));

  return (
    <header className="app-header">
      <Link href="/" className="brand">
        Weekly Report AI
      </Link>
      <nav aria-label="Điều hướng chính">
        {permissions.has("departments.read") && (
          <Link href="/departments">Phòng ban</Link>
        )}
        {permissions.has("projects.read") && (
          <Link href="/projects">Dự án</Link>
        )}
        {permissions.has("tags.manage") && <Link href="/admin/tags">Tags</Link>}
        {permissions.has("documents.read") && (
          <Link href="/documents">Tài liệu</Link>
        )}
        <Link href="/account">Tài khoản</Link>
        {isAdministrator && <Link href="/admin/users">Người dùng</Link>}
        <button
          className="button-ghost"
          type="button"
          onClick={() =>
            void logout().catch(() => setError("Không thể đăng xuất."))
          }
        >
          Đăng xuất
        </button>
      </nav>
      {error && <span role="alert">{error}</span>}
    </header>
  );
}
