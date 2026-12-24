/**
 * The audit as a story, top to bottom, for someone watching on a phone: what was explored, which tasks were tried, and
 * for each confirmed barrier what the mouse user did, where the keyboard user got stuck, how it was reproduced and
 * whether a fix was proven. Every sentence is built from what this audit recorded; nothing is invented.
 */
import { CheckCircle2, CircleDashed, Compass, Keyboard, ListChecks, MousePointer2, RefreshCw, Wrench, XCircle } from 'lucide-react';
import { type ReactNode, useState } from 'react';
import { frameUrl, shotUrl } from '../../lib/api';
import { FSTATUS } from '../ui';
import { type AuditModel, type FindingRec, type FrameRec, type RunRec, auditCounts, isRunning, keysForStep, parseFocusLabel } from '../../lib/audit';
import { host, short } from '../../lib/format';
import { consequence, ownLabel, quoteList, repairItems, reproSteps, revealedBy } from '../../lib/report';
import { Kbd } from '../ui';

/** An agent's step as a person would say it ("activate 'Search'" → Choose “Search”). Unknown forms are kept. */
export function humanStep(raw: string, keyboard = false): string {
  const t = (raw || '').trim();
  let mm = t.match(/^point '(.+?)'(?: = '.*')?$/);
  if (mm) return `${keyboard ? 'Move to' : 'Click'} a spot on the ${mm[1].toLowerCase() === 'map' ? 'map' : `“${mm[1]}”`}`;
  mm = t.match(/^activate '(.+)'$/);
  if (mm) return `Choose “${mm[1]}”`;
  mm = t.match(/^fill '(.+?)' = '(.*)'$/);
  if (mm) return `Type “${mm[2]}” into “${mm[1]}”`;
  mm = t.match(/^select '(.+?)' = '(.*)'$/);
  if (mm) return `Pick “${mm[2]}” in “${mm[1]}”`;
  mm = t.match(/^(check|uncheck|hover|open|expand) '(.+)'$/);
  if (mm) return `${mm[1].charAt(0).toUpperCase()}${mm[1].slice(1)} “${mm[2]}”`;
  return t;
}

/** A keyboard agent's reason for stopping, in plain words when it has a known shape. */
export function humanReason(raw: string): string {
  const t = (raw || '').replace(/^step \d+:\s*/, '').trim();
  const mm = t.match(/^\w+ '(.+)' received focus but (.+?) produced no observable change/);
  if (mm) return `“${mm[1]}” could be reached with Tab, but pressing ${mm[2].replace(/, ([^,]+)$/, ' or $1')} did nothing.`;
  return t;
}

const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

/** The last screenshot of each step of one agent in one run, in step order. */
function stepFrames(m: AuditModel, runId: string, mode: 'standard' | 'keyboard'): FrameRec[] {
  const by = new Map<number, FrameRec>();
  for (const f of m.frames.filter((x) => x.runId === runId && x.mode === mode).sort((a, b) => a.t - b.t)) by.set(f.step ?? 0, f);
  return [...by.entries()].sort((a, b) => a[0] - b[0]).map((e) => e[1]);
}

function StoryShot({ runId, frame, alt, fail }: { runId: string; frame: FrameRec; alt: string; fail?: boolean }) {
  const [dim, setDim] = useState<{ w: number; h: number } | null>(null);
  const [broken, setBroken] = useState(false);
  const r = frame.focusRect;
  if (broken) return <div className="story-noshot">No screenshot was stored for this step</div>;
  return (
    <div className="story-shot">
      <img src={frameUrl(runId, frame.file)} alt={alt} loading="lazy" onError={() => setBroken(true)}
        onLoad={(e) => setDim({ w: e.currentTarget.naturalWidth, h: e.currentTarget.naturalHeight })} />
      {r && dim && <span className={`focusbox${fail ? ' fail' : ''}`} aria-hidden
        style={{ left: `${(r.x / dim.w) * 100}%`, top: `${(r.y / dim.h) * 100}%`, width: `${(r.width / dim.w) * 100}%`, height: `${(r.height / dim.h) * 100}%` }} />}
    </div>
  );
}

