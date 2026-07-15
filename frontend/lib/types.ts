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

export interface PageMeta {
  total: number;
  page: number;
  page_size: number;
  pages: number;
}
export interface UserSummary {
  id: string;
  username: string;
  full_name: string;
  email: string | null;
}
export interface Department {
  id: string;
  code: string;
  name: string;
  description: string | null;
  parent_id: string | null;
  manager_id: string | null;
  manager: UserSummary | null;
  email: string | null;
  phone: string | null;
  address: string | null;
  is_active: boolean;
  member_count: number;
  project_count: number;
  deleted_at: string | null;
  created_at: string;
  updated_at: string;
}
export interface DepartmentNode extends Department {
  children: DepartmentNode[];
}
export interface DepartmentPage {
  items: Department[];
  meta: PageMeta;
}
export interface Tag {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  color: string;
  is_active: boolean;
  deleted_at: string | null;
  created_at: string;
  updated_at: string;
}
export interface TagPage {
  items: Tag[];
  meta: PageMeta;
}
export interface ProjectMember {
  id: string;
  user: UserSummary;
  project_role: "manager" | "coordinator" | "member" | "viewer";
  joined_at: string;
  left_at: string | null;
  is_active: boolean;
}
export interface Project {
  id: string;
  code: string;
  name: string;
  description: string | null;
  department_id: string;
  owner_id: string;
  department: Department;
  owner: UserSummary;
  start_date: string;
  end_date: string | null;
  actual_end_date: string | null;
  priority: "low" | "medium" | "high" | "urgent";
  status: "planned" | "active" | "on_hold" | "completed" | "cancelled";
  progress: number;
  budget: string | null;
  is_active: boolean;
  members: ProjectMember[];
  member_count: number;
  tags: Tag[];
  deleted_at: string | null;
  created_at: string;
  updated_at: string;
}
export interface ProjectPage {
  items: Project[];
  meta: PageMeta;
}

export interface DocumentType {
  id: string;
  code: string;
  name: string;
  description: string | null;
  is_active: boolean;
  deleted_at: string | null;
  created_at: string;
  updated_at: string;
}
export interface DocumentVersion {
  id: string;
  document_id: string;
  version_number: number;
  original_filename: string;
  file_extension: string;
  mime_type: string;
  file_size: number;
  sha256: string;
  processing_status: string;
  processing_error: string | null;
  uploaded_by: string;
  uploaded_at: string;
  created_at: string;
}
export interface DocumentItem {
  id: string;
  title: string;
  description: string | null;
  document_type_id: string;
  department_id: string | null;
  project_id: string | null;
  owner_id: string;
  uploaded_by: string;
  document_date: string | null;
  source: string | null;
  confidentiality_level: "public" | "internal" | "confidential" | "restricted";
  status:
    | "uploaded"
    | "pending_processing"
    | "processing"
    | "processed"
    | "processing_failed"
    | "archived";
  is_active: boolean;
  document_type: DocumentType;
  department: Department | null;
  project: Project | null;
  owner: UserSummary;
  uploader: UserSummary;
  current_version: DocumentVersion | null;
  version_count: number;
  tags: Tag[];
  actions: {
    can_update: boolean;
    can_delete: boolean;
    can_restore: boolean;
    can_download: boolean;
    can_manage_versions: boolean;
  };
  deleted_at: string | null;
  created_at: string;
  updated_at: string;
}
export interface DocumentPage {
  items: DocumentItem[];
  meta: PageMeta;
}

export interface ProcessingJob {
  id: string;
  document_id: string;
  document_version_id: string;
  job_type: string;
  status: string;
  progress: number;
  current_step: string;
  attempt_count: number;
  max_attempts: number;
  queued_at: string;
  started_at: string | null;
  completed_at: string | null;
  failed_at: string | null;
  error_code: string | null;
  error_message: string | null;
  can_retry: boolean;
  can_cancel: boolean;
  updated_at: string;
}
export interface ProcessingStatus {
  document_id: string;
  version_id: string;
  processing_status: string;
  latest_job: ProcessingJob | null;
}
export interface DocumentChunk {
  id: string;
  chunk_index: number;
  content: string;
  original_content: string;
  source_type: string;
  page_number: number | null;
  slide_number: number | null;
  sheet_name: string | null;
  cell_range: string | null;
  paragraph_index: number | null;
  table_index: number | null;
  metadata: Record<string, unknown>;
  character_count: number;
  word_count: number;
  content_hash: string;
  is_revised: boolean;
  revision_count: number;
  last_edited_by: string | null;
  last_edited_at: string | null;
}
export interface ChunkPage {
  items: DocumentChunk[];
  meta: PageMeta;
}
export interface ContentRevision {
  id: string;
  chunk_id: string;
  revision_number: number;
  original_content: string;
  revised_content: string;
  revision_reason: string | null;
  edited_by: string;
  edited_at: string;
  restored_from_revision_id: string | null;
  is_current: boolean;
}
export interface ContentSearchPage {
  items: Array<{
    chunk_id: string;
    content: string;
    match_start: number;
    match_end: number;
    source_type: string;
    page_number: number | null;
    slide_number: number | null;
    sheet_name: string | null;
    cell_range: string | null;
  }>;
  meta: PageMeta;
}
