export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const isBlob = init?.body instanceof Blob;
  const resp = await fetch(path, {
    credentials: 'same-origin',
    ...init,
    headers: { ...(isBlob || !init?.body ? {} : { 'Content-Type': 'application/json' }), ...(init?.headers || {}) },
  });
  if (!resp.ok) {
    let detail = resp.statusText;
    try {
      const body = await resp.json();
      detail = typeof body.detail === 'string' ? body.detail
        : Array.isArray(body.detail) ? body.detail.map((d: any) => d.msg).join('; ') : JSON.stringify(body.detail ?? body);
    } catch {
      /* not JSON */
    }
    throw new ApiError(resp.status, detail);
  }
  return resp.json() as Promise<T>;
}

/** A person's check of one review item: kept next to the audit, never part of its results. */
export interface PersonReview { verdict: 'passes' | 'fails' | 'skip' | null; note: string; label?: string; at?: number }

export interface RepoInfo {
  id: string;
  name: string;
  source: string;
  files: number;
  bytes: number;
  languages: Record<string, number>;
  static_entry: string | null;
}

export type Depth = 'quick' | 'standard' | 'deep';

export interface AuditRequest {
  start_url?: string;
  mode: 'quick' | 'deep';
  depth: Depth;
  provider: 'local' | 'notte';
  repo_id?: string | null;
  authorized?: boolean;
  max_states?: number;
  max_workflows?: number;
  max_usd?: number | null;
  crawl_time_s?: number | null;
  repair?: boolean;
}

export interface AuditRecord {
  id: string;
  start_url: string;
  /** scheduled: over today's budget on the public server, kept and started after the next 00:00 UTC (run_after). */
  status: 'scheduled' | 'queued' | 'running' | 'finished' | 'error' | 'cancelled' | string;
  phase: string | null;
  error: string | null;
  created_at: number;
  finished_at: number | null;
  options?: Record<string, any>;
  depth?: Depth | null; // in the list only
  provider?: string;
  result?: Record<string, any> | null;
  summary?: Record<string, any> | null;
  runs?: any[];
  // The public server: whether this visitor asked for it, may cancel it, and when a scheduled one may start.
  mine?: boolean;
  can_cancel?: boolean;
  run_after?: number | null;
}

export interface RawEvent {
  seq: number;
  t: number;
  kind: string;
  data: any;
}

export const api = {
  config: () => request<Record<string, any>>('/api/config'),
  usage: () => request<Record<string, any>>('/api/llm/usage'),
  audits: (limit = 50) => request<AuditRecord[]>(`/api/explorations?limit=${limit}`),
  audit: (id: string) => request<AuditRecord>(`/api/explorations/${encodeURIComponent(id)}`),
  replay: (id: string) => request<RawEvent[]>(`/api/explorations/${encodeURIComponent(id)}/replay`),
  reviews: (id: string) => request<{ reviews: Record<string, PersonReview> }>(`/api/explorations/${encodeURIComponent(id)}/reviews`),
  setReview: (id: string, item: string, body: { verdict: PersonReview['verdict']; note: string; label: string }) =>
    request<{ ok: boolean; review: PersonReview | null }>(`/api/explorations/${encodeURIComponent(id)}/reviews/${encodeURIComponent(item)}`, { method: 'PUT', body: JSON.stringify(body) }),
  automatedChecks: (id: string) => request<AutomatedChecks>(`/api/explorations/${encodeURIComponent(id)}/automated-checks`),
  start: (body: AuditRequest) =>
    request<{ exploration_id: string; start_url: string; status?: string; run_after?: number; reason?: 'person' | 'everyone' }>('/api/explorations', { method: 'POST', body: JSON.stringify(body) }),
  cloudStatus: () => request<import('./limits').CloudLimits>('/api/cloud/status'),
  cancel: (id: string) => request<{ ok: boolean }>(`/api/explorations/${encodeURIComponent(id)}/cancel`, { method: 'POST' }),
  handoffDone: (id: string) => request<{ ok: boolean }>(`/api/explorations/${encodeURIComponent(id)}/handoff/done`, { method: 'POST' }),
  github: (url: string) => request<RepoInfo>('/api/repos/github', { method: 'POST', body: JSON.stringify({ url }) }),
  upload: (file: File) =>
    request<RepoInfo>('/api/repos/upload', {
      method: 'POST', body: file,
      headers: { 'Content-Type': 'application/zip', 'X-Filename': file.name.replace(/[^\w.\- ]/g, '') },
    }),
  benchmarks: () => request<{ available: boolean; blocks: any[]; missing: string[] }>('/api/benchmarks/overview'),
  // Specific-task testing (one differential run: a mouse agent and a keyboard agent perform the same task).
  startTask: (start_url: string, objective: string) =>
    request<{ run_id: string }>('/api/runs', {
      method: 'POST', body: JSON.stringify({ custom: { start_url, objective, planner: 'ai' }, screenshots: 'steps' }),
    }),
  run: (id: string) => request<Record<string, any>>(`/api/runs/${encodeURIComponent(id)}`),
  runs: (limit = 50) => request<any[]>(`/api/runs?limit=${limit}`),
  retest: (runId: string) => request<{ run_id: string }>(`/api/runs/${encodeURIComponent(runId)}/retest`, { method: 'POST' }),
};

export const shotUrl = (auditId: string, name: string) => `/api/explorations/${encodeURIComponent(auditId)}/shots/${encodeURIComponent(name)}`;
export const frameUrl = (runId: string, file: string) => `/api/artifacts/${encodeURIComponent(runId)}/${encodeURIComponent(file)}`;
export const exportUrl = (auditId: string, fmt: 'json' | 'csv') => `/api/explorations/${encodeURIComponent(auditId)}/export.${fmt}`;
export const regressionUrl = (auditId: string, file: string) =>
  `/api/explorations/${encodeURIComponent(auditId)}/regression-tests/${encodeURIComponent(file)}`;

/** axe-core WCAG detections recorded during an audit's task runs (rule-based; not verified by the agents). */
export interface AutomatedChecks {
  available: boolean;
  tool: string;
  pages_checked: string[];
  states_checked: number;
  rule_count: number;
  element_count: number;
  best_practice_rules_omitted: string[];
  rules: {
    rule: string;
    impact: string;
    help: string;
    help_url: string;
    level: string;
    criteria: { id: string; name: string; url: string }[];
    fix: string;
    element_count: number;
    pages: string[];
    elements: { selector: string; html: string; pages: string[] }[];
  }[];
}
