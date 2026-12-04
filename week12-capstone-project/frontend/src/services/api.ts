export interface User {
  id: number;
  email: string;
  username: string;
  full_name: string;
  role: string;
  avatar_url?: string | null;
  oauth_provider?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface Project {
  id: number;
  name: string;
  key: string;
  description: string;
  status: string;
  owner_id: number;
  start_date?: string | null;
  target_date?: string | null;
  created_at: string;
  updated_at: string;
}

export type TaskStatus = "backlog" | "todo" | "in_progress" | "review" | "done";
export type TaskPriority = "low" | "medium" | "high" | "urgent";

export interface TaskItem {
  id: number;
  project_id: number;
  title: string;
  description: string;
  status: TaskStatus;
  priority: TaskPriority;
  position: number;
  story_points: number;
  start_date?: string | null;
  due_date?: string | null;
  tags: string[];
  assignee_id?: number | null;
  reporter_id?: number | null;
  created_at: string;
  updated_at: string;
}

export interface TaskComment {
  id: number;
  task_id: number;
  author_id: number;
  author_username: string;
  body: string;
  created_at: string;
}

export interface TaskAttachment {
  id: number;
  task_id: number;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  created_at: string;
}

export interface DocumentPage {
  id: number;
  project_id: number;
  title: string;
  content: string;
  last_edited_by_id?: number | null;
  updated_at: string;
}

export interface WorkflowRule {
  id: number;
  project_id: number;
  name: string;
  trigger_status: TaskStatus;
  action_type: "add_tag" | "set_priority" | "notify_owner";
  action_value: string;
  is_active: boolean;
}

export interface NotificationItem {
  id: number;
  user_id: number;
  title: string;
  message: string;
  category: string;
  link?: string | null;
  is_read: boolean;
  created_at: string;
}

export interface IntegrationItem {
  id: number;
  project_id: number;
  provider: "github" | "gitlab" | "slack" | "teams" | "calendar";
  endpoint_url: string;
  secret_hint: string;
  is_active: boolean;
  created_at: string;
}

export interface ProjectAnalytics {
  project_id: number;
  total_tasks: number;
  completed_tasks: number;
  completion_rate: number;
  total_story_points: number;
  completed_story_points: number;
  predicted_completion_date?: string | null;
  avg_cycle_days: number;
  burndown: { day: string; ideal_remaining: number; actual_remaining: number }[];
  velocity: { sprint: string; committed_points: number; completed_points: number }[];
  status_breakdown: Record<string, number>;
  priority_breakdown: Record<string, number>;
}

export interface OverviewAnalytics {
  total_projects: number;
  total_tasks: number;
  completed_tasks: number;
  in_progress_tasks: number;
  total_story_points: number;
  completed_story_points: number;
  completion_rate: number;
  business_impact: {
    before_avg_days: number;
    after_avg_days: number;
    cycle_improvement_pct: number;
    productivity_gain_hours_per_week: number;
  };
}

const API_BASE = import.meta.env.VITE_API_URL || "";

function getToken(): string | null {
  return localStorage.getItem("taskflow_access_token");
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const err = await response.json();
      if (err?.detail) detail = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail);
    } catch {
      // ignore non-JSON body
    }
    throw new Error(detail);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export async function downloadProtectedFile(path: string, filename: string): Promise<void> {
  const token = getToken();
  const response = await fetch(`${API_BASE}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!response.ok) {
    throw new Error(`Export failed (${response.status})`);
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

