import { useCallback, useEffect, useMemo, useState } from 'react';
import { api } from '../api';
import { ErrorBox, Loading, StatusText, VerdictBadge, fmtTime, verdictLabel } from '../components/common';
import { Tabs } from '../components/Tabs';
import { AccessGraph, GraphTables, StateDetails } from '../components/AccessGraph';
import { JourneyDetails, JourneyList, JourneyMap } from '../components/JourneyMap';
import { usd } from './Explore';
import type { CostSummary, Coverage, ExplorationRecord, ExplorationResult, Rehearsal, WorkflowResult } from '../types';

export const PHASES = ['crawl', 'perceive', 'discover', 'test', 'alternatives', 'impact', 'repair', 'done'] as const;
const PHASE_LABEL: Record<string, string> = {
  crawl: 'Crawl and build graph', perceive: 'Visual naming', discover: 'AI workflow discovery', test: 'Differential testing', alternatives: 'Accessible alternatives',
  impact: 'Impact', repair: 'Sandboxed repairs', done: 'Done',
};

interface LogEntry { seq: number; text: string }

/** Turns a server event into one human-readable activity line (or null to skip it). */
export function describeEvent(kind: string, d: Record<string, any>): string | null {
  switch (kind) {
    case 'phase': return `Phase: ${PHASE_LABEL[d.phase] ?? d.phase}`;
    case 'crawl_state': return `Found state ${d.id}: ${d.title || d.url}`;
    case 'crawl_edge': return d.keyboard_ok ? null : `Transition “${d.label}” (${d.source} → ${d.target}) fails with the keyboard`;
    case 'workflows': return `Model proposed ${d.count} valid workflow(s)${d.rejected ? `, ${d.rejected} proposal(s) rejected by validation` : ''}`;
    case 'workflow_run': return `Running ${d.kind} differential test for ${d.workflow_id}`;
    case 'workflow_result': return `${d.workflow?.name}: ${verdictLabel(d.verdict)}${d.confirmed ? ' (reproduced on repeat)' : ''}`;
    case 'repair': return `Overlay repair for ${d.workflow_id}: ${d.repair?.verified ? 'verified' : 'not verified'}`;
    case 'source_repair': return `Source patch for ${d.workflow_id}: ${d.verified ? 'verified on a patched copy' : 'not verified'}`;
    case 'note': return String(d.text ?? '');
    case 'status': return `Status: ${d.status}${d.error ? ` (${d.error})` : ''}`;
    default: return null;
  }
}

export function CostMeter({ cost, live }: { cost?: CostSummary | null; live?: boolean }) {
  if (!cost) return <p className="muted small">No model calls yet.</p>;
  const cap = cost.max_usd;
  return (
    <div className="cost-meter" aria-live={live ? 'off' : undefined}>
      <dl className="kv">
        <dt>Model calls</dt><dd>{cost.calls} ({cost.cached_calls} from cache{cost.failed_calls ? `, ${cost.failed_calls} failed` : ''})</dd>
        <dt>Tokens</dt><dd>{cost.input_tokens.toLocaleString()} in / {cost.output_tokens.toLocaleString()} out</dd>
        <dt>Cost</dt><dd>{usd(cost.cost_usd, 5)} <span className="muted small">(reported by the provider)</span></dd>
        {cap ? <><dt>Spending limit</dt><dd>{usd(cap, 2)} <meter min={0} max={cap} value={Math.min(cost.cost_usd, cap)} aria-label="Share of spending limit used" /></dd></> : null}
        <dt>Models</dt><dd className="mono">{cost.models.join(', ') || '—'}</dd>
      </dl>
    </div>
  );
}