function Step({ n, icon, title, children }: { n: number; icon: ReactNode; title: string; children: ReactNode }) {
  return (
    <li className="story-step">
      <div className="story-num" aria-hidden>{n}</div>
      <div className="story-body">
        <h2 className="story-title">{icon}<span><span className="sr-only">Step {n}: </span>{title}</span></h2>
        {children}
      </div>
    </li>
  );
}

function verdictBadge(f: FindingRec) {
  if (f.status === 'confirmed') return <span className="badge danger"><XCircle size={13} aria-hidden />Barrier</span>;
  if (f.status === 'passed' || f.status === 'resolved') return <span className="badge success"><CheckCircle2 size={13} aria-hidden />{f.isTask ? 'Completed by keyboard' : 'Operated by keyboard'}</span>;
  // Anything else: the same words the Findings, Workflows and Graph tabs use for it (Inconclusive, Test did not finish, …).
  const st = FSTATUS[f.status];
  return <span className={`badge ${st.cls}`} title={st.help}>{st.icon}{st.label}</span>;
}

/** One agent's attempt at the task, one screenshot per step. */
function AgentLane({ m, run, mode, f, title }: { m: AuditModel; run: RunRec; mode: 'standard' | 'keyboard'; f: FindingRec; title?: string }) {
  const frames = stepFrames(m, run.runId, mode);
  const a = run.agents[mode];
  const ok = a?.status === 'completed';
  const who = mode === 'standard' ? 'mouse user' : 'keyboard-only user';
  return (
    <div className={`story-lane ${mode}`}>
      <h4>{mode === 'standard' ? <MousePointer2 size={15} aria-hidden /> : <Keyboard size={15} aria-hidden />}
        {title || (mode === 'standard' ? 'With a mouse' : 'With only the keyboard')}</h4>
      {frames.length ? (
        <ol className="story-frames">
          {frames.map((fr) => {
            const step = fr.step ?? 0;
            const said = humanStep(a?.steps[step] || f.steps[step] || fr.caption || `Step ${step + 1}`, mode === 'keyboard');
            const keys = mode === 'keyboard' ? keysForStep(m, run.runId, step) : [];
            const fl = parseFocusLabel(fr.focusLabel);
            const last = fr === frames[frames.length - 1];
            return (
              <li key={`${fr.file}-${step}`}>
                <StoryShot runId={run.runId} frame={fr} alt={`The ${who} at step ${step + 1}: ${said}`} fail={mode === 'keyboard' && last && !ok} />
                <p className="story-cap"><strong>Step {step + 1}.</strong> {said}</p>
                {keys.length > 0 && <p className="story-keys">Keys pressed: {keys.map((k, i) => <Kbd key={i}>{k}</Kbd>)}</p>}
                {fl.role && <p className="story-focus">Keyboard focus on: {fl.role}{fl.name ? ` “${short(fl.name, 60)}”` : ''}</p>}
              </li>
            );
          })}
        </ol>
      ) : <p className="muted">No screenshots were recorded for this run.</p>}
      <p className={`story-result ${ok ? 'ok' : 'bad'}`}>
        {ok ? <CheckCircle2 size={15} aria-hidden /> : <XCircle size={15} aria-hidden />}
        {ok ? 'Finished the task.' : `Stuck${a?.reason ? `: ${humanReason(a.reason)}` : '.'}`}
      </p>
    </div>
  );
}

