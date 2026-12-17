import type { ReactNode } from 'react';

const VERDICT_LABEL: Record<string, string> = {
  no_barrier: 'No barrier',
  barrier_confirmed: 'Barrier confirmed',
  inconclusive: 'Inconclusive',
  app_failure: 'Application failure',
  timeout: 'Timeout',
  unverified: 'Unverified',
  cancelled: 'Cancelled',
};

export function verdictLabel(v?: string | null): string {
  return v ? VERDICT_LABEL[v] ?? v : '—';
}

export function VerdictBadge({ verdict }: { verdict?: string | null }) {
  return <span className={`badge verdict-${verdict ?? 'none'}`}>{verdictLabel(verdict)}</span>;
}

export function StatusText({ status }: { status: string }) {
  const map: Record<string, string> = {
    completed: 'Completed (verified)',
    blocked: 'Blocked',
    agent_failure: 'Agent failure',
    ambiguous: 'Ambiguous',
    unverified: 'Unverified',
    app_failure: 'Application failure',
    timeout: 'Timeout',
    cancelled: 'Cancelled',
    queued: 'Queued',
    running: 'Running',
    finished: 'Finished',
    error: 'Error',
  };
  return <span className={`status status-${status}`}>{map[status] ?? status}</span>;
}

export function ModeLabel({ mode }: { mode: string }) {
  const text: Record<string, string> = {
    deterministic: 'Deterministic execution',
    ai: 'AI-planned steps, deterministic execution',
    mock: 'Mocked planner',
  };
  return <span className="tag" title="Execution mode">{text[mode] ?? mode}</span>;
}

export function ErrorBox({ error }: { error: unknown }) {
  if (!error) return null;
  const msg = error instanceof Error ? error.message : String(error);
  return (
    <div className="error-box" role="alert">
      {msg}
    </div>
  );
}

export function Loading({ label = 'Loading' }: { label?: string }) {
  return (
    <p className="muted" role="status">
      {label}…
    </p>
  );
}

export function KeyVal({ k, children }: { k: string; children: ReactNode }) {
  return (
    <>
      <dt>{k}</dt>
      <dd>{children}</dd>
    </>
  );
}

export function fmtTime(ts?: number | null) {
  if (!ts) return '—';
  return new Date(ts * 1000).toLocaleString();
}