function Impact({ impact }: { impact?: Record<string, any> }) {
  if (!impact) return <p className="muted">Impact is computed after testing.</p>;
  const lost = impact.lost_workflows ?? [];
  const degraded = impact.degraded_workflows ?? [];
  const viaAlt = impact.available_via_alternative ?? [];
  const choices = impact.unavailable_choices ?? [];
  const unreach = impact.keyboard_unreachable_states ?? [];
  return (
    <section aria-labelledby="impact-h">
      <h2 id="impact-h">Impact on keyboard-only users</h2>
      <ul className="stat-tiles">
        <li><strong>{impact.barriers_confirmed}</strong> confirmed barrier(s) in {impact.workflows_discovered} workflow(s)</li>
        <li><strong>{lost.length}</strong> workflow(s) lost (no keyboard route)</li>
        <li><strong>{degraded.length}</strong> degraded (alternative loses choices)</li>
        <li><strong>{impact.unavailable_choice_count}</strong> choice(s) unavailable</li>
        <li><strong>{usd(impact.additional_cost_usd, 2)}</strong> additional cost on alternatives</li>
        <li><strong>{impact.mean_keyboard_effort_ratio ?? '—'}×</strong> mean keyboard effort vs. pointer</li>
      </ul>
      {lost.length > 0 && <><h3>Lost functionality</h3><ul>{lost.map((l: any) => <li key={l.workflow_id ?? l.workflow}>{l.workflow}{l.reason ? ` — ${l.reason}` : ''}</li>)}</ul></>}
      {degraded.length > 0 && <><h3>Degraded: an alternative exists but changes the outcome</h3>
        <ul>{degraded.map((d: any) => <li key={d.workflow}>{d.workflow} → {d.alternative}: lost {d.lost_values?.join(', ') || 'values'}{d.extra_cost_usd ? `, extra ${usd(d.extra_cost_usd, 2)}` : ''}</li>)}</ul></>}
      {viaAlt.length > 0 && <><h3>Available via an accessible alternative</h3>
        <ul>{viaAlt.map((d: any) => <li key={d.workflow}>{d.workflow} → {d.alternative} (effort ×{d.effort_ratio ?? '—'}{d.extra_cost_usd ? `, extra ${usd(d.extra_cost_usd, 2)}` : ''})</li>)}</ul></>}
      {choices.length > 0 && <><h3>Unavailable choices</h3>
        <ul>{choices.map((c: any) => <li key={c.workflow + c.control}>{c.workflow}: “{c.control}” — {c.options.join(', ')}</li>)}</ul></>}
      {unreach.length > 0 && <><h3>States a keyboard user cannot reach</h3>
        <ul>{unreach.map((s: any) => <li key={s.id}>{s.id}: {s.title} <span className="mono small">{s.path}</span></li>)}</ul></>}
      <p className="small muted">{impact.cost_note}. Effort ratio = keyboard actions ÷ pointer actions for the same outcome.</p>
    </section>
  );
}

function RepairView({ eid, w, level = 3 }: { eid: string; w: WorkflowResult; level?: 3 | 4 }) {
  const r = w.repair;
  if (!r) return null;
  const H = level === 3 ? 'h3' : 'h4';
  const H2 = level === 3 ? 'h4' : 'h5';
  return (
    <section className={`comparison ${r.verified ? 'ok' : 'bad'}`} aria-label={`Repair for ${w.workflow.name}`}>
      <H>Sandboxed repair{level === 3 ? ` for ${w.workflow.name}` : ''}: {r.verified ? 'verified' : 'not verified'}</H>
      {(r.before_run_id || w.run_id) ? (
        <p className="small">
          Before: <a href={`#/runs/${r.before_run_id ?? w.run_id}`}>run {r.before_run_id ?? w.run_id}</a>
          {r.after_run_id && <> · After: <a href={`#/runs/${r.after_run_id}`}>run {r.after_run_id}</a></>}
        </p>
      ) : r.check ? <p className="small">Checked by the {r.check}{r.page_scope ? `, overlay applied on ${r.page_scope} only` : ''}.</p> : null}
      {r.skipped && <p className="small warn">Not attempted: {r.skipped}</p>}
      {r.transform_description && <p className="small">{r.transform_description}</p>}
      <ol className="small">
        {(r.attempts ?? []).map((a) => (
          <li key={a.attempt}>
            {(a.specs ?? (a.spec ? [a.spec] : [])).map((s) => `${s.transform} on ${s.selector}`).join(' + ') || 'no valid spec'}
            {' — '}{a.error ? <span className="warn">{a.error}</span> : a.probe
              ? <>{a.probe.passed ? 'probe passed' : 'probe failed'}: {a.probe.pointer}{a.probe.note ? `; keyboard: ${a.probe.note}` : ''}
                {a.probe.tab_stops ? `; tab stops: ${a.probe.tab_stops.note}` : ''}</>
              : <>{verdictLabel(a.verdict)}{a.verdict_reason ? `: ${a.verdict_reason}` : ''}</>}
            {a.regression_sweep && a.regression_sweep.length > 0 && (
              <span className="muted"> · regression sweep: {a.regression_sweep.filter((s) => s.regressed).length} regressed of {a.regression_sweep.length}</span>
            )}
            {a.sweep_caveats && (
              <span className="warn"> · {a.sweep_caveats.not_attributable} of {a.sweep_caveats.swept} swept task(s) also failed without the overlay (not counted either way)
                {a.sweep_caveats.passed_on_second_run ? `; ${a.sweep_caveats.passed_on_second_run} passed only on a second run with it` : ''}</span>
            )}
            {a.sweep_inconclusive && <span className="warn"> · sweep inconclusive: {a.sweep_inconclusive}</span>}
            {a.rationale && <div className="muted">Model rationale: {a.rationale}</div>}
          </li>
        ))}
      </ol>
      {r.source_patch && <><H2>Suggested source change</H2><p className="small">{r.source_patch}</p></>}
      {w.regression_test && (
        <p className="small"><a href={api.regressionTestUrl(eid, w.regression_test.filename)} download>Download regression test {w.regression_test.filename}</a></p>
      )}
    </section>
  );
}

