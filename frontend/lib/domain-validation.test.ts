import { describe, expect, it } from "vitest";
import {
  validateDepartmentForm,
  validateProjectForm,
} from "./domain-validation";

describe("validation phòng ban", () => {
  it("yêu cầu mã và tên", () =>
    expect(
      validateDepartmentForm({ code: "", name: "", parent_id: "" }),
    ).toContain("Mã"));
  it("không cho chọn chính mình làm cha", () =>
    expect(
      validateDepartmentForm(
        { code: "IT", name: "Công nghệ", parent_id: "1" },
        "1",
      ),
    ).toContain("chính"));
  it("chấp nhận dữ liệu hợp lệ", () =>
    expect(
      validateDepartmentForm({ code: "IT", name: "Công nghệ", parent_id: "" }),
    ).toBeNull());
});

describe("validation dự án", () => {
  const valid = {
    code: "P1",
    name: "Dự án",
    department_id: "d",
    owner_id: "u",
    start_date: "2026-07-01",
    end_date: "2026-08-01",
    progress: 50,
  };
  it("kiểm tra khoảng ngày", () =>
    expect(
      validateProjectForm({ ...valid, start_date: "2026-09-01" }),
    ).toContain("không được sau"));
  it("kiểm tra tiến độ", () =>
    expect(validateProjectForm({ ...valid, progress: 101 })).toContain(
      "0 đến 100",
    ));
  it("chấp nhận dữ liệu hợp lệ", () =>
    expect(validateProjectForm(valid)).toBeNull());
});
