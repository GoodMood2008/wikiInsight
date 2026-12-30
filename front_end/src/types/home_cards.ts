/**
 * GET /wikiinsight/home/cards 响应
 */
export type HomeCardKind = 'manual' | 'config' | 'task' | 'add';

export type HomeCardItem = {
  kind: HomeCardKind;
  id: string;
  title: string;
  href?: string | null;
  action?: string | null;
  status?: string | null;
  schedule_enabled?: boolean | null;
  last_run_started_at?: string | null;
  latest_report_path?: string | null;
};

export interface HomeCardsResponse {
  items: HomeCardItem[];
  total: number;
}

export type TaskSchedule =
  | { mode: 'daily_at'; daily_at: string }
  | { mode: 'interval_minutes'; interval_minutes: number };

export interface TaskSummary {
  id: string;
  owner_user_id: string;
  name: string;
  urls: string[];
  description: string;
  prompt: string;
  start_at: string;
  schedule: TaskSchedule;
  schedule_enabled: boolean;
  status: string;
  last_run_started_at?: string | null;
  latest_report_path?: string | null;
  window_start?: string | null;
}
