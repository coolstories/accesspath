import { useCallback, useEffect, useMemo, useState } from 'react';
import { api } from '../api';
import { navigate } from '../App';
import { ErrorBox, KeyVal, Loading, ModeLabel, StatusText, VerdictBadge, fmtTime } from '../components/common';
import { Tabs } from '../components/Tabs';
import { FindingsView } from '../components/Findings';
import type { Comparison, Frame, LiveEvent, Report, RunRecord, RunTrace, StepResult } from '../types';

const VIEW_W = 1280;
const VIEW_H = 860;

interface LiveMode {
  status: string;
  step?: string;
  stepIndex?: number;
  lastAction?: string;
  focus?: string;
  presses: number;
  frame?: Frame;
  steps: Record<number, { label: string; status: string; kind?: string | null; message?: string }>;
}

const emptyLive = (): LiveMode => ({ status: 'waiting', presses: 0, steps: {} });

function describeAction(a: Record<string, unknown>): string {
  switch (a.kind) {
    case 'press': return `Press ${a.key}`;
    case 'type': return `Type "${String(a.text).slice(0, 40)}"`;
    case 'click': return `Click at (${Math.round(Number(a.x))}, ${Math.round(Number(a.y))})`;
    case 'drag': return 'Drag';
    case 'scroll': return 'Scroll';
    case 'wait': return 'Wait';
    default: return String(a.kind);
  }
}

export function reduceLive(state: Record<string, LiveMode>, ev: LiveEvent): Record<string, LiveMode> {
  const mode = ev.data.mode as string | undefined;
  if (!mode || !(mode in state)) return state;
  const cur = { ...state[mode], steps: { ...state[mode].steps } };
  switch (ev.kind) {
    case 'agent_started': cur.status = 'running'; break;
    case 'step_started':
      cur.step = String(ev.data.label);
      cur.stepIndex = Number(ev.data.index);
      cur.steps[Number(ev.data.index)] = { label: String(ev.data.label), status: 'running' };
      break;
    case 'step_finished': {
      const i = Number(ev.data.index);
      cur.steps[i] = { ...(cur.steps[i] ?? { label: '' }), status: String(ev.data.status), kind: ev.data.failure_kind as string | null, message: String(ev.data.message ?? '') };
      break;
    }
    case 'action': {
      const a = ev.data.action as Record<string, unknown> | undefined;
      if (a && a.kind !== 'wait') {
        cur.lastAction = describeAction(a);
        if (a.kind === 'press') cur.presses += 1;
        cur.focus = (ev.data.focus_label as string) || cur.focus;
      }
      break;
    }
    case 'frame': cur.frame = ev.data as unknown as Frame; break;
    case 'agent_finished': cur.status = String(ev.data.status); break;
    default: return state;
  }
  return { ...state, [mode]: cur };
}

function FrameView({ runId, frame, label }: { runId: string; frame?: Frame; label: string }) {
  if (!frame) return <div className="frame placeholder">No frame recorded yet</div>;
  const r = frame.focus_rect;
  return (
    <figure className="frame">
      <div className="frame-img">
        <img src={api.artifact(runId, frame.file)} alt={`${label} recorded frame: ${frame.caption}`} width={VIEW_W} height={VIEW_H} />
        {r && r.w > 0 && (
          <span className="focus-box" aria-hidden="true" style={{
            left: `${(r.x / VIEW_W) * 100}%`, top: `${(r.y / VIEW_H) * 100}%`,
            width: `${(r.w / VIEW_W) * 100}%`, height: `${(r.h / VIEW_H) * 100}%`,
          }} />
        )}
      </div>
      <figcaption>
        Recorded frame at t={frame.t.toFixed(2)}s: {frame.caption}
        {frame.focus_label ? <> · focus: <span className="mono">{frame.focus_label}</span></> : null}
      </figcaption>
    </figure>
  );
}

