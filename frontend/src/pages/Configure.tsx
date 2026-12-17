import { useEffect, useMemo, useState } from 'react';
import { api } from '../api';
import { navigate } from '../App';
import { ErrorBox, Loading } from '../components/common';
import type { Scenario, TaskStep } from '../types';

function StepList({ steps }: { steps: TaskStep[] }) {
  return (
    <ol className="steps">
      {steps.map((s, i) => (
        <li key={i}>
          <code>{s.action}</code> <span className="target">{s.target}</span>
          {s.value != null && s.value !== '' && (
            <>
              {' '}= <span className="value">{s.value}</span>
            </>
          )}
        </li>
      ))}
    </ol>
  );
}

export function ConfigurePage() {
  const [tab, setTab] = useState<'scenario' | 'url'>('scenario');
  return (
    <section aria-labelledby="cfg-title">
      <h1 id="cfg-title">New test</h1>
      <p className="lede">
        Runs the same task in two isolated browser sessions: a standard agent (mouse and keyboard) and a keyboard-only agent
        whose input is restricted by the executor. The outcome of each is checked independently, then the traces are compared.
      </p>
      <div className="tabs" role="tablist" aria-label="Test target">
        <button role="tab" id="tab-scenario" aria-selected={tab === 'scenario'} aria-controls="panel-scenario"
          tabIndex={tab === 'scenario' ? 0 : -1} onClick={() => setTab('scenario')}
          onKeyDown={(e) => { if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { setTab('url'); document.getElementById('tab-url')?.focus(); } }}>
          Benchmark scenario
        </button>
        <button role="tab" id="tab-url" aria-selected={tab === 'url'} aria-controls="panel-url"
          tabIndex={tab === 'url' ? 0 : -1} onClick={() => setTab('url')}
          onKeyDown={(e) => { if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { setTab('scenario'); document.getElementById('tab-scenario')?.focus(); } }}>
          Authorized URL
        </button>
      </div>
      <div role="tabpanel" id="panel-scenario" aria-labelledby="tab-scenario" hidden={tab !== 'scenario'}>
        {tab === 'scenario' && <ScenarioForm />}
      </div>
      <div role="tabpanel" id="panel-url" aria-labelledby="tab-url" hidden={tab !== 'url'}>
        {tab === 'url' && <UrlForm />}
      </div>
    </section>
  );
}

function ScenarioForm() {
  const [scenarios, setScenarios] = useState<Scenario[] | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [selected, setSelected] = useState<string>('');
  const [variant, setVariant] = useState<string>('');
  const [filter, setFilter] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.scenarios().then((s) => {
      setScenarios(s);
      if (s.length) {
        setSelected(s[0].id);
        setVariant(s[0].variants[0]);
      }
    }).catch(setError);
  }, []);

  const shown = useMemo(
    () => (scenarios ?? []).filter((s) => !filter || `${s.id} ${s.title} ${s.workflow}`.toLowerCase().includes(filter.toLowerCase())),
    [scenarios, filter],
  );
  const current = scenarios?.find((s) => s.id === selected);

  async function start() {
    if (!current) return;
    setBusy(true);
    setError(null);
    try {
      const { run_id } = await api.startScenario(current.id, variant);
      navigate(`/runs/${run_id}`);
    } catch (e) {
      setError(e);
      setBusy(false);
    }
  }

  if (error && !scenarios) return <ErrorBox error={error} />;
  if (!scenarios) return <Loading label="Loading scenarios" />;
  return (
    <div className="split">
      <div>
        <label htmlFor="scenario-filter" className="field-label">Filter scenarios</label>
        <input id="scenario-filter" type="search" value={filter} onChange={(e) => setFilter(e.target.value)} placeholder="e.g. date picker" />
        <fieldset className="scenario-list">
          <legend>Scenario ({shown.length} of {scenarios.length})</legend>
          {shown.map((s) => (
            <label key={s.id} className={`scenario-row ${s.id === selected ? 'selected' : ''}`}>
              <input type="radio" name="scenario" value={s.id} checked={s.id === selected}
                onChange={() => { setSelected(s.id); setVariant(s.variants[0]); }} />
              <span>
                <span className="mono">{s.id}</span>
                <span className="muted small"> · {s.workflow}</span>
              </span>
            </label>
          ))}
        </fieldset>
      </div>
      {current && (
        <div className="detail">
          <h2>{current.title}</h2>
          <p>{current.objective}</p>
          <fieldset className="inline">
            <legend>Variant</legend>
            {current.variants.map((v) => (
              <label key={v}>
                <input type="radio" name="variant" value={v} checked={variant === v} onChange={() => setVariant(v)} /> {v}
              </label>
            ))}
          </fieldset>
          <h3>Task steps given to both agents</h3>
          <StepList steps={current.steps} />
          <h3>Independent completion check</h3>
          <pre className="code">{JSON.stringify(current.completion, null, 2)}</pre>
          <p className="small muted">
            Start URL: <span className="mono">{current.url[variant]}</span>. Accessibility ground truth is not shown to the agents.
          </p>
          <ErrorBox error={error} />
          <button className="primary" onClick={start} disabled={busy}>{busy ? 'Starting…' : 'Run differential test'}</button>
        </div>
      )}
    </div>
  );
}