const STATUS_LABEL: Record<string, string> = {
  confirmed_barrier: 'Confirmed barrier (reproduced)', partially_accessible: 'Partially accessible (some outcomes blocked)',
  accessible: 'Accessible (tested plan and outcomes)', accessible_via_equivalent: 'Accessible through an equivalent control',
  unexplored: 'Unexplored', inconclusive: 'Inconclusive',
};

function budgetLine(c: Coverage): string {
  const b = c.budget;
  if (!b || b.cost_ceiling_usd == null) return '';
  const hit = b.ceilings_hit && b.ceilings_hit.length ? '; ceilings reached: ' + b.ceilings_hit.join(', ') : '; no ceiling reached';
  return ' Budget: ' + (b.states ?? '?') + ' of ' + (b.state_ceiling ?? '?') + ' states, AI cost $' + (b.cost_usd ?? 0).toFixed(4)
    + ' of $' + b.cost_ceiling_usd.toFixed(3) + hit + '.';
}

export function CoverageView({ c }: { c: Coverage }) {
  const counts = c.workflow_status_counts ?? {};
  return (
    <div>
      <h2>Coverage and confidence</h2>
      <p className="small">{c.note}</p>
      <table className="dense">
        <caption>What this exploration established</caption>
        <thead><tr><th scope="col">Category</th><th scope="col">Count</th></tr></thead>
        <tbody>
          <tr><th scope="row">Confirmed barriers (reproduced)</th><td>{counts.confirmed_barrier ?? 0}</td></tr>
          <tr><th scope="row">Partially accessible (some outcomes blocked)</th><td>{counts.partially_accessible ?? 0}</td></tr>
          <tr><th scope="row">Pages or states unreachable with the keyboard</th><td>{c.keyboard_unreachable.length}</td></tr>
          <tr><th scope="row">Accessible (tested plan and outcomes only)</th><td>{counts.accessible ?? 0}</td></tr>
          <tr><th scope="row">Accessible through an equivalent control</th><td>{counts.accessible_via_equivalent ?? 0}</td></tr>
          <tr><th scope="row">Inconclusive (tested, no attributable verdict)</th><td>{counts.inconclusive ?? 0}</td></tr>
          <tr><th scope="row">Unexplored tasks (budget, not proposed, rehearsal failed)</th><td>{counts.unexplored ?? 0}</td></tr>
          <tr><th scope="row">States that may hold a task but were not tested</th><td>{c.untested_task_states.length}</td></tr>
          <tr><th scope="row">Branches not explored (limits or safety policy)</th><td>{c.unexplored_branches}</td></tr>
          <tr><th scope="row">Candidate controls probed</th><td>{c.candidates_probed ?? 0} of {c.candidates ?? 0}{c.probed_ratio != null ? ` (${Math.round(c.probed_ratio * 100)}%)` : ''}</td></tr>
        </tbody>
      </table>
      <p className="small">Crawl: {c.crawl}.{budgetLine(c)}</p>
      {c.workflows.length > 0 && (
        <table className="dense">
          <caption>Workflow status</caption>
          <thead><tr><th scope="col">Workflow</th><th scope="col">State</th><th scope="col">Status</th><th scope="col">Confidence</th><th scope="col">Why</th></tr></thead>
          <tbody>{c.workflows.map((w) => (
            <tr key={w.id}><th scope="row">{w.name}</th><td>{w.state}</td><td>{STATUS_LABEL[w.status] ?? w.status}</td><td>{w.confidence}</td><td className="small">{w.reason}</td></tr>
          ))}</tbody>
        </table>
      )}
      {c.keyboard_unreachable.length > 0 && (<>
        <h3>Unreachable with the keyboard</h3>
        <ul className="small">{c.keyboard_unreachable.map((u) => <li key={u.state}>{u.state} <span className="mono">{u.path}</span>{u.reveal ? ` (after “${u.reveal}”)` : ''}: {u.evidence}</li>)}</ul>
      </>)}
      {c.untested_task_states.length > 0 && (<>
        <h3>Not tested</h3>
        <ul className="small">{c.untested_task_states.map((u) => <li key={u.state}>{u.state} <span className="mono">{u.path}</span>: {u.why}</li>)}</ul>
      </>)}
      {c.untested_pointer_only_controls.length > 0 && (<>
        <h3>Pointer-only controls not covered by a tested workflow</h3>
        <ul className="small">{c.untested_pointer_only_controls.map((u, i) => <li key={i}>{u.state}: “{u.label}” — {u.note}</li>)}</ul>
      </>)}
      {Object.keys(c.unexplored_by_reason).length > 0 && (<>
        <h3>Unexplored branches by reason</h3>
        <ul className="small">{Object.entries(c.unexplored_by_reason).map(([k, v]) => <li key={k}>{k || 'unspecified'}: {v}</li>)}</ul>
      </>)}
    </div>
  );
}