function BarrierStory({ m, f, i }: { m: AuditModel; f: FindingRec; i: number }) {
  const runs = m.runs.filter((r) => r.workflowId === f.id);
  const confirmedRuns = runs.filter((r) => r.verdict === 'barrier_confirmed');
  const shown = confirmedRuns.find((r) => m.frames.some((x) => x.runId === r.runId)) || confirmedRuns[0];
  const page = m.pages.find((p) => p.id === f.state);
  const fixes = repairItems(m).filter((r) => r.findingId === f.id);
  const proven = fixes.find((r) => r.kind === 'browser_verified' || r.kind === 'source_verified');
  const afterId = f.repair?.after_run_id as string | undefined;
  const fixRun = (afterId && m.runs.find((r) => r.runId === afterId)) || runs.find((r) => r.attempt === 'repair' && r.verdict === 'no_barrier');
  const edge = f.edgeId ? m.edges.find((e) => e.id === f.edgeId) : undefined;
  const effects = consequence(m, f);
  // A control-level barrier: name the control by its own words and say what the keyboard user misses.
  const shows = edge ? revealedBy(m, f) : [];
  const ctl = edge ? ownLabel(edge.label, shows) : '';
  const heading = edge && shows.length && edge.kind === 'reveal'
    ? `A mouse click shows ${quoteList(shows)}. The keyboard cannot open ${shows.length === 1 ? 'it' : 'them'}.`
    : f.name;
  return (
    <article className="story-barrier" aria-labelledby={`sb-${i}`}>
      <h3 id={`sb-${i}`}><XCircle size={17} aria-hidden />{heading}</h3>
      {f.goal && <p><strong>What a visitor wants to do:</strong> {f.goal}</p>}
      {page && <p><strong>Where:</strong> <a href={page.url} target="_blank" rel="noreferrer noopener">{page.label || page.title}</a></p>}

      <h4 className="story-sub">How it found it</h4>
      {shown ? (
        <>
          <p>Two test browsers tried the same task from the same page, one with a mouse and one with only the keyboard (Tab, Enter, Space, the arrow keys and Escape), the way blind people using screen readers and people who cannot use a mouse get around.</p>
          <div className="story-lanes">
            <AgentLane m={m} run={shown} mode="standard" f={f} />
            <AgentLane m={m} run={shown} mode="keyboard" f={f} />
          </div>
        </>
      ) : edge ? (
        <>
          {page?.shot && <img className="story-page" src={shotUrl(m.id, page.shot)} alt={`The page where the control is: ${page.label}`} loading="lazy" />}
          <p><MousePointer2 size={14} aria-hidden /> With a mouse, {edge.how === 'hover' ? 'hovering over' : 'clicking'} “{short(ctl, 80)}” {edge.kind === 'navigate' ? 'opened another page' : edge.kind === 'reveal' ? (shows.length ? `showed ${quoteList(shows)}` : 'showed new content') : 'changed the page'}.</p>
          <p><Keyboard size={14} aria-hidden /> With only the keyboard: {edge.keyboardReachable === false ? 'Tab never reached it.' : edge.note || 'the same thing did not happen.'}</p>
        </>
      ) : <p className="muted">{f.reason}</p>}

      <h4 className="story-sub"><RefreshCw size={14} aria-hidden /> How it made sure</h4>
      <p>{confirmedRuns.length >= 2
        ? `It ran the task again from the start in fresh browsers: the keyboard user got stuck at the same point ${confirmedRuns.length} times out of ${confirmedRuns.length}, and the mouse user finished every time. A barrier is only reported when it repeats like this.`
        : confirmedRuns.length === 1
          ? 'It reproduced the failure from a fresh page before reporting it.'
          : edge?.firstTryFailed === false || edge
            ? 'It retried the keyboard from a freshly loaded page before reporting it.'
            : f.reason}</p>
      {effects.length > 0 && <ul className="story-effects">{effects.map((t, k) => <li key={k}>{t}</li>)}</ul>}

      <h4 className="story-sub"><Wrench size={14} aria-hidden /> The fix it tried</h4>
      {fixes.length ? (
        <>
          <p>{(proven || fixes[0]).why}</p>
          {proven ? (
            <p className="story-result ok"><CheckCircle2 size={15} aria-hidden />
              Proven: with the fix applied in the test browser (the real site was not changed), the keyboard-only user finished the task.</p>
          ) : <p className="story-result bad"><XCircle size={15} aria-hidden />Not proven: the keyboard-only user still could not finish with this fix.</p>}
          {fixRun && m.frames.some((x) => x.runId === fixRun.runId && x.mode === 'keyboard') && (
            <div className="story-lanes one"><AgentLane m={m} run={fixRun} mode="keyboard" f={f} title="With only the keyboard, fix applied" /></div>)}
        </>
      ) : <p className="muted">No fix was attempted for this barrier.</p>}

      <details className="story-repro">
        <summary>Try it yourself</summary>
        <ol>{reproSteps(m, f).map((s, k) => <li key={k}>{s}</li>)}</ol>
      </details>
    </article>
  );
}

