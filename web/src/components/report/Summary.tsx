import { KeyboardDimensions } from './Dimensions';
import {
  CircleCheck, CircleDashed, CircleHelp, Clock, Info, Keyboard, MousePointer2, OctagonX, Route as RouteIcon, ShieldCheck, TriangleAlert, Wrench,
} from 'lucide-react';
import type { ReactNode } from 'react';
import {
  type AuditModel, type ConsequenceItem, type FindingRec, COUNT_DEFS, auditCounts, consequences, isControlEntry, isRunning, reachability, restoredBy,
  splitText, unreachablePages,
} from '../../lib/audit';
import { dateTime, duration, host, pct, short, usd } from '../../lib/format';
import { repairItems } from '../../lib/report';
import { navigate } from '../../lib/router';
import { Empty, StatusBadge, Tooltip } from '../ui';
import { AutomatedChecksCard } from './AutomatedChecks';

const DEPTH_LABEL = { quick: 'Quick', standard: 'Standard', deep: 'Deep' } as const;

/** Any site but AccessPath's built-in test sites: the server tests it in live mode, where no submission is ever sent. */
function liveSite(url: string): boolean {
  return !!url && !/^https?:\/\/(127\.0\.0\.1|localhost)(:\d+)?\/sites\//.test(url);
}

