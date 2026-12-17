import { useEffect, useState } from 'react';
import { api } from '../api';
import { ErrorBox, Loading, StatusText, VerdictBadge, fmtTime } from '../components/common';
import type { RunSummary } from '../types';

export function RunsPage() {
  const [runs, setRuns] = useState<RunSummary[] | null>(null);
  const [error, setError] = useState<unknown>(null);
  useEffect(() => { api.runs().then(setRuns).catch(setError); }, []);
  if (error) return <ErrorBox error={error} />;
  if (!runs) return <Loading label="Loading runs" />;
  return (
    <section aria-labelledby="runs-title">
      <h1 id="runs-title">Runs</h1>
      {runs.length === 0 ? <p>No runs yet. <a href="#/test">Start a test</a> or <a href="#/">explore a site</a>.</p> : (
        <table>
          <thead>
            <tr><th scope="col">Run</th><th scope="col">Task</th><th scope="col">Variant</th><th scope="col">Kind</th><th scope="col">Status</th><th scope="col">Verdict</th><th scope="col">Started</th></tr>
          </thead>
          <tbody>
            {runs.map((r) => (
              <tr key={r.id}>
                <td><a href={`#/runs/${r.id}`} className="mono">{r.id}</a></td>
                <td>{r.scenario_id ?? r.title}</td>
                <td>{r.variant ?? '—'}</td>
                <td>{r.kind === 'workflow' && r.parent_id ? <>workflow of <a href={`#/explorations/${r.parent_id}`}>exploration</a></> : r.kind}</td>
                <td><StatusText status={r.status} /></td>
                <td>{r.verdict ? <VerdictBadge verdict={r.verdict} /> : '—'}</td>
                <td>{fmtTime(r.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
