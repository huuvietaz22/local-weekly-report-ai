import { HealthPanel } from "@/components/health-panel";
import { AppHeader } from "@/components/app-header";

export default function HomePage() {
  return (
    <>
      <AppHeader />
      <main className="page-shell">
        <section className="hero" aria-labelledby="page-title">
          <p className="eyebrow">Nền tảng local-first</p>
          <h1 id="page-title">Local Weekly Report AI</h1>
          <p className="intro">
            Hệ thống tổng hợp báo cáo công việc tuần, được thiết kế để dữ liệu ở
            lại trong hạ tầng nội bộ của đơn vị.
          </p>
        </section>
        <HealthPanel />
        <footer>Giai đoạn 2A · Xác thực và phân quyền</footer>
      </main>
    </>
  );
}
