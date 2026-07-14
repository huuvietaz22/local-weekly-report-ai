"use client";
import { use, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import type { Department, ProjectPage, UserSummary } from "@/lib/types";
import { AppHeader } from "@/components/app-header";
export default function DepartmentDetail({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const [item, setItem] = useState<Department | null>(null);
  const [members, setMembers] = useState<UserSummary[]>([]);
  const [projects, setProjects] = useState<ProjectPage | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    Promise.all([
      apiFetch<Department>(`/departments/${id}`),
      apiFetch<UserSummary[]>(`/departments/${id}/members`),
      apiFetch<ProjectPage>(`/departments/${id}/projects`),
    ])
      .then(([a, b, c]) => {
        setItem(a);
        setMembers(b);
        setProjects(c);
      })
      .catch((e: Error) => setError(e.message));
  }, [id]);
  return (
    <>
      <AppHeader />
      <main className="content-shell">
        {error ? (
          <p className="form-error" role="alert">
            {error}
          </p>
        ) : !item ? (
          <div className="skeleton-list">
            <i />
            <i />
          </div>
        ) : (
          <>
            <p className="eyebrow">{item.code}</p>
            <h1 className="page-title">{item.name}</h1>
            <section className="detail-card">
              <dl className="detail-list">
                <div>
                  <dt>Trưởng phòng</dt>
                  <dd>{item.manager?.full_name ?? "Chưa chỉ định"}</dd>
                </div>
                <div>
                  <dt>Liên hệ</dt>
                  <dd>
                    {item.email ?? "—"} · {item.phone ?? "—"}
                  </dd>
                </div>
                <div>
                  <dt>Trạng thái</dt>
                  <dd>{item.is_active ? "Hoạt động" : "Ngừng hoạt động"}</dd>
                </div>
                <div>
                  <dt>Mô tả</dt>
                  <dd>{item.description ?? "Chưa có dữ liệu"}</dd>
                </div>
              </dl>
            </section>
            <section className="module-grid">
              <div className="list-card">
                <h2>Thành viên</h2>
                {members.length ? (
                  members.map((x) => (
                    <p key={x.id}>
                      {x.full_name} (@{x.username})
                    </p>
                  ))
                ) : (
                  <p className="empty-state">Chưa có thành viên.</p>
                )}
              </div>
              <div className="list-card">
                <h2>Dự án</h2>
                {projects?.items.length ? (
                  projects.items.map((x) => (
                    <p key={x.id}>
                      <Link href={`/projects/${x.id}`}>
                        {x.code} — {x.name}
                      </Link>
                    </p>
                  ))
                ) : (
                  <p className="empty-state">Chưa có dự án.</p>
                )}
              </div>
            </section>
          </>
        )}
      </main>
    </>
  );
}