export function Summary({ m }: { m: AuditModel }) {
  const models = Object.entries(m.llmCalls.reduce<Record<string, [number, number]>>((acc, c) => {
    const k = c.model || 'unknown';
    const [cost, n] = acc[k] ?? [0, 0];
    acc[k] = [cost + (c.cost_usd || 0), n + 1];
    return acc;
  }, {})).map(([k, [c, n]]) => [k, c, n] as [string, number, number]).sort((a, b) => b[1] - a[1]);
  const s = m.summary || {};
  const cov = m.coverage || {};
  const reach = reachability(m.pages, m.edges, m.stats);
  const c = auditCounts(m, reach);
  const D = COUNT_DEFS;
  const repairs = repairItems(m);
  const verifiedFixes = repairs.filter((r) => r.kind === 'browser_verified' || r.kind === 'source_verified').length;
  const budget = cov.budget || {};
  const ceilings: string[] = budget.ceilings_hit || [];
  const dur = s.duration_s != null ? s.duration_s * 1000 : m.finishedAt ? m.finishedAt - m.createdAt : null;
  const engine = m.provider === 'notte' ? 'Notte cloud browser' : 'Local Chromium (this computer)';
  const nothingYet = isRunning(m) && !m.findings.length;
  const passedParts = [
    c.passed.tasks ? `${c.passed.tasks} task${c.passed.tasks === 1 ? '' : 's'} both agents completed` : '',
    c.passed.controls ? `${c.passed.controls} control${c.passed.controls === 1 ? '' : 's'} cleared on a closer check` : '',
  ].filter(Boolean);
  const extraTasks = [
    c.taskVariants ? `${c.taskVariants} extra run${c.taskVariants === 1 ? '' : 's'} with another option` : '',
    c.pageReachChecks ? `${c.pageReachChecks} check${c.pageReachChecks === 1 ? '' : 's'} that a page can be reached` : '',
  ].filter(Boolean);
  return (
    <div className="page" style={{ maxWidth: 1180 }}>
      {m.status === 'error' && <div className="alert danger" style={{ marginBottom: 16 }}><OctagonX size={16} aria-hidden /><span><b>The audit stopped with an error.</b> {m.error}</span></div>}
      {m.status === 'cancelled' && <div className="alert warning" style={{ marginBottom: 16 }}><TriangleAlert size={16} aria-hidden /><span><b>The audit was stopped before it finished.</b> Results below cover only what was checked.</span></div>}
      {nothingYet && <div className="alert info" style={{ marginBottom: 16 }}><Info size={16} aria-hidden /><span>The audit is still running. Results appear here as each check finishes; the Live tab shows what it is doing now.</span></div>}

      <Panel title="What this means for keyboard users" sub="Practical consequences, measured in this audit">
        <Consequences m={m} />
      </Panel>

      <div style={{ marginTop: 24 }}>
        <Panel title="Keyboard access, part by part" sub="Each dimension with its own result and denominator">
          <KeyboardDimensions m={m} />
        </Panel>
      </div>

      <section aria-labelledby="sum-results" style={{ marginTop: 24 }}>
        <h2 id="sum-results" className="sr-only">Results</h2>
        <div className="summary-grid">
          <Count tone="danger" icon={<OctagonX size={15} aria-hidden />} label={D.barriers.label} value={c.barriers.total} title={D.barriers.def}
            d={`Keyboard failed twice, mouse succeeded${c.barriers.total ? `: ${splitText(c.barriers)}` : ''}${c.barriersRepaired ? ` (${c.barriersRepaired} with a repair verified on a copy)` : ''}`}
            onClick={() => navigate(`/audits/${m.id}/findings?status=confirmed`)} />
          <Count tone="success" icon={<CircleCheck size={15} aria-hidden />} label={D.passed.label} value={c.passed.total} title={D.passed.def}
            d={passedParts.length ? passedParts.join(' · ') : m.depth === 'quick' ? 'Controls cleared on a closer check' : 'Tasks both agents completed'} />
          <Count tone="warning" icon={<TriangleAlert size={15} aria-hidden />} label={D.potential.label} value={c.potential.total} title={D.potential.def}
            d={`Not reproduced; not counted as barriers${c.potential.total ? `: ${splitText(c.potential)}` : ''}`} onClick={() => navigate(`/audits/${m.id}/findings?status=potential`)} />
          <Count tone="neutral" icon={<CircleHelp size={15} aria-hidden />} label={D.unresolved.label} value={c.unresolved.total} title={D.unresolved.def}
            d={`Behind another barrier, agent or website failures, unclear evidence${c.unresolved.total ? `: ${splitText(c.unresolved)}` : ''}`} />
          <Count tone="neutral" icon={<CircleDashed size={15} aria-hidden />} label={D.unexplored.label} value={c.unexplored ?? '—'} title={D.unexplored.def}
            d={c.unexplored == null ? 'Not reported for this audit' : 'Branches the crawl did not follow'} />
        </div>
        <p className="faint" style={{ fontSize: 12, marginTop: 8 }}>
          AccessPath does not give a single score. Each number is a separate count; “passed” means the tested steps worked, not that the site is accessible.
          {' '}The Findings tab counts {c.findings}: every result above except the {c.passed.total} passed ({c.results} results in all: {c.taskResults} task result{c.taskResults === 1 ? '' : 's'}, {c.controlResults} control{c.controlResults === 1 ? '' : 's'} re-checked).
        </p>
      </section>

      <AutomatedChecksCard m={m} />

      <div className="split2" style={{ marginTop: 24 }}>
        <div className="col" style={{ gap: 24 }}>
          <Panel title="Coverage" sub="What was and was not checked">
            <div className="col" style={{ gap: 14 }}>
              <div className="row" style={{ justifyContent: 'space-between', fontSize: 13 }} title={D.pagesFound.def}>
                <span>{D.pagesFound.label}</span>
                <span className="num"><b>{c.pages}</b> <span className="muted">pages ·</span> <b>{c.views}</b> <span className="muted">views</span></span>
              </div>
              <Ratio label={D.reachedByKeyboard.label} title={D.reachedByKeyboard.def} a={c.reachedByKeyboard} b={c.reachedByMouse} unit="of the pages and views a mouse reached" tone={c.reachedByKeyboard < c.reachedByMouse ? 'danger' : 'success'} />
              {c.reachedByActivation != null && c.reachedByTabOrderOnly != null && (
                <p className="muted" style={{ fontSize: 12.5, marginTop: -6 }}>
                  {c.reachedByActivation} reached by pressing a link or control; {c.reachedByTabOrderOnly} only inferred from the Tab order, not pressed.
                </p>
              )}
              {c.interactiveFound != null && <Ratio label={D.clickedToExplore.label} title={D.clickedToExplore.def} a={c.clickedToExplore ?? 0} b={c.interactiveFound} unit={D.interactiveFound.label.toLowerCase()} />}
              <Ratio label={D.checkedByKeyboard.label} title={`${D.checkedByKeyboard.def} ${D.controlsMapped.def}`} a={c.checkedByKeyboard} b={c.controlsMapped} unit="controls mapped (their mouse effect was recorded)" />
              <Ratio label={D.workedByKeyboard.label} title={D.workedByKeyboard.def} a={c.workedByKeyboard} b={c.checkedByKeyboard}
                unit={`controls checked by keyboard${c.workedOnRetest ? `, ${c.workedOnRetest} of them only when re-tested` : ''}`} tone="success" />
              {m.depth !== 'quick' && (c.tasksIdentified != null || c.tasksTested > 0) && (
                <div>
                  <Ratio label={D.tasksTested.label} title={D.tasksTested.def} a={c.tasksTested} b={c.tasksIdentified ?? c.tasksTested}
                    unit={c.tasksIdentified != null ? 'tasks the AI identified' : 'tasks (how many the AI identified was not recorded)'} />
                  {extraTasks.length > 0 && <p className="muted" style={{ fontSize: 12.5, marginTop: 4 }}>Also run: {extraTasks.join(' and ')}. These are rows in the Workflows tab, not extra identified tasks.</p>}
                </div>
              )}
              <p className="muted" style={{ fontSize: 12.5 }}>
                Links in the keyboard's Tab order are checked without clicking them, so more controls can be checked by keyboard than were clicked to explore.
                {cov.crawl === 'partial' && ' The crawl is partial: unexplored items are unknown, not accessible.'}
              </p>
              {cov.pages?.unvisited?.length > 0 && (
                <details className="adv">
                  <summary><ChevronIcon />Why {cov.pages.unvisited.length} links were not followed</summary>
                  <ul className="steps" style={{ fontSize: 12.5 }}>
                    {cov.pages.unvisited.slice(0, 20).map((u: any, i: number) => <li key={i}><b>{short(u.label, 40)}</b>: <span className="muted">{u.reason}</span></li>)}
                  </ul>
                </details>
              )}
            </div>
          </Panel>
        </div>
        <div className="col" style={{ gap: 24 }}>
          <Panel title="What was tested">
            <dl className="kv" style={{ gridTemplateColumns: '120px minmax(0,1fr)' }}>
              <dt>Website</dt><dd className="mono">{m.startUrl}</dd>
              {m.repo && <><dt>Repository</dt><dd>{m.repo.name || m.repo.id} <span className="faint">({m.repo.source})</span></dd></>}
              <dt>Depth</dt><dd>{DEPTH_LABEL[m.depth]}</dd>
              <dt>Profile</dt><dd>Keyboard only, compared with a mouse</dd>
              <dt>Browser</dt><dd>{engine}</dd>
              <dt>Started</dt><dd>{m.createdAt ? dateTime(m.createdAt) : '—'}</dd>
              <dt>Duration</dt><dd>{dur != null ? duration(dur) : isRunning(m) ? 'Running' : '—'}</dd>
              <dt>{models.length > 1 ? 'AI models' : 'AI model'}</dt>
              <dd>{models.length ? models.map(([name, c, n]) => <div key={name}>{name} <span className="faint">· {n} calls · {usd(c, 3)}</span></div>)
                : m.model || (m.depth === 'quick' ? 'None used' : '—')}</dd>
              <dt>AI cost</dt><dd>{usd(m.cost, 3)}{m.costLimit != null ? <span className="faint"> of {usd(m.costLimit, 2)} limit</span> : null} · {m.llmCalls.length} calls</dd>
              <dt>Fixes</dt><dd>{verifiedFixes} of {repairs.length} verified</dd>
              {liveSite(m.startUrl) && <><dt>Forms</dt><dd>Filled in with made-up details; every submission was held in the test browser and never sent to the site.</dd></>}
            </dl>
          </Panel>
          <Panel title="Why it stopped">
            <p style={{ fontSize: 13 }}>
              {isRunning(m) ? 'Still running.'
                : m.status === 'cancelled' ? 'Stopped by you.'
                : m.status === 'error' ? `An error: ${m.error}`
                : ceilings.length ? `It reached the configured limit for ${ceilings.join(' and ')}. Raise it in Advanced settings to go further.`
                : 'It checked everything it found within the limits.'}
            </p>
            {budget.state_ceiling != null && (
              <p className="faint" style={{ fontSize: 12.5, marginTop: 6 }}>
                Limits: {budget.state_ceiling} pages and views · {Math.round((budget.crawl_ceiling_s || 0) / 60)} min crawl{m.depth === 'quick' ? (m.llmCalls.length ? ' · AI only for source edits' : ' · no AI used') : m.costLimit != null ? ` · ${usd(m.costLimit, 2)} AI` : ''}.
              </p>
            )}
          </Panel>
        </div>
      </div>
    </div>
  );
}

