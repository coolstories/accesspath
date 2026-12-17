import { useEffect, useState } from 'react';
import { api } from '../api';
import { ErrorBox, Loading, VerdictBadge, fmtTime } from '../components/common';

const pct = (v: unknown) => (typeof v === 'number' ? `${(v * 100).toFixed(1)}%` : '—');
const num = (v: unknown, d = 2) => (typeof v === 'number' ? v.toFixed(d) : '—');

function ExploreRun({ data }: { data: Record<string, any> }) {
  const splits = Object.entries(data.metrics as Record<string, any>).filter(([k, m]) => k !== 'all' && m && m.explorations);
  return (
    <section aria-label={data.label}>
      <h3>{data.label}</h3>
      <p className="small muted">
        Measured {fmtTime(data.finished_at)} · {data.repeat} repetition(s) per portal · model response cache {data.cache ? 'on' : 'off'}.
      </p>
      <table>
        <caption className="sr-only">{data.label}: metrics</caption>
        <thead><tr><th scope="col">Metric</th>{splits.map(([k]) => <th scope="col" key={k}>{k}</th>)}</tr></thead>
        <tbody>
          <tr><th scope="row">Explorations (errors)</th>{splits.map(([k, m]) => <td key={k}>{m.explorations} ({m.errors})</td>)}</tr>
          <tr><th scope="row">Workflow-page discovery recall / precision</th>{splits.map(([k, m]) => <td key={k}>{pct(m.discovery_recall)} / {pct(m.discovery_precision)}</td>)}</tr>
          <tr><th scope="row">Barrier TP / FP / FN / TN</th>{splits.map(([k, m]) => <td key={k}>{m.barrier.tp} / {m.barrier.fp} / {m.barrier.fn} / {m.barrier.tn}</td>)}</tr>
          <tr><th scope="row">Barrier precision / recall</th>{splits.map(([k, m]) => <td key={k}>{pct(m.barrier.precision)} / {pct(m.barrier.recall)}</td>)}</tr>
          <tr><th scope="row">Keyboard-unreachable pages TP / FP / FN</th>{splits.map(([k, m]) => <td key={k}>{m.unreachable.tp} / {m.unreachable.fp} / {m.unreachable.fn}</td>)}</tr>
          <tr><th scope="row">Alternatives correct</th>{splits.map(([k, m]) => <td key={k}>{m.alternatives_correct}</td>)}</tr>
          <tr><th scope="row">Repairs verified (of confirmed barriers)</th>{splits.map(([k, m]) => <td key={k}>{m.repairs_verified}</td>)}</tr>
          <tr><th scope="row">Model calls / cost (USD, provider-reported)</th>{splits.map(([k, m]) => <td key={k}>{m.llm_calls} / ${num(m.llm_cost_usd, 4)}</td>)}</tr>
          <tr><th scope="row">Mean wall time per exploration</th>{splits.map(([k, m]) => <td key={k}>{num(m.mean_duration_s, 1)} s</td>)}</tr>
        </tbody>
      </table>
      <details>
        <summary>Per-page results: {data.label}</summary>
        <table className="dense">
          <caption className="sr-only">{data.label}: per labelled page</caption>
          <thead><tr><th scope="col">Portal</th><th scope="col">Rep</th><th scope="col">Page</th><th scope="col">Label</th><th scope="col">Verdicts</th><th scope="col">Outcome</th><th scope="col">Repair</th></tr></thead>
          <tbody>
            {(data.explorations as any[]).flatMap((e) => (e.score?.detection ?? []).map((d: any) => (
              <tr key={`${e.portal}-${e.rep}-${d.page}`} className={['fp', 'fn', 'missed'].includes(d.outcome) ? 'diverge' : undefined}>
                <td>{e.portal}</td><td>{e.rep}</td><td className="mono">{d.page}</td><td>{d.blocked ? 'blocked' : 'passable'}</td>
                <td>{(d.verdicts ?? []).join(', ') || '—'}</td><td>{d.outcome}</td>
                <td>{'repair_verified' in d ? (d.repair_verified ? 'verified' : 'not verified') : '—'}</td>
              </tr>
            )))}
          </tbody>
        </table>
      </details>
    </section>
  );
}

function ExploreBenchmark() {
  const [data, setData] = useState<Record<string, any> | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => { api.exploreBenchmark().then(setData).catch(() => setFailed(true)); }, []);
  if (failed) return null;
  if (!data) return <Loading label="Loading exploration benchmark" />;
  if (!data.available) {
    return <p className="small muted">The autonomous exploration benchmark has not been run yet (<code>accesspath explore-bench</code>; it makes paid model calls).</p>;
  }
  return (
    <>
      <p className="small muted">
        Ground truth: <code>benchmark/explore_truth.yaml</code> (validated by an independent oracle; used only for scoring). Every exploration that was
        started is included. Missed = the blocked page's workflow was never tested; inconclusive results count as not detected. See RESULTS.md.
      </p>
      {(data.runs as any[]).map((r) => <ExploreRun key={r.label} data={r} />)}
    </>
  );
}