function SourceRepairView({ w }: { w: WorkflowResult }) {
  const r = w.source_repair;
  if (!r || !r.available) return null;
  return (
    <section className={`comparison ${r.verified ? 'ok' : 'bad'}`} aria-label={`Source repair for ${w.workflow.name}`}>
      <h4>Source patch{r.file ? <> to <span className="mono">{r.file}</span></> : null}: {r.verified ? 'verified on a patched copy' : 'not verified'}</h4>
      <p className="small muted">Structured edits applied to a temporary copy of the source, served locally, and re-run with both agents and a
        regression sweep. This is separate from the overlay result above: an overlay that verifies does not prove a source patch works.</p>
      <ol className="small">{r.attempts.map((a) => (
        <li key={a.attempt}>{(a.edits ?? []).map((e) => e.op + ' ' + (e.selector ?? e.container ?? '')).join('; ') || 'no valid edits'}
          {' — '}{a.error ? <span className="warn">{a.error}</span> : <>{verdictLabel(a.verdict)}{a.run_id && <> (<a href={`#/runs/${a.run_id}`}>run</a>)</>}</>}
        </li>))}
      </ol>
      {(r.diff || r.attempts.some((a) => a.diff)) && (
        <details><summary>Unified diff</summary><pre className="mono small">{r.diff ?? [...r.attempts].reverse().find((a) => a.diff)?.diff}</pre></details>
      )}
    </section>
  );
}