function ChevronIcon() {
  return <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden><path d="m9 18 6-6-6-6" /></svg>;
}

function Count({ tone, icon, label, value, d, title, onClick }: { tone: string; icon: ReactNode; label: string; value: ReactNode; d: string; title?: string; onClick?: () => void }) {
  const inner = <><div className="h">{icon}{label}</div><div className="v">{value}</div><div className="d">{d}</div></>;
  if (onClick) {
    return <button type="button" className={`sg ${tone}`} onClick={onClick} title={title}>{inner}</button>;
  }
  return <div className={`sg ${tone}`} title={title}>{inner}</div>;
}

function Panel({ title, sub, children }: { title: string; sub?: string; children: ReactNode }) {
  return (
    <section className="panel">
      <div className="panel-head"><h2>{title}</h2>{sub && <span className="faint" style={{ fontSize: 12 }}>{sub}</span>}</div>
      <div className="panel-body">{children}</div>
    </section>
  );
}

function Ratio({ label, a, b, unit, tone, title }: { label: string; a: number; b: number; unit: string; tone?: 'success' | 'danger'; title?: string }) {
  const r = b ? a / b : 0;
  return (
    <div title={title}>
      <div className="row" style={{ justifyContent: 'space-between', fontSize: 13 }}>
        <span>{label}</span>
        {b > 0
          ? <span className="num"><b>{a}</b> <span className="muted">of {b} {unit}</span> <span className="faint">({pct(r)})</span></span>
          : <span className="muted">Nothing to check</span>}
      </div>
      <div className={`bar ${tone || ''}`} style={{ marginTop: 6 }} role="img" aria-label={`${label}: ${a} of ${b}`}><span style={{ width: `${Math.min(100, r * 100)}%` }} /></div>
    </div>
  );
}