function AgentPanel({ title, policy, live, trace, runId }: { title: string; policy: string; live: LiveMode; trace?: RunTrace; runId: string }) {
  const steps: { label: string; status: string; kind?: string | null; message?: string }[] = trace
    ? trace.steps.map((s: StepResult) => ({ label: s.step.milestone || `${s.step.action} '${s.step.target}'${s.step.value ? ` = '${s.step.value}'` : ''}`, status: s.status, kind: s.failure_kind, message: s.message }))
    : Object.keys(live.steps).sort((a, b) => Number(a) - Number(b)).map((k) => live.steps[Number(k)]);
  const frame = trace ? trace.frames[trace.frames.length - 1] ?? live.frame : live.frame;
  const status = trace?.status ?? live.status;
  return (
    <section className="agent-panel" aria-label={title}>
      <header>
        <h2>{title}</h2>
        <StatusText status={status} />
      </header>
      <p className="small muted">{policy}</p>
      <dl className="kv">
        {!trace && <KeyVal k="Current step">{live.step ?? '—'}</KeyVal>}
        {!trace && <KeyVal k="Last action">{live.lastAction ?? '—'}</KeyVal>}
        {!trace && <KeyVal k="Focus">{live.focus ?? '—'}</KeyVal>}
        <KeyVal k="Key presses">{trace ? trace.actions.filter((a) => a.action.kind === 'press').length : live.presses}</KeyVal>
        {trace && <KeyVal k="Duration">{trace.duration_s.toFixed(2)} s</KeyVal>}
        {trace?.verification && <KeyVal k="Verification">{trace.verification.verified === null ? 'No condition (unverified)' : trace.verification.verified ? 'Passed' : 'Failed'} — {trace.verification.message}</KeyVal>}
        {trace && trace.denials.length > 0 && <KeyVal k="Denied actions">{trace.denials.length}</KeyVal>}
      </dl>
      <FrameView runId={runId} frame={frame} label={title} />
      <ol className="step-status">
        {steps.map((s, i) => (
          <li key={i} className={`st-${s.status}`}>
            <span className="st-mark">{s.status === 'ok' ? 'OK' : s.status === 'failed' ? 'FAIL' : s.status === 'skipped' ? 'SKIP' : '…'}</span>
            <span>{s.label}</span>
            {s.status === 'failed' && <span className="small block">{s.kind}: {s.message}</span>}
          </li>
        ))}
      </ol>
    </section>
  );
}

export function RunPage({ runId }: { runId: string }) {
  const [run, setRun] = useState<RunRecord | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [live, setLive] = useState<Record<string, LiveMode>>({ standard: emptyLive(), keyboard: emptyLive() });
  const [notes, setNotes] = useState<string[]>([]);
  const [tab, setTab] = useState('findings');

  const load = useCallback(() => api.run(runId).then(setRun).catch(setError), [runId]);

  useEffect(() => { void load(); }, [load]);

  const active = run && (run.status === 'queued' || run.status === 'running');
  useEffect(() => {
    if (!active) return;
    const es = new EventSource(`/api/runs/${encodeURIComponent(runId)}/events`);
    const handler = (msg: MessageEvent) => {
      const ev = JSON.parse(msg.data) as LiveEvent;
      if (ev.kind === 'note') setNotes((n) => [...n, String(ev.data.text)]);
      if (ev.kind === 'run_started') setLive({ standard: emptyLive(), keyboard: emptyLive() });
      setLive((s) => reduceLive(s, ev));
      if (ev.kind === 'status' && ['finished', 'error', 'cancelled'].includes(String(ev.data.status))) {
        es.close();
        void load();
      }
    };
    for (const k of ['run_started', 'agent_started', 'step_started', 'step_finished', 'action', 'frame', 'agent_finished', 'run_finished', 'status', 'note']) {
      es.addEventListener(k, handler as EventListener);
    }
    es.onerror = () => { es.close(); setTimeout(() => void load(), 1000); };
    return () => es.close();
  }, [active, runId, load]);

  if (error) return <ErrorBox error={error} />;
  if (!run) return <Loading label="Loading run" />;
  const report = run.report ?? null;
  const comparison = run.extra?.comparison;

  return (
    <article aria-labelledby="run-title">
      <div className="run-head">
        <div>
          <h1 id="run-title">{run.task.title}</h1>
          <p className="small muted">
            Run <span className="mono">{run.id}</span>{run.scenario_id && <> · scenario <span className="mono">{run.scenario_id}</span> · variant <span className="mono">{run.variant}</span></>}
            {run.kind === 'retest' && run.parent_id && <> · retest of <a href={`#/runs/${run.parent_id}`}>{run.parent_id}</a></>}
            {run.kind === 'workflow' && run.parent_id && <> · workflow of <a href={`#/explorations/${run.parent_id}`}>exploration {run.parent_id}</a></>} · started {fmtTime(run.created_at)}
          </p>
        </div>
        <div className="run-state">
          <ModeLabel mode={run.execution_mode} />
          <StatusText status={run.status} />
          {report && <VerdictBadge verdict={report.verdict} />}
          {active && <button onClick={() => api.cancel(run.id).catch(setError)}>Cancel run</button>}
        </div>
      </div>
      <p className="small">Objective: {run.task.objective}</p>
      <div aria-live="polite" className="sr-status">
        {active ? `Run ${run.status}` : report ? `Run finished. Verdict: ${report.verdict.replace('_', ' ')}` : ''}
      </div>
      {run.error && <ErrorBox error={`Engine error: ${run.error}`} />}
      {notes.length > 0 && active && <p className="small muted">{notes[notes.length - 1]}</p>}

      {report && (
        <div className={`verdict-box verdict-${report.verdict}`}>
          <strong><VerdictBadge verdict={report.verdict} /></strong> {report.verdict_reason}
        </div>
      )}
      {comparison && <ComparisonView c={comparison} />}

      <div className="panels">
        <AgentPanel title="Standard agent" policy="Mouse and keyboard." live={live.standard} trace={report?.standard} runId={run.id} />
        <AgentPanel title="Keyboard-only agent" policy="Keyboard only, enforced by the executor; mouse, script and programmatic focus are rejected." live={live.keyboard} trace={report?.keyboard} runId={run.id} />
      </div>

      {report && (
        <Tabs label="Results" active={tab} onChange={setTab} tabs={[
          { id: 'findings', label: `Findings (${report.findings.length})`, content: () => <FindingsView report={report} /> },
          { id: 'milestones', label: 'Milestones', content: () => <MilestoneTable report={report} /> },
          { id: 'trace', label: 'Keyboard trace', content: () => <TraceTable trace={report.keyboard} /> },
          { id: 'axe', label: `axe-core (${report.axe_summary.rules?.length ?? 0})`, content: () => <AxeView report={report} /> },
          { id: 'retest', label: 'Retest', content: () => <RetestView run={run} report={report} /> },
        ]} />
      )}
    </article>
  );
}