export function Story({ m }: { m: AuditModel }) {
  const c = auditCounts(m);
  const site = m.startUrl ? host(m.startUrl) : 'the site';
  const tasks = m.findings.filter((f) => f.isTask);
  const barriers = m.findings.filter((f) => f.status === 'confirmed');
  const passed = tasks.filter((f) => f.status === 'passed' || f.status === 'resolved').length;
  const shots = m.pages.filter((p) => p.shot).slice(0, 8);
  const running = isRunning(m);
  const stopped = !running && (m.status === 'error' || m.status === 'cancelled');
  const nothing = stopped && m.pages.length === 0 && tasks.length === 0 && c.checkedByKeyboard === 0;
  return (
    <div className="story">
      <p className="story-lead">What AccessPath did on <strong>{site}</strong>, step by step{running ? ', so far' : ''}. Everything here was measured in this audit.</p>
      <ol className="story-steps">
        <Step n={1} icon={<Compass size={18} aria-hidden />} title="Explored the site like a visitor">
          {nothing ? <p>Starting from <span className="mono">{short(m.startUrl, 70)}</span>, it stopped before it could open any page.</p> : <p>Starting from <span className="mono">{short(m.startUrl, 70)}</span>, it opened menus and followed links with a mouse and found {plural(m.pages.length, 'page or view', 'pages and views')}.
            On each one it also tried the controls with only the keyboard: {plural(c.checkedByKeyboard, 'control')} checked.</p>}
          {shots.length > 0 && (
            <ul className="story-strip" aria-label="Pages it found (scrolls sideways)" tabIndex={0}>
              {shots.map((p) => <li key={p.id}><img src={shotUrl(m.id, p.shot!)} alt="" loading="lazy" /><span>{short(p.label || p.title, 40)}</span></li>)}
            </ul>
          )}
        </Step>
        <Step n={2} icon={<ListChecks size={18} aria-hidden />} title="Picked everyday tasks to try">
          {tasks.length ? (
            <>
              <p>From what it saw, it chose {plural(c.tasksTested, 'task')} a visitor would do here{tasks.length > c.tasksTested ? `, plus ${plural(tasks.length - c.tasksTested, 'follow-up check')}` : ''}, then tried each one twice: with a mouse and with only the keyboard.
                {' '}{plural(passed, 'task')} worked both ways{barriers.length ? `; ${plural(barriers.filter((b) => b.isTask).length, 'task')} did not work by keyboard` : ''}.</p>
              <ul className="story-tasks">{tasks.map((f) => <li key={f.id}><span>{f.name}</span>{verdictBadge(f)}</li>)}</ul>
            </>
          ) : <p className="muted">{running ? 'Tasks appear here once they are chosen.' : 'This audit did not test tasks.'}</p>}
        </Step>
        <Step n={3} icon={barriers.length ? <XCircle size={18} aria-hidden /> : nothing ? <CircleDashed size={18} aria-hidden /> : <CheckCircle2 size={18} aria-hidden />}
          title={barriers.length ? `Found ${plural(barriers.length, 'barrier')} for keyboard users` : running ? 'Looking for barriers' : nothing ? 'Nothing was tested' : 'Found no confirmed barrier'}>
          {barriers.length ? barriers.map((f, i) => <BarrierStory key={f.id} m={m} f={f} i={i} />)
            : <p>{running ? 'Confirmed barriers appear here as soon as they are reproduced.' : nothing ? 'The audit stopped before it could test anything, so it says nothing about this site. Re-run it to get results.' : `${stopped ? 'The audit stopped early, so parts of the site were not tested. ' : ''}Every task and control it tested also worked with only the keyboard, or the result was not settled. That covers keyboard use of what was tested, not every accessibility requirement: see Automated checks for WCAG violations detected in the page code.`}</p>}
        </Step>
      </ol>
    </div>
  );
}