export function RehearsalView({ r }: { r: Rehearsal }) {
  return (
    <details>
      <summary>How the AI did the task ({r.turns.length} turns, {r.completed ? 'completed' : 'not completed'})</summary>
      <p className="small muted">
        The AI operator performed the task once with a mouse and keyboard, saw what each action changed, and adapted.
        Its successful actions became the plan both agents replay. This rehearsal is not evidence of a barrier: only the
        replay by the two deterministic agents is.{r.minimised ? ' Steps nothing depended on were left out of the plan.' : ''}
      </p>
      <ol className="steps">
        {r.turns.map((t) => (
          <li key={t.n}>
            <span className="mono">{t.tool}</span>{' '}
            {Object.entries(t.args).filter(([k]) => k !== 'id' && k !== 'to').map(([k, v]) => `${k}: ${String(v)}`).join(', ')}
            {' → '}{t.status === 'ok' ? t.effect : `${t.status}: ${t.message}`}
            {t.thought && <span className="muted"> ({t.thought})</span>}
          </li>
        ))}
      </ol>
      <p className="small">{r.reason}</p>
    </details>
  );
}

function WorkflowCard({ eid, w }: { eid: string; w: WorkflowResult }) {
  const alt = w.alternative;
  return (
    <article className={`finding ${w.confirmed ? 'sev-critical' : w.verdict === 'inconclusive' ? 'sev-moderate' : ''}`} aria-labelledby={`wf-${w.workflow.id}`}>
      <header>
        <h3 id={`wf-${w.workflow.id}`}>{w.workflow.name}</h3>
        <VerdictBadge verdict={w.verdict} />
        {w.confirmed && <span className="tag strong">reproduced on repeat</span>}
        <span className="tag">state {w.workflow.state}</span>
      </header>
      <p className="small muted">{w.workflow.goal}</p>
      <p className="small">{w.verdict_reason}</p>
      <details>
        <summary>AI-proposed plan ({w.workflow.steps.length} steps){w.original_workflow ? ' — revised after investigation' : ''}</summary>
        <ol className="steps">{w.workflow.steps.map((s, i) => <li key={i}>{s.action} <span className="target">{s.target}</span>{s.context ? ` in “${s.context}”` : ''}{s.value ? ` = “${s.value}”` : ''}</li>)}</ol>
      </details>
      {w.rehearsal && <RehearsalView r={w.rehearsal} />}
      <p className="small">
        Runs: {w.attempts.map((a, i) => <span key={a.run_id}>{i > 0 && ', '}<a href={`#/runs/${a.run_id}`}>{a.kind}</a> ({verdictLabel(a.verdict)})</span>)}
      </p>
      {w.investigation && (
        <p className="small"><strong>AI investigation:</strong> {w.investigation.diagnosis.replace(/_/g, ' ')} — {w.investigation.rationale}
          {w.investigation.revised ? ' The revised plan was re-run for both agents.' : ''}</p>
      )}
      {w.findings.filter((f) => f.blocking).length > 0 && (
        <ul className="small">{w.findings.filter((f) => f.blocking).map((f) => <li key={f.id}>{f.title}{f.element ? <> on <span className="mono">{f.element}</span></> : null}{f.wcag?.length ? ` (WCAG ${f.wcag.join(', ')})` : ''}</li>)}</ul>
      )}
      {w.confirmed && (
        <div className="small">
          <strong>Accessible alternative:</strong>{' '}
          {alt && alt.workflow_name ? (
            <>{alt.workflow_name} — {alt.keyboard_completed ? 'completed with the keyboard' : 'not completed with the keyboard'}
              {alt.outcome && <>; outcome {alt.outcome.outcome_preserved ? 'preserved' : `changed (lost: ${(alt.outcome.lost ?? []).join(', ') || '—'})`}</>}
              {alt.extra_cost_usd ? `; extra cost ${usd(alt.extra_cost_usd, 2)}` : ''}{alt.effort_ratio ? `; effort ×${alt.effort_ratio}` : ''}
              {alt.run_id && <> (<a href={`#/runs/${alt.run_id}`}>run</a>)</>}</>
          ) : <>none found{w.alternative_search?.rationale ? ` — ${w.alternative_search.rationale}` : ''}</>}
        </div>
      )}
      <RepairView eid={eid} w={w} level={4} />
      <SourceRepairView w={w} />
    </article>
  );
}

