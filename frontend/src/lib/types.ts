export type Role = "admin" | "scrum_master" | "developer";
export type TaskStatus = "backlog" | "todo" | "in_progress" | "review" | "done";
export type SprintStatus = "planning" | "active" | "completed";

export interface User {
  id: number;
  email: string;
  name: string;
  role: Role;
  avatar_color: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Sprint {
  id: number;
  project_id: number;
  name: string;
  goal: string;
  status: SprintStatus;
  start_date: string | null;
  end_date: string | null;
  created_at: string;
  task_count: number;
  total_points: number;
  completed_points: number;
}

export interface Project {
  id: number;
  name: string;
  key: string;
  description: string;
  wip_todo: number | null;
  wip_in_progress: number | null;
  wip_review: number | null;
  created_at: string;
  task_count: number;
  active_sprint: Sprint | null;
}

export interface Epic {
  id: number;
  project_id: number;
  name: string;
  color: string;
  description: string;
  task_count: number;
  completed_count: number;
}

export interface Label {
  id: number;
  project_id: number;
  name: string;
  color: string;
}

export interface Comment {
  id: number;
  text: string;
  created_at: string;
  user: User;
}

export interface ChecklistItem {
  id: number;
  text: string;
  done: boolean;
}

export interface Attachment {
  id: number;
  filename: string;
  size: number;
  uploaded_at: string;
}

export interface Task {
  id: number;
  project_id: number;
  title: string;
  description: string;
  status: TaskStatus;
  position: number;
  story_points: number | null;
  due_date: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
  sprint_id: number | null;
  epic_id: number | null;
  assignee_id: number | null;
  labels: Label[];
  assignee: User | null;
  epic_name: string | null;
  epic_color: string | null;
  sprint_name: string | null;
  comments_count: number;
  attachments_count: number;
  checklist_done: number;
  checklist_total: number;
}

export interface TaskDetail extends Task {
  comments: Comment[];
  checklist: ChecklistItem[];
  attachments: Attachment[];
  checklist_done: number;
  checklist_total: number;
}

export interface BurndownDay {
  date: string;
  remaining: number;
  ideal: number;
  actual: number | null;
}

export interface Burndown {
  sprint: { id: number; name: string; status: string };
  total_points: number;
  days: BurndownDay[];
}

export interface VelocityEntry {
  sprint: string;
  committed: number;
  completed: number;
}

export interface Summary {
  total_tasks: number;
  by_status: Record<string, number>;
  total_points: number;
  active_sprint: {
    id: number;
    name: string;
    total_points: number;
    completed_points: number;
    task_count: number;
  } | null;
}

export const STATUS_LABELS: Record<TaskStatus, string> = {
  backlog: "Backlog",
  todo: "De făcut",
  in_progress: "În lucru",
  review: "Revizuire",
  done: "Terminat",
};

export const STATUS_ORDER: TaskStatus[] = ["backlog", "todo", "in_progress", "review", "done"];

export const ROLE_LABELS: Record<Role, string> = {
  admin: "Administrator",
  scrum_master: "Scrum Master",
  developer: "Developer",
};