const SHOW = 5;

function findingHref(m: AuditModel, id: string): string {
  return `#/audits/${m.id}/findings?f=${encodeURIComponent(id)}`;
}

/** One consequence: a count, what it means, and the named tasks or controls, each linking to its finding. */
function ConsequenceGroup({ m, icon, tone, n, title, d, items, pending, empty }: {
  m: AuditModel; icon: ReactNode; tone: 'bad' | 'ok' | 'warn'; n: number | null; title: string; d: string;
  items: { key: string; findingId: string | null; name: ReactNode; detail?: ReactNode }[]; pending?: string | null; empty: string;
}) {
  return (
    <section className="conseq" aria-label={title}>
      <div className="conseq-h">
        <span className={n ? tone : n === 0 ? 'ok' : 'faint'} style={{ display: 'flex' }}>{icon}</span>
        <span className="n num">{n ?? '—'}</span><h3>{title}</h3>
      </div>
      <p className="conseq-d">{d}</p>
      {pending ? <p className="muted conseq-empty">{pending}</p>
        : !items.length ? <p className="muted conseq-empty">{empty}</p>
        : (
          <ul className="conseq-list">
            {items.slice(0, SHOW).map((it) => (
              <li key={it.key}>
                {it.findingId ? <a href={findingHref(m, it.findingId)}>{it.name}</a> : <span>{it.name}</span>}
                {it.detail && <span className="muted"> · {it.detail}</span>}
              </li>
            ))}
            {items.length > SHOW && <li><a href={`#/audits/${m.id}/impact`}>and {items.length - SHOW} more</a></li>}
          </ul>
        )}
    </section>
  );
}