export function ExplorationPage({ id }: { id: string }) {
  const [exp, setExp] = useState<ExplorationRecord | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [log, setLog] = useState<LogEntry[]>([]);
  const [liveCost, setLiveCost] = useState<CostSummary | null>(null);
  const [tab, setTab] = useState<string | null>(null); // null: the journey map when the run has one, else the overview
  const [sel, setSel] = useState('S0');
  const [jsel, setJsel] = useState('S0');
  const [announce, setAnnounce] = useState('');

  const load = useCallback(async () => {
    try {
      setExp(await api.exploration(id));
    } catch (e) {
      setError(e);
    }
  }, [id]);

  useEffect(() => { void load(); }, [load]);
  const active = !!exp && ['queued', 'running'].includes(exp.status);

  useEffect(() => {
    if (!active) return;
    const es = new EventSource(`/api/explorations/${encodeURIComponent(id)}/events`);
    const handler = (msg: MessageEvent) => {
      const ev = JSON.parse(msg.data) as { seq: number; kind: string; data: Record<string, any> };
      const text = describeEvent(ev.kind, ev.data);
      if (text) setLog((l) => (l.some((x) => x.seq === ev.seq) ? l : [...l, { seq: ev.seq, text }].slice(-200)));
      if (ev.kind === 'llm_call' && ev.data.totals) setLiveCost(ev.data.totals as CostSummary);
      if (ev.kind === 'phase') { setAnnounce(`Phase: ${PHASE_LABEL[ev.data.phase] ?? ev.data.phase}`); void load(); }
      if (ev.kind === 'workflow_result' || ev.kind === 'repair' || ev.kind === 'source_repair') void load();
      if (ev.kind === 'status' && ['finished', 'error', 'cancelled'].includes(String(ev.data.status))) {
        setAnnounce(`Exploration ${ev.data.status}`);
        es.close();
        void load();
      }
    };
    for (const k of ['phase', 'crawl_state', 'crawl_edge', 'workflows', 'workflow_run', 'workflow_result', 'llm_call', 'repair', 'source_repair', 'note', 'status']) {
      es.addEventListener(k, handler as EventListener);
    }
    es.onerror = () => { es.close(); setTimeout(() => void load(), 1500); };
    return () => es.close();
  }, [active, id, load]);

  const res: ExplorationResult = exp?.result ?? {};
  const graph = res.graph;
  const workflows = res.workflows ?? [];
  const verdictByState = useMemo(() => {
    const m: Record<string, string> = {};
    for (const w of workflows) {
      if (w.confirmed) m[w.workflow.state] = 'barrier_confirmed';
      else if (!m[w.workflow.state]) m[w.workflow.state] = w.verdict;
    }
    return m;
  }, [workflows]);

  if (error && !exp) return <ErrorBox error={error} />;
  if (!exp) return <Loading label="Loading exploration" />;
  const cost = liveCost && active ? liveCost : res.cost;
  const phaseIdx = PHASES.indexOf((exp.phase ?? 'crawl') as typeof PHASES[number]);
  const repaired = workflows.filter((w) => w.repair);

  return (
    <article aria-labelledby="exp-title">
      <div className="run-head">
        <div>
          <h1 id="exp-title">Exploration of <span className="mono">{exp.start_url.replace(/^https?:\/\/[^/]+/, '')}</span></h1>
          <p className="small muted">Exploration <span className="mono">{exp.id}</span> · started {fmtTime(exp.created_at)}
            {res.duration_s ? ` · ${res.duration_s}s` : ''}</p>
        </div>
        <div className="run-state">
          <span className="tag">AI-proposed workflows, deterministic verdicts</span>
          <StatusText status={exp.status} />
          {active && <button onClick={() => api.cancelExploration(exp.id).catch(setError)}>Cancel exploration</button>}
        </div>
      </div>
      <p className="sr-status" role="status">{announce}</p>
      <ErrorBox error={exp.error} />
      <ErrorBox error={error} />

      <ol className="phases" aria-label="Pipeline phases">
        {PHASES.map((p, i) => (
          <li key={p} className={i < phaseIdx || exp.phase === 'done' ? 'done' : i === phaseIdx && active ? 'current' : ''}
            aria-current={i === phaseIdx && active ? 'step' : undefined}>
            {PHASE_LABEL[p]}
          </li>
        ))}
      </ol>

      <Tabs label="Exploration views" active={tab ?? (res.journey && res.journey.nodes.length > 0 ? 'journey' : 'overview')}
        onChange={setTab} tabs={[
        { id: 'journey', label: 'Journey map', content: () => res.journey && res.journey.nodes.length > 0 ? (
          <div>
            <p className="small">
              What a keyboard-only user can do on this site. Red means a confirmed barrier, reproduced on a repeat run;
              a single observation is never shown as red. Select a node for the evidence and the verified fix.
            </p>
            <JourneyMap journey={res.journey} selected={jsel} onSelect={setJsel} />
            <JourneyDetails node={res.journey.nodes.find((n) => n.id === jsel) ?? res.journey.nodes[0]} explorationId={exp.id} />
            <h3>All pages and tasks</h3>
            <JourneyList journey={res.journey} />
          </div>
        ) : <p className="muted">{active ? 'The journey map is drawn when the exploration finishes.' : 'No journey map for this exploration (it was run before the map existed).'}</p> },
        { id: 'overview', label: 'Overview', content: () => (
          <div className="overview-grid">
            <div>
              {res.summary ? (
                <p>
                  {res.summary.states} states and {res.summary.edges} transitions crawled; {res.summary.workflows} workflows tested;{' '}
                  <strong>{res.summary.barriers_confirmed} barrier(s) confirmed</strong>; {res.summary.repairs_verified} overlay repair(s) verified in the sandbox
                  {res.summary.source_repairs_verified != null ? `; ${res.summary.source_repairs_verified} source patch(es) verified on a patched copy` : ''}.
                  {res.coverage ? ` ${res.coverage.untested_task_states.length} state(s) not tested and ${res.coverage.unexplored_branches} branch(es) not explored — see Coverage.` : ''}
                  {res.summary.cancelled ? ' The exploration was cancelled; results are partial.' : ''}
                </p>
              ) : active ? <p className="muted">Running — results appear as each phase completes.</p> : null}
              <Impact impact={res.impact} />
              {(res.rejected_proposals?.length ?? 0) > 0 && (
                <details>
                  <summary>{res.rejected_proposals!.length} model proposal(s) rejected by validation</summary>
                  <ul className="small">{res.rejected_proposals!.map((r, i) => <li key={i}>{r}</li>)}</ul>
                </details>
              )}
            </div>
            <aside aria-labelledby="cost-h">
              <h2 id="cost-h">AI usage</h2>
              <CostMeter cost={cost} live={active} />
              <h3>Activity</h3>
              {log.length === 0 ? <p className="small muted">{active ? 'Waiting for events…' : 'Live activity is shown while an exploration runs.'}</p> : (
                <ol className="activity small">{log.slice(-60).map((l) => <li key={l.seq}>{l.text}</li>)}</ol>
              )}
            </aside>
          </div>
        ) },
        { id: 'graph', label: 'Accessibility graph', content: () => graph ? (
          <div>
            <p className="small muted">
              {graph.stats?.keyboard_unreachable_states?.length ?? 0} of {graph.states.length} states cannot be reached with the keyboard;{' '}
              {graph.stats?.edges_keyboard_failed ?? 0} of {graph.edges.length} transitions fail with the keyboard.
              {graph.truncated ? ' The crawl hit its limits; the graph is partial.' : ''}
            </p>
            <div className="graph-layout">
              <AccessGraph graph={graph} selected={sel} onSelect={setSel} verdictFor={(s) => verdictByState[s]} />
              <StateDetails graph={graph} stateId={sel}
                workflows={workflows.filter((w) => w.workflow.state === sel).map((w) => ({ id: w.workflow.id, name: w.workflow.name, verdict: w.verdict }))} />
            </div>
            <details>
              <summary>Table view of the graph</summary>
              <GraphTables graph={graph} />
            </details>
          </div>
        ) : <p className="muted">The graph is available after the crawl phase.</p> },
        { id: 'coverage', label: 'Coverage', content: () => res.coverage
          ? <CoverageView c={res.coverage} />
          : <p className="muted">Coverage is available when the exploration finishes.</p> },
        { id: 'workflows', label: `Workflows (${workflows.length})`, content: () => workflows.length === 0
          ? <p className="muted">{active ? 'Workflows appear once they have been tested.' : 'No workflows were tested.'}</p>
          : <div><h2>Tested workflows</h2>{workflows.map((w) => <WorkflowCard key={w.workflow.id} eid={exp.id} w={w} />)}</div> },
        { id: 'repairs', label: `Repairs (${repaired.length})`, content: () => repaired.length === 0
          ? <p className="muted">No repairs attempted. Repairs are attempted only for barriers confirmed on a repeat run.</p>
          : (
            <div>
              <h2>Repairs, before and after</h2>
              <p className="small muted">
                Repairs are chosen by the model from a fixed catalog of vetted transforms (it supplies only a selector and parameters,
                never code), injected into isolated browser contexts only, and counted as verified only if the barrier is gone, the
                pointer path still works, and every previously passing workflow still passes. Where the page source is available
                locally, a structured source patch is also tested on a temporary copy; that result is reported separately (an overlay
                that verifies is not proof that a source change works).
              </p>
              <table className="dense">
                <caption className="sr-only">Before and after repair</caption>
                <thead><tr><th scope="col">Workflow</th><th scope="col">Before</th><th scope="col">Repair</th><th scope="col">After</th><th scope="col">Overlay verified</th><th scope="col">Source patch</th></tr></thead>
                <tbody>
                  {repaired.map((w) => {
                    const last = [...(w.repair!.attempts ?? [])].reverse().find((a) => a.verdict || a.probe);
                    return (
                      <tr key={w.workflow.id}>
                        <th scope="row">{w.workflow.name}</th>
                        <td><a href={`#/runs/${w.run_id}`}>{verdictLabel(w.verdict)}</a></td>
                        <td>{(w.repair!.spec ? [w.repair!.spec] : last?.specs ?? []).map((s: any) => `${s.transform} (${s.selector})`).join(' + ') || '—'}</td>
                        <td>{last?.run_id ? <a href={`#/runs/${last.run_id}`}>{verdictLabel(last.verdict)}</a>
                          : last?.probe ? (last.probe.passed ? 'probe passed' : 'probe failed') : '—'}</td>
                        <td>{w.repair!.verified ? 'Yes' : 'No'}{(() => {
                          const c = [...(w.repair!.attempts ?? [])].reverse().find((a) => a.verified)?.sweep_caveats;
                          return c ? ` (sweep: ${c.not_attributable} of ${c.swept} not attributable, ${c.passed_on_second_run} passed on a second run)` : '';
                        })()}</td>
                        <td>{!w.source_repair?.available ? 'source not available' : w.source_repair.verified ? 'verified on a patched copy' : 'not verified'}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              {repaired.map((w) => <div key={w.workflow.id}><RepairView eid={exp.id} w={w} level={3} /><SourceRepairView w={w} /></div>)}
            </div>
          ) },
        { id: 'ai', label: 'AI calls', content: () => (
          <div>
            <h2>Model usage</h2>
            <CostMeter cost={cost} />
            {cost && Object.keys(cost.by_purpose).length > 0 && (
              <table className="dense">
                <caption>Model usage by purpose</caption>
                <thead><tr><th scope="col">Purpose</th><th scope="col">Calls</th><th scope="col">Cached</th><th scope="col">Tokens in</th><th scope="col">Tokens out</th><th scope="col">Cost</th></tr></thead>
                <tbody>
                  {Object.entries(cost.by_purpose).map(([p, v]) => (
                    <tr key={p}><th scope="row">{p}</th><td>{v.calls}</td><td>{v.cached}</td><td>{v.input_tokens}</td><td>{v.output_tokens}</td><td>{usd(v.cost_usd, 5)}</td></tr>
                  ))}
                </tbody>
              </table>
            )}
            <p className="small muted">
              The crawl, the tab sweeps, both agents, the verifier and the verdict are deterministic and make no model calls. The model
              is called once per page state with form fields (discovery), once per inconclusive workflow (investigation), once per
              confirmed barrier for the alternative search, and up to three times per confirmed barrier for repairs. Identical prompts are
              answered from a local cache.
            </p>
          </div>
        ) },
      ]} />
    </article>
  );
}
