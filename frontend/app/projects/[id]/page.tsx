"use client";
import { FormEvent, use, useCallback, useEffect, useState } from "react";
import { AppHeader } from "@/components/app-header";
import { useAuth } from "@/components/auth-provider";
import { ApiError, apiFetch } from "@/lib/api";
import type { Project, ProjectMember, TagPage, UserSummary } from "@/lib/types";
const roleNames = {
  manager: "Quản lý",
  coordinator: "Điều phối",
  member: "Thành viên",
  viewer: "Chỉ xem",
};
export default function ProjectDetail({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const { user } = useAuth();
  const [item, setItem] = useState<Project | null>(null),
    [directory, setDirectory] = useState<UserSummary[]>([]),
    [tags, setTags] = useState<TagPage | null>(null),
    [userId, setUserId] = useState(""),
    [role, setRole] = useState("member"),
    [tagId, setTagId] = useState(""),
    [error, setError] = useState(""),
    [message, setMessage] = useState("");
  const load = useCallback(async () => {
    try {
      const [project, people, tagList] = await Promise.all([
        apiFetch<Project>(`/projects/${id}`),
        apiFetch<UserSummary[]>("/users/directory"),
        apiFetch<TagPage>("/tags?page_size=100&is_active=true"),
      ]);
      setItem(project);
      setDirectory(people);
      setTags(tagList);
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : "Không thể tải dự án.",
      );
    }
  }, [id]);
  useEffect(() => {
    void load();
  }, [load]);
  const canManage =
    !!item &&
    (user?.roles.some((x) => x.name === "Administrator") ||
      item.owner_id === user?.id ||
      item.members.some(
        (x) =>
          x.user.id === user?.id &&
          x.is_active &&
          ["manager", "coordinator"].includes(x.project_role),
      ));
  async function addMember(e: FormEvent) {
    e.preventDefault();
    try {
      await apiFetch(`/projects/${id}/members`, {
        method: "POST",
        body: JSON.stringify({ user_id: userId, project_role: role }),
      });
      setMessage("Đã thêm thành viên.");
      setUserId("");
      await load();
    } catch (cause) {
      setError(
        cause instanceof ApiError
          ? cause.message
          : "Không thể thêm thành viên.",
      );
    }
  }
  async function updateMember(member: ProjectMember, newRole: string) {
    try {
      await apiFetch(`/projects/${id}/members/${member.id}`, {
        method: "PATCH",
        body: JSON.stringify({ project_role: newRole }),
      });
      setMessage("Đã cập nhật vai trò dự án.");
      await load();
    } catch (cause) {
      setError(
        cause instanceof ApiError
          ? cause.message
          : "Không thể cập nhật thành viên.",
      );
    }
  }
  async function removeMember(member: ProjectMember) {
    if (!window.confirm(`Ngừng tham gia đối với ${member.user.full_name}?`))
      return;
    try {
      await apiFetch(`/projects/${id}/members/${member.id}`, {
        method: "DELETE",
      });
      setMessage("Đã cập nhật lịch sử tham gia.");
      await load();
    } catch (cause) {
      setError(
        cause instanceof ApiError
          ? cause.message
          : "Không thể loại thành viên.",
      );
    }
  }
  async function assignTag() {
    if (!tagId) return;
    try {
      await apiFetch(`/projects/${id}/tags`, {
        method: "POST",
        body: JSON.stringify({ tag_ids: [tagId] }),
      });
      setTagId("");
      setMessage("Đã gán tag.");
      await load();
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : "Không thể gán tag.",
      );
    }
  }
  return (
    <>
      <AppHeader />
      <main className="content-shell">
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
        {!item ? (
          <div className="skeleton-list">
            <i />
            <i />
            <i />
          </div>
        ) : (
          <>
            <p className="eyebrow">{item.code}</p>
            <h1 className="page-title">{item.name}</h1>
            <section className="detail-card">
              <div className="progress large">
                <i style={{ width: `${item.progress}%` }} />
                <small>{item.progress}% hoàn thành</small>
              </div>
              <dl className="detail-list">
                <div>
                  <dt>Phòng ban</dt>
                  <dd>{item.department.name}</dd>
                </div>
                <div>
                  <dt>Người quản lý</dt>
                  <dd>{item.owner.full_name}</dd>
                </div>
                <div>
                  <dt>Thời gian</dt>
                  <dd>
                    {item.start_date} → {item.end_date ?? "Chưa xác định"}
                  </dd>
                </div>
                <div>
                  <dt>Mô tả</dt>
                  <dd>{item.description ?? "Chưa có dữ liệu"}</dd>
                </div>
              </dl>
              <div>
                {item.tags.length ? (
                  item.tags.map((x) => (
                    <span
                      className="tag-badge"
                      style={{ backgroundColor: x.color }}
                      key={x.id}
                    >
                      {x.name}
                    </span>
                  ))
                ) : (
                  <span>Chưa có tags</span>
                )}
              </div>
            </section>
            <section className="module-grid">
              <div className="list-card">
                <h2>Thành viên</h2>
                {canManage && (
                  <form className="inline-form" onSubmit={addMember}>
                    <select
                      value={userId}
                      onChange={(e) => setUserId(e.target.value)}
                      required
                    >
                      <option value="">Chọn người dùng</option>
                      {directory
                        .filter(
                          (x) =>
                            !item.members.some(
                              (m) => m.user.id === x.id && m.is_active,
                            ),
                        )
                        .map((x) => (
                          <option key={x.id} value={x.id}>
                            {x.full_name}
                          </option>
                        ))}
                    </select>
                    <select
                      value={role}
                      onChange={(e) => setRole(e.target.value)}
                    >
                      {Object.entries(roleNames).map(([k, v]) => (
                        <option key={k} value={k}>
                          {v}
                        </option>
                      ))}
                    </select>
                    <button>Thêm</button>
                  </form>
                )}
                <div className="data-list">
                  {item.members.map((member) => (
                    <article className="data-row" key={member.id}>
                      <div>
                        <strong>{member.user.full_name}</strong>
                        <small>
                          {member.is_active ? "Đang tham gia" : "Đã rời dự án"}
                        </small>
                      </div>
                      {canManage && member.is_active ? (
                        <div className="row-actions">
                          <select
                            aria-label="Vai trò dự án"
                            value={member.project_role}
                            onChange={(e) =>
                              void updateMember(member, e.target.value)
                            }
                          >
                            {Object.entries(roleNames).map(([k, v]) => (
                              <option key={k} value={k}>
                                {v}
                              </option>
                            ))}
                          </select>
                          <button
                            className="button-danger"
                            onClick={() => void removeMember(member)}
                          >
                            Ngừng tham gia
                          </button>
                        </div>
                      ) : (
                        <span>{roleNames[member.project_role]}</span>
                      )}
                    </article>
                  ))}
                </div>
              </div>
              <div className="list-card">
                <h2>Tags</h2>
                {canManage && (
                  <div className="inline-form">
                    <select
                      value={tagId}
                      onChange={(e) => setTagId(e.target.value)}
                    >
                      <option value="">Chọn tag</option>
                      {tags?.items
                        .filter((x) => !item.tags.some((t) => t.id === x.id))
                        .map((x) => (
                          <option key={x.id} value={x.id}>
                            {x.name}
                          </option>
                        ))}
                    </select>
                    <button onClick={() => void assignTag()}>Gán tag</button>
                  </div>
                )}
                <div className="tag-cloud">
                  {item.tags.map((tag) => (
                    <span
                      className="tag-badge"
                      style={{ backgroundColor: tag.color }}
                      key={tag.id}
                    >
                      {tag.name}
                      {canManage && (
                        <button
                          aria-label={`Bỏ tag ${tag.name}`}
                          onClick={() =>
                            apiFetch(`/projects/${id}/tags/${tag.id}`, {
                              method: "DELETE",
                            }).then(load)
                          }
                        >
                          ×
                        </button>
                      )}
                    </span>
                  ))}
                </div>
                <h3>Tài liệu và timeline</h3>
                <p className="empty-state">
                  Chưa có dữ liệu. Module tài liệu và timeline sẽ được triển
                  khai ở giai đoạn sau.
                </p>
              </div>
            </section>
          </>
        )}
      </main>
    </>
  );
}
