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

  return (
    <header className="app-header">
      <Link href="/" className="brand">
        Weekly Report AI
      </Link>
      <nav aria-label="Điều hướng chính">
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