function MilestoneTable({ report }: { report: Report }) {
  const fd = report.first_divergence;
  return (
    <>
      {fd ? (
        <p><strong>First semantic divergence:</strong> milestone {Number(fd.index) + 1} “{String(fd.milestone)}” — standard: {String(fd.standard)}, keyboard: {String(fd.keyboard)}. {String(fd.message ?? '')}</p>
      ) : <p>No divergence between the agents' milestones.</p>}
      <table>
        <caption className="sr-only">Milestones by agent</caption>
        <thead><tr><th scope="col">#</th><th scope="col">Milestone</th><th scope="col">Standard</th><th scope="col">Keyboard-only</th><th scope="col">Evaluator value check (std / kb)</th></tr></thead>
        <tbody>
          {report.milestones.map((m) => (
            <tr key={m.index} className={fd && Number(fd.index) === m.index ? 'diverge' : undefined}>
              <td>{m.index + 1}</td><td>{m.label}</td><td>{m.standard}</td><td>{m.keyboard}</td>
              <td>{fmtBool(m.standard_verified)} / {fmtBool(m.keyboard_verified)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}

const fmtBool = (b?: boolean | null) => (b === true ? 'pass' : b === false ? 'fail' : 'n/a');

function TraceTable({ trace }: { trace: RunTrace }) {
  const rows = trace.actions.filter((a) => a.action.kind !== 'wait');
  const [limit, setLimit] = useState(150);
  return (
    <>
      <p className="small muted">{rows.length} input actions recorded ({trace.denials.length} denied by policy). Every action is replayable from this trace.</p>
      <table className="dense">
        <thead><tr><th scope="col">t (s)</th><th scope="col">Step</th><th scope="col">Action</th><th scope="col">Focus after</th></tr></thead>
        <tbody>
          {rows.slice(0, limit).map((a) => (
            <tr key={a.seq}><td>{a.t.toFixed(2)}</td><td>{a.step_index != null ? a.step_index + 1 : '—'}</td><td>{describeAction(a.action)}</td><td>{a.focus_label ?? '—'}</td></tr>
          ))}
        </tbody>
      </table>
      {rows.length > limit && <button onClick={() => setLimit(limit + 300)}>Show more actions</button>}
      {trace.denials.length > 0 && (
        <>
          <h4>Denied actions</h4>
          <ul>{trace.denials.map((d) => <li key={d.seq}>{JSON.stringify(d.action)} — {d.denied_reason}</li>)}</ul>
        </>
      )}
    </>
  );
}

function AxeView({ report }: { report: Report }) {
  const rules = report.axe_summary.rules ?? [];
  return (
    <>
      <p className="small muted">axe-core 4.10.3 ran in the standard agent's session at {report.axe_summary.states_scanned ?? 0} workflow states (initial page and after each completed step).</p>
      {rules.length === 0 ? <p>axe-core reported no violations at any scanned state.</p> : (
        <table>
          <thead><tr><th scope="col">Rule</th><th scope="col">Impact</th><th scope="col">Description</th><th scope="col">States</th></tr></thead>
          <tbody>{rules.map((r) => (
            <tr key={r.rule}><td><a href={r.helpUrl} target="_blank" rel="noreferrer">{r.rule}</a></td><td>{r.impact}</td><td>{r.help}</td><td>{r.states.length}</td></tr>
          ))}</tbody>
        </table>
      )}
    </>
  );
}

function RetestView({ run, report }: { run: RunRecord; report: Report }) {
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const canRetest = useMemo(() => run.status === 'finished', [run.status]);
  async function go() {
    setBusy(true);
    try {
      const { run_id } = await api.retest(run.id);
      navigate(`/runs/${run_id}`);
    } catch (e) {
      setError(e);
      setBusy(false);
    }
  }
  return (
    <div>
      <p>
        Retest re-runs the original target to confirm the barrier reproduces, then runs the identical task against the repaired
        target {run.scenario_id ? '(the scenario\'s fixed variant)' : '(the same URL, after you deploy a fix to your test environment)'} and compares the two.
        A remediation is only reported as verified when that comparison passes.
      </p>
      {report.verdict !== 'barrier_confirmed' && <p className="small muted">This run has no confirmed barrier; a retest will still compare outcomes.</p>}
      <ErrorBox error={error} />
      <button className="primary" onClick={go} disabled={!canRetest || busy}>{busy ? 'Starting…' : 'Retest against repaired version'}</button>
    </div>
  );
}

function ComparisonView({ c }: { c: Comparison }) {
  const yn = (b: boolean | null) => (b === null ? 'n/a' : b ? 'Yes' : 'No');
  return (
    <section className={`comparison ${c.verified_fix ? 'ok' : 'bad'}`} aria-labelledby="cmp-title">
      <h2 id="cmp-title">Repair verification</h2>
      <p><strong>{c.summary}</strong></p>
      <table>
        <thead><tr><th scope="col"><span className="sr-only">Stage</span></th><th scope="col">Run</th><th scope="col">Verdict</th><th scope="col">Standard</th><th scope="col">Keyboard-only</th></tr></thead>
        <tbody>
          <tr><th scope="row">Original</th><td><a href={`#/runs/${c.original.run_id}`}>{c.original.variant ?? c.original.run_id}</a></td><td><VerdictBadge verdict={c.original.verdict} /></td><td>{c.original.standard}</td><td>{c.original.keyboard}</td></tr>
          {c.reproduction && <tr><th scope="row">Reproduction</th><td>{c.reproduction.variant}</td><td><VerdictBadge verdict={c.reproduction.verdict} /></td><td>{c.reproduction.standard}</td><td>{c.reproduction.keyboard}</td></tr>}
          <tr><th scope="row">Repaired</th><td>{c.repaired.variant ?? 'same URL'}</td><td><VerdictBadge verdict={c.repaired.verdict} /></td><td>{c.repaired.standard}</td><td>{c.repaired.keyboard}</td></tr>
        </tbody>
      </table>
      <dl className="kv">
        <KeyVal k="Original barrier reproduced">{yn(c.barrier_reproduced)}</KeyVal>
        <KeyVal k="Repair resolved the barrier">{yn(c.barrier_resolved)}</KeyVal>
        <KeyVal k="Regressions">{c.regressions.length === 0 ? 'None detected in tested milestones' : c.regressions.map((r) => `${r.mode}: ${r.milestone} (${r.before} → ${r.after})`).join('; ')}</KeyVal>
        <KeyVal k="New blocking barriers">{c.new_barriers.length === 0 ? 'None' : c.new_barriers.map((b) => b.title).join('; ')}</KeyVal>
        <KeyVal k="Non-blocking issues resolved">{c.resolved_non_blocking_issues.length ? c.resolved_non_blocking_issues.join(', ') : 'None'}</KeyVal>
      </dl>
    </section>
  );
}
