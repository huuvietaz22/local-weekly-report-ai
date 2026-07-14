export interface Role {
  id: string;
  name: "Administrator" | "Editor" | "Viewer" | string;
  description: string;
  permissions: string[];
}

export interface User {
  id: string;
  username: string;
  email: string | null;
  full_name: string;
  is_active: boolean;
  is_locked: boolean;
  must_change_password: boolean;
  locked_until: string | null;
  roles: Role[];
  created_at: string;
  updated_at: string;
  version: number;
}

export interface UsersPage {
  items: User[];
  total: number;
  page: number;
  page_size: number;
}

export interface ApiErrorBody {
  error: { code: string; message: string; details: unknown };
}
