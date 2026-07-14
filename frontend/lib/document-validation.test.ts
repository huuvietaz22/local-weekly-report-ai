import { describe, expect, it } from "vitest";
import { validateDocumentFiles } from "./document-validation";

describe("validateDocumentFiles", () => {
  it("chấp nhận file PDF hợp lệ", () =>
    expect(
      validateDocumentFiles([
        new File(["%PDF-1.7"], "bao-cao.pdf", { type: "application/pdf" }),
      ]),
    ).toBeNull());
  it("từ chối file rỗng", () =>
    expect(validateDocumentFiles([new File([], "rong.pdf")])).toContain(
      "rỗng",
    ));
  it("từ chối extension nguy hiểm", () =>
    expect(validateDocumentFiles([new File(["MZ"], "virus.exe")])).toContain(
      "định dạng",
    ));
  it("từ chối quá số lượng", () =>
    expect(
      validateDocumentFiles(
        Array.from({ length: 11 }, (_, i) => new File(["x"], `${i}.txt`)),
      ),
    ).toContain("10"));
});
