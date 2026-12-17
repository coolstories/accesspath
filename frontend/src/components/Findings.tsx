import { api } from '../api';
import type { Finding, Report } from '../types';

function ElementSummary({ el }: { el: Record<string, unknown> }) {
  const html = el.outer_html as string | undefined;
  return (
    <div>
      <p className="small">
        <span className="mono">&lt;{String(el.tag ?? '?')}&gt;</span>
        {el.role ? <> role <span className="mono">{String(el.role)}</span></> : <> (no role)</>}
        {el.name ? <> · name “{String(el.name)}”</> : null}
        {el.fp ? <> · selector <span className="mono">{String(el.fp)}</span></> : null}
        {el.focusable_by_tab !== undefined && <> · focusable by Tab: {String(el.focusable_by_tab)}</>}
      </p>
      {html && <pre className="code">{html}</pre>}
    </div>
  );
}

function EvidenceItem({ ev, runId }: { ev: Record<string, unknown>; runId: string }) {
  const type = String(ev.type);
  if (type === 'screenshots') {
    const kb = (ev.keyboard as string[]) ?? [];
    const st = (ev.standard as string[]) ?? [];
    return (
      <li>
        <span className="ev-type">Recorded frames</span>{' '}
        {st.map((f) => <a key={f} href={api.artifact(runId, f)} target="_blank" rel="noreferrer">standard {f}</a>)}{' '}
        {kb.map((f) => <a key={f} href={api.artifact(runId, f)} target="_blank" rel="noreferrer">keyboard {f}</a>)}
      </li>
    );
  }
  const detail = ev.detail;
  return (
    <li>
      <span className="ev-type">{type.replace(/_/g, ' ')}</span> <span className="ev-src">[{String(ev.source)}]</span>{' '}
      {typeof detail === 'string' ? (type === 'dom' ? <pre className="code">{detail}</pre> : detail) : <pre className="code">{JSON.stringify(detail, null, 1)}</pre>}
      {Array.isArray(ev.stops) && (ev.stops as string[]).length > 0 && (
        <details>
          <summary>Focus stops ({(ev.stops as string[]).length})</summary>
          <ol className="small">{(ev.stops as string[]).map((s, i) => <li key={i}>{s}</li>)}</ol>
        </details>
      )}
    </li>
  );
}

function FindingCard({ f, runId }: { f: Finding; runId: string }) {
  return (
    <article className={`finding sev-${f.severity}`} aria-labelledby={`f-${f.id}`}>
      <header>
        <h3 id={`f-${f.id}`}>{f.title}</h3>
        <span className={`sev sev-${f.severity}`}>{f.severity}</span>
        <span className="tag">confidence: {f.confidence}</span>
        {f.blocking ? <span className="tag strong">task-blocking</span> : <span className="tag">non-blocking</span>}
        <span className="tag">{f.source === 'automated-observation' ? 'automated observation' : 'AI interpretation'}</span>
      </header>
      {f.milestone && <p className="small">Milestone: {f.milestone}</p>}
      <dl className="kv">
        <dt>Expected</dt><dd>{f.expected}</dd>
        <dt>Observed</dt><dd>{f.observed}</dd>
        <dt>WCAG</dt>
        <dd>{f.wcag.length ? f.wcag.map((w, i) => <span key={w.sc}>{i > 0 && ', '}<a href={w.url} target="_blank" rel="noreferrer">{w.sc} {w.name} (Level {w.level})</a></span>) : 'None cited'}</dd>
      </dl>
      {f.element && (
        <>
          <h4>Affected element</h4>
          <ElementSummary el={f.element} />
        </>
      )}
      {f.reproduction.length > 0 && (
        <details>
          <summary>Reproduction steps ({f.reproduction.length})</summary>
          <ol className="repro">{f.reproduction.map((r, i) => <li key={i}>{r}</li>)}</ol>
        </details>
      )}
      <details>
        <summary>Evidence ({f.evidence.length})</summary>
        <ul className="evidence">{f.evidence.map((e, i) => <EvidenceItem key={i} ev={e} runId={runId} />)}</ul>
      </details>
      <h4>Suggested remediation <span className="small muted">({f.remediation_source}; not verified until a retest passes)</span></h4>
      <p>{f.remediation}</p>
      {f.related_axe.length > 0 && (
        <p className="small">Related axe-core rules on the same element: {f.related_axe.map((a) => a.rule).join(', ')}</p>
      )}
    </article>
  );
}

export function FindingsView({ report }: { report: Report }) {
  if (report.findings.length === 0) {
    return <p>No findings. {report.verdict === 'no_barrier' ? 'Both agents completed the task and it was independently verified.' : report.verdict_reason}</p>;
  }
  return (
    <div className="findings">
      {report.first_divergence && (
        <p className="divergence">
          <strong>First divergence:</strong> milestone {Number(report.first_divergence.index) + 1}, “{String(report.first_divergence.milestone)}” —
          standard agent {String(report.first_divergence.standard)}, keyboard-only agent {String(report.first_divergence.keyboard)}.
        </p>
      )}
      {report.findings.map((f) => <FindingCard key={f.id} f={f} runId={report.run_id} />)}
    </div>
  );
}