export function BenchmarkPage() {
  const [data, setData] = useState<Record<string, any> | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [split, setSplit] = useState('all');
  useEffect(() => { api.benchmark().then(setData).catch(setError); }, []);
  if (error) return <ErrorBox error={error} />;
  if (!data) return <Loading label="Loading benchmark results" />;
  if (!data.available) {
    return (
      <section aria-labelledby="bm-title">
        <h1 id="bm-title">Benchmark results</h1>
        <h2>Autonomous exploration (AI)</h2>
        <ExploreBenchmark />
        <h2>Scenario benchmark</h2>
        <p>No benchmark has been run yet. Run <code>make bench</code> (or <code>accesspath bench</code>) and reload this page.</p>
      </section>
    );
  }
  const m = data.metrics;
  const systems: [string, string][] = [['accesspath', 'AccessPath (differential)'], ['baseline_strict', 'axe-core, element-mapped'], ['baseline_lenient', 'axe-core, any violation']];
  const bySplit = split === 'all' ? m : m.by_split?.[split] ?? m;
  const cases = (data.cases as any[]).filter((c) => split === 'all' || c.split === split);
  return (
    <section aria-labelledby="bm-title">
      <h1 id="bm-title">Benchmark results</h1>
      <p className="small muted">
        Measured {fmtTime(data.generated_at)} · {data.case_count} cases ({data.scenario_count} scenarios) × {data.repeat} repetitions ·
        AccessPath {data.accesspath_version} · axe-core {data.axe_version}. Methodology: BENCHMARK.md. All numbers below come from that run.
      </p>
      <h2>Autonomous exploration (AI)</h2>
      <ExploreBenchmark />
      <h2>Scenario benchmark (deterministic plans)</h2>
      <fieldset className="inline">
        <legend>Split</legend>
        {['all', 'dev', 'heldout'].map((s) => (
          <label key={s}><input type="radio" name="split" checked={split === s} onChange={() => setSplit(s)} /> {s}</label>
        ))}
      </fieldset>
      <h3>Task-blocker detection</h3>
      <table>
        <thead><tr><th scope="col">System</th><th scope="col">TP</th><th scope="col">FP</th><th scope="col">FN</th><th scope="col">TN</th><th scope="col">Precision</th><th scope="col">Recall</th><th scope="col">F1</th><th scope="col">FPR on accessible controls</th></tr></thead>
        <tbody>
          {systems.map(([k, label]) => {
            const s = bySplit[k];
            if (!s) return null;
            return (
              <tr key={k}><th scope="row">{label}</th><td>{s.tp}</td><td>{s.fp}</td><td>{s.fn}</td><td>{s.tn}</td><td>{pct(s.precision)}</td><td>{pct(s.recall)}</td><td>{pct(s.f1)}</td><td>{pct(s.fpr_accessible_controls)}</td></tr>
            );
          })}
        </tbody>
      </table>
      <h3>Execution</h3>
      <table>
        <tbody>
          <tr><th scope="row">Standard agent task completion</th><td>{pct(bySplit.completion?.standard_rate)}</td></tr>
          <tr><th scope="row">Keyboard agent task completion</th><td>{pct(bySplit.completion?.keyboard_rate)}</td></tr>
          <tr><th scope="row">Inconclusive / other non-barrier failures</th><td>{bySplit.accesspath?.inconclusive ?? '—'} of {bySplit.runs ?? '—'} runs</td></tr>
          <tr><th scope="row">Verdict consistency across repetitions</th><td>{pct(bySplit.reliability?.consistent_rate)}</td></tr>
          <tr><th scope="row">Average differential run time</th><td>{num(bySplit.avg_run_time_s)} s</td></tr>
          <tr><th scope="row">Repair verification success</th><td>{bySplit.repair ? `${bySplit.repair.verified} of ${bySplit.repair.eligible} (${pct(bySplit.repair.rate)})` : '—'}</td></tr>
          <tr><th scope="row">Model usage</th><td>{m.llm?.calls ?? 0} calls, ${num(m.llm?.cost_usd ?? 0)} (benchmark uses deterministic plans)</td></tr>
        </tbody>
      </table>
      <h3>Cases</h3>
      <table className="dense">
        <thead><tr><th scope="col">Scenario</th><th scope="col">Variant</th><th scope="col">Category</th><th scope="col">Split</th><th scope="col">Ground truth</th><th scope="col">AccessPath verdict</th><th scope="col">Consistent</th><th scope="col">axe (mapped / any)</th></tr></thead>
        <tbody>
          {cases.map((c) => (
            <tr key={`${c.scenario_id}-${c.variant}`} className={c.correct === false ? 'diverge' : undefined}>
              <td className="mono">{c.scenario_id}</td><td>{c.variant}</td><td>{c.category}</td><td>{c.split}</td>
              <td>{c.ground_truth_blocker ? 'blocker' : 'no blocker'}</td>
              <td><VerdictBadge verdict={c.majority_verdict} />{c.correct === false && <span className="small warn"> incorrect</span>}</td>
              <td>{c.consistent ? 'yes' : 'no'}</td>
              <td>{c.baseline_strict ? 'flag' : '—'} / {c.baseline_lenient ? 'flag' : '—'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
