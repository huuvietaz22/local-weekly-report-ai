"use client";

import { useCallback, useEffect, useState } from "react";

type Status = "loading" | "ok" | "error";

interface HealthResponse {
  status: "ok" | "error";
  services: Record<string, { status: "ok" | "error"; message: string | null }>;
}

const labels: Record<string, string> = {
  postgresql: "PostgreSQL",
  redis: "Redis",
};

export function HealthPanel() {
  const [status, setStatus] = useState<Status>("loading");
  const [health, setHealth] = useState<HealthResponse | null>(null);

  const checkHealth = useCallback(async () => {
    setStatus("loading");
    try {
      const response = await fetch("/api/health", { cache: "no-store" });
      if (!response.ok) throw new Error("Backend chưa sẵn sàng");
      const data = (await response.json()) as HealthResponse;
      setHealth(data);
      setStatus("ok");
    } catch {
      setHealth(null);
      setStatus("error");
    }
  }, []);

  useEffect(() => {
    void checkHealth();
  }, [checkHealth]);

  return (
    <section
      className="status-card"
      aria-live="polite"
      aria-busy={status === "loading"}
    >
      <div className="status-heading">
        <div>
          <p className="eyebrow">Kết nối trực tiếp</p>
          <h2>Trạng thái hệ thống</h2>
        </div>
        <span className={`badge badge-${status}`}>
          {status === "loading"
            ? "Đang kiểm tra"
            : status === "ok"
              ? "Sẵn sàng"
              : "Gián đoạn"}
        </span>
      </div>

      {status === "loading" && (
        <p className="message">Đang kết nối tới backend…</p>
      )}
      {status === "error" && (
        <div className="error-box" role="alert">
          <p>
            Không thể kết nối backend hoặc một dịch vụ phụ thuộc chưa sẵn sàng.
          </p>
          <button type="button" onClick={() => void checkHealth()}>
            Thử lại
          </button>
        </div>
      )}
      {status === "ok" && health && (
        <ul className="service-list">
          <li>
            <span>FastAPI</span>
            <strong>Hoạt động</strong>
          </li>
          {Object.entries(health.services).map(([name, service]) => (
            <li key={name}>
              <span>{labels[name] ?? name}</span>
              <strong>
                {service.status === "ok" ? "Hoạt động" : "Có lỗi"}
              </strong>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
