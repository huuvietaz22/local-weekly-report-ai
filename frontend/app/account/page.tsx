"use client";

import Link from "next/link";

import { AppHeader } from "@/components/app-header";
import { useAuth } from "@/components/auth-provider";

export default function AccountPage() {
  const { user, loading } = useAuth();
  if (loading) return <main className="center-state">Đang tải tài khoản…</main>;
  if (!user)
    return (
      <main className="center-state error-box">Không thể tải tài khoản.</main>
    );

  return (
    <>
      <AppHeader />
      <main className="content-shell">
        <p className="eyebrow">Hồ sơ cá nhân</p>
        <h1 className="page-title">Tài khoản của tôi</h1>
        <section className="detail-card">
          <dl className="detail-list">
            <div>
              <dt>Họ và tên</dt>
              <dd>{user.full_name}</dd>
            </div>
            <div>
              <dt>Tên đăng nhập</dt>
              <dd>{user.username}</dd>
            </div>
            <div>
              <dt>Email</dt>
              <dd>{user.email ?? "Chưa thiết lập"}</dd>
            </div>
            <div>
              <dt>Vai trò</dt>
              <dd>{user.roles.map((role) => role.name).join(", ")}</dd>
            </div>
          </dl>
          <Link className="button-link" href="/account/change-password">
            Đổi mật khẩu
          </Link>
        </section>
      </main>
    </>
  );
}