function UrlForm() {
  const [url, setUrl] = useState('');
  const [objective, setObjective] = useState('');
  const [instructions, setInstructions] = useState('');
  const [planner, setPlanner] = useState<'deterministic' | 'ai'>('deterministic');
  const [textPresent, setTextPresent] = useState('');
  const [plan, setPlan] = useState<TaskStep[] | null>(null);
  const [planMeta, setPlanMeta] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const [config, setConfig] = useState<Record<string, any> | null>(null);

  useEffect(() => { api.config().then(setConfig).catch(() => undefined); }, []);

  async function preview() {
    setError(null);
    setBusy(true);
    try {
      const res = await api.plan({ start_url: url, objective, instructions: instructions || undefined, planner });
      setPlan(res.steps);
      setPlanMeta(res.meta);
    } catch (e) {
      setError(e);
      setPlan(null);
    } finally {
      setBusy(false);
    }
  }

  async function start() {
    setError(null);
    setBusy(true);
    try {
      const { run_id } = await api.startCustom({
        start_url: url, objective, instructions: instructions || undefined, steps: plan ?? undefined,
        text_present: textPresent || undefined, planner,
      });
      navigate(`/runs/${run_id}`);
    } catch (e) {
      setError(e);
      setBusy(false);
    }
  }

  return (
    <form className="form" onSubmit={(e) => { e.preventDefault(); void preview(); }}>
      <p className="small">
        Only origins the operator has authorized can be tested
        {config ? <>: <span className="mono">{(config.authorized_origins as string[]).join(', ')}</span></> : null}. Add your own test
        environment with <span className="mono">ACCESSPATH_AUTHORIZED_ORIGINS</span>. Never point this at sites you are not authorized to test.
      </p>
      <label className="field-label" htmlFor="url">Start URL</label>
      <input id="url" type="url" required value={url} onChange={(e) => setUrl(e.target.value)} placeholder="http://127.0.0.1:8766/sites/…" />
      <label className="field-label" htmlFor="objective">Objective</label>
      <input id="objective" type="text" required value={objective} onChange={(e) => setObjective(e.target.value)} placeholder="Create an account for a synthetic user" />
      <label className="field-label" htmlFor="instructions">Steps (one per line)</label>
      <textarea id="instructions" rows={6} value={instructions} onChange={(e) => setInstructions(e.target.value)} aria-describedby="instr-help"
        placeholder={'fill "Full name" with "Jordan Lee"\nselect "Grade 3" from "Grade"\nclick "Create account"'} />
      <p id="instr-help" className="small muted">
        Deterministic planner syntax: fill / type / select / choose / check / set / click, with quoted labels.
        The AI planner (if configured) converts the objective into the same steps; it never controls the browser.
      </p>
      <fieldset className="inline">
        <legend>Planner</legend>
        <label><input type="radio" name="planner" checked={planner === 'deterministic'} onChange={() => setPlanner('deterministic')} /> Deterministic parser</label>
        <label>
          <input type="radio" name="planner" checked={planner === 'ai'} onChange={() => setPlanner('ai')}
            disabled={config?.llm?.provider === 'none'} /> AI planner{config?.llm?.provider === 'none' ? ' (not configured)' : ` (${config?.llm?.provider ?? '…'})`}
        </label>
      </fieldset>
      <label className="field-label" htmlFor="success-text">Success text (optional, used for independent verification)</label>
      <input id="success-text" type="text" value={textPresent} onChange={(e) => setTextPresent(e.target.value)} placeholder="e.g. Account created" />
      <p className="small muted">Without a success condition the result is reported as unverified, never as a success.</p>
      <ErrorBox error={error} />
      <div className="actions">
        <button type="submit" disabled={busy || !url || !objective}>Preview plan</button>
        <button type="button" className="primary" onClick={start} disabled={busy || !url || !objective}>Run differential test</button>
      </div>
      {plan && (
        <div className="plan-preview" aria-live="polite">
          <h3>Planned steps ({planMeta?.planner === 'ai' ? 'AI-generated, schema-validated' : 'parsed deterministically'})</h3>
          <StepList steps={plan} />
          {Array.isArray(planMeta?.rejected_steps) && (planMeta!.rejected_steps as string[]).length > 0 && (
            <p className="small warn">Rejected model output: {(planMeta!.rejected_steps as string[]).join('; ')}</p>
          )}
        </div>
      )}
    </form>
  );
}