function Consequences({ m }: { m: AuditModel }) {
  const c = consequences(m);
  const unreach = unreachablePages(m);
  const unreachable = unreach.filter((u) => u.confirmed);
  const unconfirmed = unreach.filter((u) => !u.confirmed);
  const pending = c.computed ? null : isRunning(m) ? 'Worked out once every check has finished.' : 'Not computed for this audit.';
  const list = (xs: ConsequenceItem[], prefix: string) => xs.map((x, i) => ({ key: `${prefix}${x.findingId ?? i}`, findingId: x.findingId, name: short(x.name, 80), detail: x.detail }));
  const quick = m.depth === 'quick';
  const line = (icon: ReactNode, text: ReactNode, tone: string) => <div className="impact-line"><span className={tone} style={{ display: 'flex', paddingTop: 2 }}>{icon}</span><span>{text}</span></div>;
  const pageName = (p: { title: string; path: string; label: string }) => short(p.label || p.title || p.path || 'Untitled page', 30);
  return (
    <div className="col" style={{ gap: 16, fontSize: 13 }}>
      <div className="conseq-grid">
        <ConsequenceGroup m={m} icon={<OctagonX size={16} aria-hidden />} tone="bad" n={quick ? null : pending ? null : c.blockedTasks.length}
          title="Blocked tasks" d="Tasks a mouse user completed and a keyboard-only user could not, with no other keyboard route found."
          items={list(c.blockedTasks, 'b')} pending={quick ? 'Quick audits check controls, not tasks.' : pending} empty="No task is blocked for keyboard users." />
        <ConsequenceGroup m={m} icon={<MousePointer2 size={16} aria-hidden />} tone="bad" n={pending ? null : c.choiceCount}
          title="Choices available to a mouse only"
          d={c.choices.length ? `Options a keyboard-only user cannot select, in ${c.choices.length} control${c.choices.length === 1 ? '' : 's'}.` : 'Options a keyboard-only user cannot select, by control and task.'}
          items={c.choices.map((x, i) => ({ key: `c${i}`, findingId: x.findingId, name: <><b>{short(x.control, 40) || 'A control'}</b>{x.task ? <> in “{short(x.task, 50)}”</> : null}</>,
                                            detail: x.options.length ? short(x.options.join(', '), 90) : undefined }))}
          pending={pending} empty="None found." />
        <ConsequenceGroup m={m} icon={<RouteIcon size={16} aria-hidden />} tone="ok" n={quick ? null : pending ? null : c.alternatives.length}
          title="Verified alternatives" d="Blocked tasks a keyboard user can still finish another way: the route was found and completed by keyboard, with the same outcome."
          items={list(c.alternatives, 'a')} pending={quick ? 'Quick audits do not search for other routes.' : pending} empty="No other keyboard route was found." />
        <ConsequenceGroup m={m} icon={<ShieldCheck size={16} aria-hidden />} tone="ok" n={c.restored.length}
          title="Restored functionality" d="Barriers whose repair was verified: in the test browser or on a copy of the site. Your live site is unchanged."
          items={list(c.restored, 'r')} empty={isRunning(m) ? 'Repairs are tried after the checks.' : 'No repair was verified.'} />
      </div>
      {c.computed && (
        <div className="col" style={{ gap: 8 }}>
          {line(<Keyboard size={15} aria-hidden />, <><b>{unreachable.length}</b> {unreachable.length === 1 ? 'page or view' : 'pages and views'} a mouse reaches cannot be reached by keyboard{unreachable.length ? `: ${unreachable.slice(0, 3).map((u) => pageName(u.page)).join(', ')}${unreachable.length > 3 ? '…' : ''}` : ''}</>, unreachable.length ? 'bad' : 'ok')}
          {unconfirmed.length > 0 && line(<TriangleAlert size={15} aria-hidden />, <><b>{unconfirmed.length}</b> more {unconfirmed.length === 1 ? 'was' : 'were'} not reached by keyboard during the crawl, but this was not re-confirmed</>, 'warn')}
          {c.blockedControls.length > 0 && line(<OctagonX size={15} aria-hidden />, <><b>{c.blockedControls.length}</b> {c.blockedControls.length === 1 ? 'control works' : 'controls work'} only with a mouse: {c.blockedControls.slice(0, 3).map((x, i) => <span key={i}>{i ? ', ' : ''}{x.findingId ? <a href={findingHref(m, x.findingId)}>{short(x.name, 50)}</a> : short(x.name, 50)}</span>)}{c.blockedControls.length > 3 ? '…' : ''}</>, 'bad')}
          {c.degraded.length > 0 && line(<TriangleAlert size={15} aria-hidden />, <><b>{c.degraded.length}</b> {c.degraded.length === 1 ? 'task completes' : 'tasks complete'} by keyboard only another way, losing something: {c.degraded.slice(0, 3).map((x, i) => <span key={i}>{i ? ', ' : ''}{x.findingId ? <a href={findingHref(m, x.findingId)}>{short(x.name, 50)}</a> : short(x.name, 50)}{x.detail ? ` (${x.detail})` : ''}</span>)}</>, 'warn')}
          <a href={`#/audits/${m.id}/impact`} style={{ fontSize: 12.5 }}>See the full impact analysis</a>
        </div>
      )}
    </div>
  );
}

