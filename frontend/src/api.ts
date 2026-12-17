import type { ExplorationRecord, RunRecord, RunSummary, Scenario, TaskStep } from './types';

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(path, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
  });
  if (!resp.ok) {
    let detail = resp.statusText;
    try {
      const body = await resp.json();
      detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail ?? body);
    } catch {
      /* not JSON */
    }
    throw new ApiError(resp.status, detail);
  }
  return resp.json() as Promise<T>;
}

export interface CustomRunInput {
  start_url: string;
  objective: string;
  instructions?: string;
  steps?: TaskStep[];
  text_present?: string;
  url_pattern?: string;
  planner: 'deterministic' | 'ai';
}

export const api = {
  config: () => request<Record<string, any>>('/api/config'),
  scenarios: () => request<Scenario[]>('/api/scenarios'),
  runs: () => request<RunSummary[]>('/api/runs'),
  run: (id: string) => request<RunRecord>(`/api/runs/${encodeURIComponent(id)}`),
  startScenario: (scenario_id: string, variant: string) =>
    request<{ run_id: string }>('/api/runs', { method: 'POST', body: JSON.stringify({ scenario_id, variant }) }),
  startCustom: (custom: CustomRunInput) =>
    request<{ run_id: string }>('/api/runs', { method: 'POST', body: JSON.stringify({ custom }) }),
  plan: (body: { start_url: string; objective: string; instructions?: string; planner: string }) =>
    request<{ steps: TaskStep[]; meta: Record<string, unknown> }>('/api/plan', { method: 'POST', body: JSON.stringify(body) }),
  cancel: (id: string) => request<{ ok: boolean }>(`/api/runs/${encodeURIComponent(id)}/cancel`, { method: 'POST' }),
  retest: (id: string) => request<{ run_id: string }>(`/api/runs/${encodeURIComponent(id)}/retest`, { method: 'POST' }),
  benchmark: () => request<Record<string, any>>('/api/benchmark/results'),
  exploreBenchmark: () => request<Record<string, any>>('/api/benchmark/explore-results'),
  explorations: () => request<ExplorationRecord[]>('/api/explorations'),
  exploration: (id: string) => request<ExplorationRecord>(`/api/explorations/${encodeURIComponent(id)}`),
  startExploration: (body: { start_url: string; max_states?: number; max_workflows?: number; repair?: boolean; max_usd?: number | null }) =>
    request<{ exploration_id: string }>('/api/explorations', { method: 'POST', body: JSON.stringify(body) }),
  cancelExploration: (id: string) => request<{ ok: boolean }>(`/api/explorations/${encodeURIComponent(id)}/cancel`, { method: 'POST' }),
  regressionTestUrl: (id: string, file: string) => `/api/explorations/${encodeURIComponent(id)}/regression-tests/${encodeURIComponent(file)}`,
  artifact: (runId: string, file: string) => `/api/artifacts/${encodeURIComponent(runId)}/${encodeURIComponent(file)}`,
};
