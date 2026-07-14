export function validateDepartmentForm(
  value: { code: string; name: string; parent_id: string },
  currentId?: string,
): string | null {
  if (value.code.trim().length < 2) return "Mã phòng ban là bắt buộc.";
  if (value.name.trim().length < 2) return "Tên phòng ban là bắt buộc.";
  if (currentId && value.parent_id === currentId)
    return "Không thể chọn chính phòng ban làm đơn vị cha.";
  return null;
}

export function validateProjectForm(value: {
  code: string;
  name: string;
  department_id: string;
  owner_id: string;
  start_date: string;
  end_date: string;
  progress: number;
}): string | null {
  if (
    !value.code.trim() ||
    !value.name.trim() ||
    !value.department_id ||
    !value.owner_id
  )
    return "Mã, tên, phòng ban và người quản lý là bắt buộc.";
  if (!value.start_date) return "Ngày bắt đầu là bắt buộc.";
  if (value.end_date && value.start_date > value.end_date)
    return "Ngày bắt đầu không được sau ngày kết thúc.";
  if (value.progress < 0 || value.progress > 100)
    return "Tiến độ phải từ 0 đến 100.";
  return null;
}