// ------------------------------------------------------------------------------------------------ workflows

export function Workflows({ m }: { m: AuditModel }) {
  const tasks = m.findings.filter((f) => f.isTask);
  if (!tasks.length) {
    return <Empty icon={<Clock size={28} aria-hidden />} title={m.depth === 'quick' ? 'Quick audits do not test tasks' : isRunning(m) ? 'No task finished yet' : 'No tasks were tested'}>
      {m.depth === 'quick' ? 'A quick audit checks every control by keyboard. Standard and Deep audits also ask the AI for the tasks people come to do and run each with a mouse agent and a keyboard-only agent.' : 'Tasks appear here as each one finishes.'}
    </Empty>;
  }
  const res = (ok?: boolean) => ok == null ? <span className="faint">—</span> : ok ? <span className="ok row" style={{ gap: 4 }}><CircleCheck size={14} aria-hidden />Completed</span> : <span className="bad row" style={{ gap: 4 }}><OctagonX size={14} aria-hidden />Failed</span>;
  return (
    <div className="page" style={{ maxWidth: 1240 }}>
      {liveSite(m.startUrl) && <p className="muted" style={{ fontSize: 12.5, margin: '0 0 12px' }}>
        On a live site, “Completed” means the agent did every step, including pressing a form’s submit button. Each submission was held in the test browser and never sent; the details typed were made up.
      </p>}
      <div className="table-wrap">
        <table className="t">
          <caption className="sr-only">Tasks tested by a mouse agent and a keyboard-only agent</caption>
          <thead><tr><th scope="col">Task</th><th scope="col">Starts on</th><th scope="col">Mouse</th><th scope="col">Keyboard</th><th scope="col">Result</th><th scope="col">Alternative</th><th scope="col">Repair</th></tr></thead>
          <tbody>
            {tasks.map((f) => <WfRow key={f.id} m={m} f={f} res={res} />)}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function WfRow({ m, f, res }: { m: AuditModel; f: FindingRec; res: (ok?: boolean) => ReactNode }) {
  const open = () => navigate(`/audits/${m.id}/findings?f=${encodeURIComponent(f.id)}`);
  const page = m.pages.find((p) => p.id === f.state);
  return (
    <tr className="clickable" onClick={open}>
      <td className="two"><a className="rowlink" href={`#/audits/${m.id}/findings?f=${encodeURIComponent(f.id)}`} onClick={(e) => e.stopPropagation()}>{f.name}</a>{f.goal && <div className="cell-sub ellipsis">{f.goal}</div>}</td>
      <td className="faint ellipsis" style={{ maxWidth: 200 }} title={page ? page.url : 'The page this task starts on was not recorded in the site map'}>{page?.label || '—'}</td>
      <td>{res(f.standardCompleted)}</td>
      <td>{res(f.keyboardCompleted)}</td>
      <td><StatusBadge status={f.status} /></td>
      <td>{f.alternative?.keyboard_completed ? <span className="ok row" style={{ gap: 4 }}><RouteIcon size={14} aria-hidden />Found</span> : f.status === 'confirmed' ? <span className="faint">None found</span> : <span className="faint">—</span>}</td>
      <td>{f.repair?.verified ? <span className="ok row" style={{ gap: 4 }}><ShieldCheck size={14} aria-hidden />Verified</span> : f.repair?.attempts?.length ? <span className="bad row" style={{ gap: 4 }}><Wrench size={14} aria-hidden />Not verified</span> : <span className="faint">—</span>}</td>
    </tr>
  );
}

// ------------------------------------------------------------------------------------------------ impact

export function Impact({ m }: { m: AuditModel }) {
  const imp = m.impact;
  if (!imp) return <Empty icon={<Info size={28} aria-hidden />} title={isRunning(m) ? 'Impact is worked out at the end' : 'No impact analysis for this audit'}>It is computed once every check has finished.</Empty>;
  const cq = consequences(m);
  const lost: any[] = imp.lost_workflows || [];
  const lostTasks = lost.filter((w) => !isControlEntry(m, w));
  const lostControls = lost.filter((w) => isControlEntry(m, w));
  const degraded: any[] = imp.degraded_workflows || [];
  const alt: any[] = imp.available_via_alternative || [];
  const choices: any[] = imp.unavailable_choices || [];
  const unreach = unreachablePages(m);
  const unreachable = unreach.filter((u) => u.confirmed).map((u) => ({ id: u.page.id, title: u.page.title, path: u.page.path }));
  const unconfirmed = unreach.filter((u) => !u.confirmed).map((u) => ({ id: u.page.id, title: u.page.title, path: u.page.path }));
  const reach = reachability(m.pages, m.edges, m.stats);
  const confirmedEdges = m.findings.filter((f) => f.status === 'confirmed' && f.edgeId);
  const restores = confirmedEdges.map((f) => ({ f, n: restoredBy(m, f.edgeId!) })).filter((x) => x.n.length).sort((a, b) => b.n.length - a.n.length);
  const tag = (t: 'Confirmed' | 'Observed' | 'Unknown') => <span className={`badge ${t === 'Confirmed' ? 'danger' : t === 'Observed' ? 'plain' : 'plain'} tag`} style={{ height: 20, fontSize: 11 }}>{t}</span>;
  const nameOf = (w: any) => { const f = m.findings.find((x) => x.id === w.workflow_id); return (f && !f.isTask ? f.title : w.workflow || f?.name) || 'Unnamed task'; };
  const link = (w: any) => <a href={`#/audits/${m.id}/findings?f=${encodeURIComponent(w.workflow_id)}`}>{short(nameOf(w), 70)}</a>;
  return (
    <div className="page" style={{ maxWidth: 1000 }}>
      <div className="card-list">
        {(m.depth !== 'quick' || lostTasks.length > 0) && (
          <Card icon={<OctagonX size={16} aria-hidden className="bad" />} title="Tasks a keyboard cannot complete" n={lostTasks.length}>
            {lostTasks.length ? lostTasks.map((w) => <div key={w.workflow_id} className="impact-line">{tag('Confirmed')}<span>{link(w)}</span></div>)
              : <p className="muted">None confirmed.</p>}
          </Card>
        )}
        {(m.depth === 'quick' || lostControls.length > 0) && (
          <Card icon={<OctagonX size={16} aria-hidden className="bad" />} title="Controls a keyboard cannot use" n={lostControls.length}>
            {lostControls.length ? lostControls.map((w) => <div key={w.workflow_id} className="impact-line">{tag('Confirmed')}<span>{link(w)}</span></div>)
              : <p className="muted">None confirmed.</p>}
          </Card>
        )}
        <Card icon={<RouteIcon size={16} aria-hidden className="warn" />} title="Completed by keyboard only another way" n={degraded.length + alt.length}>
          {degraded.map((w) => <div key={w.workflow_id} className="impact-line">{tag('Observed')}<span>{link(w)}{(w.lost_values || w.lost)?.length ? <> · <span className="bad">loses {(w.lost_values || w.lost).join(', ')}</span></> : null}{w.alternative ? <span className="muted"> · by “{short(w.alternative, 50)}”</span> : null}</span></div>)}
          {alt.map((w) => <div key={w.workflow_id} className="impact-line">{tag('Observed')}<span>{link(w)} <span className="muted">· same outcome by another keyboard route{w.alternative ? `: “${short(w.alternative, 50)}”` : ''}</span></span></div>)}
          {!degraded.length && !alt.length && <p className="muted">{m.depth === 'quick' ? 'Quick audits do not search for alternative routes.' : 'No alternative routes were found.'}</p>}
        </Card>
        <Card icon={<MousePointer2 size={16} aria-hidden className="bad" />} title="Choices available to a mouse only" n={cq.choiceCount}>
          {choices.length ? choices.map((c, i) => (
            <div key={i} className="impact-line">{tag('Observed')}
              <span>
                {c.control ? <b>{c.control}</b> : null}{c.workflow ? <span className="muted"> in “{short(c.workflow, 60)}”</span> : null}
                {Array.isArray(c.options) && c.options.length ? <>: {c.options.join(', ')}</> : null}
                {!c.control && !c.options ? (c.label || c.choice || '') : null}
              </span>
            </div>))
            : <p className="muted">None found.</p>}
        </Card>
        <Card icon={<Keyboard size={16} aria-hidden className={unreachable.length ? 'bad' : 'ok'} />} title="Pages and views unreachable by keyboard" n={`${unreachable.length}${unconfirmed.length ? ` (+${unconfirmed.length} unconfirmed)` : ''} of ${reach.mouse.size}`}>
          {unconfirmed.map((u) => <div key={u.id} className="impact-line">{tag('Unknown')}<span>{u.title || u.path || 'Untitled page'} <span className="mono faint">{u.path}</span> <span className="muted">· the keyboard failed once on the way in; not re-confirmed</span></span></div>)}
          {unreachable.length ? unreachable.map((u) => <div key={u.id} className="impact-line">{tag('Confirmed')}<span>{u.title || u.path || 'Untitled page'} <span className="mono faint">{u.path}</span></span></div>)
            : !unconfirmed.length ? <p className="muted">Every page and view a mouse reached was also reached by keyboard.</p> : null}
        </Card>
        <Card icon={<Wrench size={16} aria-hidden className="ok" />} title="One fix restores" n={restores.length}>
          {restores.length ? restores.slice(0, 12).map(({ f, n }) => (
            <div key={f.id} className="impact-line"><span className="badge success tag" style={{ height: 20, fontSize: 11 }}>+{n.length}</span>
              <span>Fixing <a href={`#/audits/${m.id}/findings?f=${encodeURIComponent(f.id)}`}>{f.title}</a> makes {n.length} more {n.length === 1 ? 'page or view' : 'pages and views'} reachable by keyboard.</span></div>
          )) : <p className="muted">No single barrier is the only way to reach a page.</p>}
          <p className="faint" style={{ fontSize: 12 }}>Computed from the site map: pages reached by mouse only through that control.</p>
        </Card>
        {(imp.additional_cost_usd ?? 0) > 0 && (
          <Card icon={<Info size={16} aria-hidden />} title="Extra cost on the keyboard route" n={usd(imp.additional_cost_usd, 2)}>
            <div className="impact-line">{tag('Unknown')}<span className="muted">{imp.cost_note}</span></div>
          </Card>
        )}
      </div>
      <p className="faint" style={{ fontSize: 12, marginTop: 16 }}>
        <Tooltip text="Confirmed: reproduced from scratch. Observed: seen once in this audit. Unknown: estimated, not measured."><span>What the tags mean</span></Tooltip>
      </p>
    </div>
  );
}

function Card({ icon, title, n, children }: { icon: ReactNode; title: string; n: ReactNode; children: ReactNode }) {
  return (
    <section className="impact-card">
      <div className="ih">{icon}<h2 style={{ fontSize: 13.5 }}>{title}</h2><span className="grow" /><span className="num" style={{ fontWeight: 600 }}>{n}</span></div>
      <div className="ib">{children}</div>
    </section>
  );
}

export function siteLabel(m: AuditModel): string {
  return m.startUrl ? host(m.startUrl) : m.id;
}
