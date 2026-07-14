import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { HealthPanel } from "./health-panel";

describe("HealthPanel", () => {
  afterEach(() => vi.restoreAllMocks());

  it("hiển thị các dịch vụ khi backend sẵn sàng", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          status: "ok",
          services: {
            postgresql: { status: "ok", message: null },
            redis: { status: "ok", message: null },
          },
        }),
        { status: 200 },
      ),
    );
    render(<HealthPanel />);
    expect(screen.getByText("Đang kết nối tới backend…")).toBeInTheDocument();
    expect(await screen.findByText("Sẵn sàng")).toBeInTheDocument();
    expect(screen.getByText("PostgreSQL")).toBeInTheDocument();
    expect(screen.getByText("Redis")).toBeInTheDocument();
  });

  it("hiển thị lỗi và cho phép thử lại", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockRejectedValueOnce(new Error("offline"))
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ status: "ok", services: {} }), {
          status: 200,
        }),
      );
    render(<HealthPanel />);
    const retry = await screen.findByRole("button", { name: "Thử lại" });
    fireEvent.click(retry);
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2));
    expect(await screen.findByText("Sẵn sàng")).toBeInTheDocument();
  });
});
