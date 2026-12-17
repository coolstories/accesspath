import { useEffect, useState, type FormEvent } from 'react';
import { api } from '../api';
import { navigate } from '../App';
import { ErrorBox, Loading, StatusText, fmtTime } from '../components/common';
import type { ExplorationRecord } from '../types';

const PORTALS = [
  { path: '/sites/portal-clinic/home', label: 'Clinic portal' },
  { path: '/sites/portal-school/home', label: 'School portal' },
  { path: '/sites/portal-library/home', label: 'Library portal' },
];

export function usd(v?: number | null, digits = 4): string {
  if (v === null || v === undefined) return '—';
  return `$${v.toFixed(digits)}`;
}

export function ExplorePage() {
  const [cfg, setCfg] = useState<Record<string, any> | null>(null);
  const [list, setList] = useState<ExplorationRecord[] | null>(null);
  const [url, setUrl] = useState('');
  const [maxStates, setMaxStates] = useState(40);
  const [maxWorkflows, setMaxWorkflows] = useState(20);
  const [repair, setRepair] = useState(true);
  const [budget, setBudget] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    api.config().then((c) => {
      setCfg(c);
      setUrl((u) => u || `${c.bench_origin}${PORTALS[1].path}`);
    }).catch(setError);
    api.explorations().then(setList).catch(setError);
  }, []);

  const llm = cfg?.llm ?? {};
  const aiReady = !!llm.ai_ready;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const b = budget.trim() ? Number(budget) : null;
      if (b !== null && (!Number.isFinite(b) || b < 0)) throw new Error('Budget must be a non-negative number of US dollars.');
      const { exploration_id } = await api.startExploration({ start_url: url.trim(), max_states: maxStates, max_workflows: maxWorkflows, repair, max_usd: b });
      navigate(`/explorations/${exploration_id}`);
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <h1>Explore a site</h1>
      <p className="lede">
        AccessPath crawls the site from a start URL (read-only: form submissions are blocked during the crawl), builds an
        accessibility graph, asks the model to propose the workflows a user would complete, then runs each one twice: with a
        mouse and with the keyboard only. Barriers are confirmed by the deterministic analyzer and a repeat run, never by the model.
        Confirmed barriers get an accessible alternative search, an impact estimate, a sandboxed AI repair and a regression test.
      </p>

      <section className="ai-status" aria-labelledby="ai-status-h">
        <h2 id="ai-status-h">Model</h2>
        {!cfg ? <Loading label="Checking model configuration" /> : aiReady ? (
          <p>
            <span className="badge ok-badge">AI ready</span> Provider <span className="mono">{llm.provider}</span>, model{' '}
            <span className="mono">{llm.model}</span>
            {llm.max_usd ? <> · server spending cap {usd(llm.max_usd, 2)}</> : null}
          </p>
        ) : (
          <p className="warn" role="note">
            Exploration needs an LLM provider. Set <span className="mono">OPENROUTER_API_KEY</span> in <span className="mono">.env</span> (see{' '}
            <span className="mono">.env.example</span>) and restart the server.{llm.error ? ` (${llm.error})` : ''}
          </p>
        )}
      </section>

      <form onSubmit={submit} aria-labelledby="new-exp-h">
        <h2 id="new-exp-h">New exploration</h2>
        <label className="field-label" htmlFor="exp-url">Start URL</label>
        <input id="exp-url" type="url" value={url} onChange={(e) => setUrl(e.target.value)} required aria-describedby="exp-url-hint" />
        <p id="exp-url-hint" className="small muted">
          Only authorized origins are allowed: the local benchmark sites{cfg?.authorized_origins?.length > 1 ? ' and origins listed in ACCESSPATH_AUTHORIZED_ORIGINS' : ''}.
        </p>
        <fieldset className="inline">
          <legend>Synthetic portals</legend>
          {PORTALS.map((p) => (
            <button type="button" key={p.path} onClick={() => cfg && setUrl(`${cfg.bench_origin}${p.path}`)}>{p.label}</button>
          ))}
        </fieldset>
        <div className="row-fields">
          <div>
            <label className="field-label" htmlFor="exp-states">Maximum states</label>
            <input id="exp-states" type="number" min={1} max={40} value={maxStates} onChange={(e) => setMaxStates(Number(e.target.value))} />
          </div>
          <div>
            <label className="field-label" htmlFor="exp-wf">Maximum workflows</label>
            <input id="exp-wf" type="number" min={1} max={20} value={maxWorkflows} onChange={(e) => setMaxWorkflows(Number(e.target.value))} />
          </div>
          <div>
            <label className="field-label" htmlFor="exp-budget">Spending limit (USD, optional)</label>
            <input id="exp-budget" type="text" inputMode="decimal" value={budget} onChange={(e) => setBudget(e.target.value)} aria-describedby="exp-budget-hint" />
            <span id="exp-budget-hint" className="small muted block">Model calls stop when this is reached; the run reports what was done.</span>
          </div>
        </div>
        <p>
          <label><input type="checkbox" checked={repair} onChange={(e) => setRepair(e.target.checked)} /> Attempt sandboxed AI repairs of confirmed barriers</label>
        </p>
        <ErrorBox error={error} />
        <div className="actions">
          <button type="submit" className="primary" disabled={!aiReady || busy || !url.trim()}>{busy ? 'Starting…' : 'Start exploration'}</button>
        </div>
      </form>

      <h2>Explorations</h2>
      {!list ? <Loading label="Loading explorations" /> : list.length === 0 ? <p className="muted">No explorations yet.</p> : (
        <table className="dense">
          <caption className="sr-only">Previous explorations</caption>
          <thead>
            <tr><th scope="col">Started</th><th scope="col">Start URL</th><th scope="col">Status</th><th scope="col">Workflows</th>
              <th scope="col">Barriers</th><th scope="col">Repairs verified</th><th scope="col">AI cost</th></tr>
          </thead>
          <tbody>
            {list.map((x) => (
              <tr key={x.id}>
                <td><a href={`#/explorations/${x.id}`}>{fmtTime(x.created_at)}</a></td>
                <td className="mono">{x.start_url}</td>
                <td><StatusText status={x.status} />{x.status === 'running' && x.phase ? ` (${x.phase})` : ''}</td>
                <td>{x.summary?.workflows ?? '—'}</td>
                <td>{x.summary?.barriers_confirmed ?? '—'}</td>
                <td>{x.summary?.repairs_verified ?? '—'}</td>
                <td>{usd(x.summary?.cost_usd)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
