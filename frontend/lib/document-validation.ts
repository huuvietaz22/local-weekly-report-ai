export const allowedDocumentExtensions = new Set([
  "pdf",
  "docx",
  "xlsx",
  "pptx",
  "txt",
  "md",
  "csv",
  "png",
  "jpg",
  "jpeg",
]);

export function validateDocumentFiles(
  files: File[],
  maxFiles = 10,
  maxSizeMb = 50,
): string | null {
  if (files.length === 0) return "Hãy chọn ít nhất một file.";
  if (files.length > maxFiles)
    return `Mỗi lần chỉ được tải tối đa ${maxFiles} file.`;
  for (const file of files) {
    const extension = file.name.split(".").pop()?.toLowerCase() ?? "";
    if (!allowedDocumentExtensions.has(extension))
      return `File ${file.name} không đúng định dạng hỗ trợ.`;
    if (file.size === 0) return `File ${file.name} đang rỗng.`;
    if (file.size > maxSizeMb * 1024 * 1024)
      return `File ${file.name} vượt ${maxSizeMb} MB.`;
  }
  return null;
}
