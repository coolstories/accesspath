import { describe, expect, it } from 'vitest';
import {
  COUNT_DEFS, PHASES, type FrameRec, actionText, applyEvent, applyRecord, attemptLabel, auditCounts, consequences, emptyModel, keysForStep, keysInNote,
  panelFrame, parseFocusLabel, phaseLabel, phaseText, splitText, verdictLabel,
} from '../lib/audit';

import { EDGES, RECORD, STATES, fromEvents, fromRecord } from './fixtures';

const t = 1_800_000_000;

describe('auditCounts: one definition per number', () => {
  it('counts pages, controls, tasks and results from their single sources', () => {
    const c = auditCounts(fromRecord());
    expect([c.pages, c.views]).toEqual([2, 1]);
    expect([c.reachedByMouse, c.reachedByKeyboard]).toEqual([3, 2]);
    expect([c.interactiveFound, c.clickedToExplore, c.unexplored]).toEqual([40, 12, 2]);
    // Controls: E2's re-test passed, so it counts as working (and as working only on the re-test).
    expect({ mapped: c.controlsMapped, checked: c.checkedByKeyboard, worked: c.workedByKeyboard, retest: c.workedOnRetest, failed: c.failedByKeyboard, not: c.notCheckedByKeyboard })
      .toEqual({ mapped: 5, checked: 4, worked: 3, retest: 1, failed: 1, not: 1 });
    // Tasks: 5 identified, 4 tested (t5 not run); the option variant and the page-reach check are counted apart.
    expect({ id: c.tasksIdentified, tested: c.tasksTested, variants: c.taskVariants, reach: c.pageReachChecks, rows: c.taskResults, controls: c.controlResults })
      .toEqual({ id: 5, tested: 4, variants: 1, reach: 1, rows: 6, controls: 2 });
  });

  it('splits every status into tasks and controls, and the parts add up', () => {
    const c = auditCounts(fromRecord());
    expect(c.passed).toEqual({ total: 3, tasks: 2, controls: 1 });
    expect(c.barriers).toEqual({ total: 3, tasks: 2, controls: 1 }); // includes t3, repaired on a copy: the site still has it
    expect(c.barriersRepaired).toBe(1);
    expect(c.potential).toEqual({ total: 1, tasks: 1, controls: 0 });
    expect(c.unresolved).toEqual({ total: 1, tasks: 1, controls: 0 });
    expect(c.results).toBe(8);
    expect(c.findings).toBe(5);
    expect(c.passed.total + c.findings).toBe(c.results);
    expect(c.barriers.total + c.potential.total + c.unresolved.total).toBe(c.findings);
    expect(c.taskResults + c.controlResults).toBe(c.results);
    expect(splitText(c.barriers)).toBe('2 tasks · 1 control');
    expect(splitText({ total: 0, tasks: 0, controls: 0 })).toBe('');
  });

  it('gives the same counts from the live event stream as from the stored record', () => {
    const a = auditCounts(fromEvents());
    const b = auditCounts(fromRecord());
    for (const k of ['pages', 'views', 'reachedByMouse', 'reachedByKeyboard', 'controlsMapped', 'checkedByKeyboard', 'workedByKeyboard', 'workedOnRetest',
      'tasksIdentified', 'tasksTested', 'taskVariants', 'pageReachChecks', 'results', 'findings'] as const) {
      expect([k, a[k]]).toEqual([k, b[k]]);
    }
    expect(a.passed).toEqual(b.passed);
    expect(a.barriers).toEqual(b.barriers);
    // The live stream carries no crawl coverage: unknown, never zero.
    expect([a.interactiveFound, a.clickedToExplore, a.unexplored]).toEqual([null, null, null]);
  });

  it('reads the crawl statistics when the coverage block is missing, and activation counts only when recorded', () => {
    const m = emptyModel('x');
    applyRecord(m, { ...RECORD, result: { graph: { states: STATES, edges: EDGES, stats: { coverage: { candidates: 9, probed: 4, unexplored_branches: 0 } } } } });
    const c = auditCounts(m);
    expect([c.interactiveFound, c.clickedToExplore, c.unexplored]).toEqual([9, 4, 0]);
    expect([c.reachedByActivation, c.reachedByTabOrderOnly]).toEqual([null, null]);
    expect(c.tasksIdentified).toBeNull();
    m.stats = { ...m.stats, pages_reached_by_activation: 1, pages_reached_by_tab_order_only: 1 };
    expect([auditCounts(m).reachedByActivation, auditCounts(m).reachedByTabOrderOnly]).toEqual([1, 1]);
  });

  it('defines every count with a label and a definition', () => {
    for (const [k, v] of Object.entries(COUNT_DEFS)) {
      expect([k, v.label.length > 0, v.def.length > 20]).toEqual([k, true, true]);
    }
  });
});

describe('consequences', () => {
  it('names blocked tasks, mouse-only choices, verified alternatives and restored functionality, with links', () => {
    const q = consequences(fromRecord());
    expect(q.computed).toBe(true);
    expect(q.blockedTasks).toEqual([{ findingId: 't3', name: 'Book a room', detail: undefined }]);
    // The single control from the keyboard graph is not counted as a task.
    expect(q.blockedControls.map((x) => [x.findingId, x.name])).toEqual([['kfg-E3', '“Slots” opens content only with a mouse']]);
    expect(q.choices).toEqual([{ control: 'Room type', task: 'Book a room', findingId: 't3', options: ['Single', 'Double'] }]);
    expect(q.choiceCount).toBe(2);
    expect(q.alternatives).toEqual([{ findingId: 't2', name: 'Join newsletter', detail: 'by “Footer form”' }]);
    const restored = Object.fromEntries(q.restored.map((x) => [x.findingId, x.detail]));
    expect(Object.keys(restored).sort()).toEqual(['kfg-E3', 't3']);
    expect(restored.t3).toContain('on a test copy');
    expect(restored.t3).toContain('source patch verified');
    expect(restored['kfg-E3']).toContain('fix checked in the test browser');
    expect(restored['kfg-E3']).toContain('1 more page or view reachable by keyboard');
  });

  it('says nothing is computed before the impact analysis exists, and reads degraded losses', () => {
    const m = fromEvents();
    const q = consequences(m);
    expect(q.computed).toBe(false);
    expect(q.blockedTasks).toEqual([]);
    m.impact = { degraded_workflows: [{ workflow: 'Join newsletter', workflow_id: 't2', alternative: 'Footer form', lost_values: ['Weekly digest'] }] };
    expect(consequences(m).degraded[0].detail).toBe('by “Footer form”, loses Weekly digest');
  });
});

describe('phase labels', () => {
  const ENGINE = ['queued', 'crawl', 'discover', 'perceive', 'rehearse', 'test', 'graph verdicts', 'alternatives', 'impact', 'repair', 'fixes', 'done'];
  it('has a plain-language label for every engine phase, never the engine name', () => {
    for (const p of ENGINE) {
      expect(PHASES[p], p).toBeTruthy();
      expect(phaseLabel(p).toLowerCase()).not.toBe(p);
      expect(phaseLabel(p)).not.toMatch(/perceive|rehearse|graph verdicts|kfg/i);
    }
    expect(phaseLabel('perceive')).toBe('Naming controls');
    expect(phaseLabel('some future phase')).toBe('Working');
    expect(phaseLabel(null)).toBe('Working');
  });
  it('writes a timeline sentence for each working phase, including perceive', () => {
    for (const p of ENGINE.filter((x) => x !== 'queued' && x !== 'done')) expect(phaseText(p), p).toBeTruthy();
    expect(phaseText('queued')).toBeNull();
    expect(phaseText('unknown')).toBeNull();
    const m = emptyModel('p');
    applyEvent(m, { seq: 1, t, kind: 'phase', data: { phase: 'perceive' } });
    expect(m.timeline.map((x) => x.text)).toEqual([PHASES.perceive.text]);
  });
  it('words verdicts and run kinds plainly', () => {
    for (const v of ['barrier_confirmed', 'no_barrier', 'barrier_unconfirmed', 'app_failure', 'dependent', 'timeout', 'unverified', 'new_thing']) {
      expect(verdictLabel(v)).not.toContain('_');
    }
    expect(attemptLabel('repeat')).toBe('reproduction');
    expect(actionText({ kind: 'press', key: 'Tab' })).toBe('Press Tab');
  });
});

describe('browser panel placeholders', () => {
  const fr = (mode: 'standard' | 'keyboard', step: number | null, file: string): FrameRec =>
    ({ runId: 'r', mode, t: 0, step, file, caption: file, url: 'https://x.test/', at: 0 });
  const frames = [fr('standard', 0, 's0'), fr('standard', 1, 's1'), fr('standard', 2, 's2'), fr('keyboard', 0, 'k0'), fr('keyboard', 0, 'k0b'), fr('keyboard', 2, 'k2')];

  it('shows the step’s own latest screenshot when there is one', () => {
    const p = panelFrame(frames, 'keyboard', 0, { running: false, agentDone: true });
    expect([p.frame?.file, p.exact, p.placeholder, p.note]).toEqual(['k0b', true, null, null]);
  });
  it('shows the latest earlier screenshot, labelled, when the step was not captured', () => {
    const p = panelFrame(frames, 'keyboard', 1, { running: false, agentDone: true });
    expect([p.frame?.file, p.exact]).toEqual(['k0b', false]);
    expect(p.note).toBe('Step 2 was not captured: showing step 1');
  });
  it('says the agent is behind or stopped when the step is past its last screenshot', () => {
    const fs = frames.filter((f) => f.file !== 'k2');
    expect(panelFrame(fs, 'keyboard', 2, { running: true, agentDone: false }).note).toContain('has not reached step 3 yet');
    expect(panelFrame(fs, 'keyboard', 2, { running: false, agentDone: true }).note).toContain('stopped before step 3');
  });
  it('never leaves a panel blank: a placeholder says why there is no screenshot', () => {
    expect(panelFrame([], 'standard', 0, { running: true, agentDone: false }).placeholder).toBe('Waiting for the first screenshot from this agent');
    expect(panelFrame([], 'standard', 0, { running: false, agentDone: true }).placeholder).toBe('No screenshot was recorded for this agent in this run');
    const later = [fr('keyboard', 3, 'k3')];
    expect(panelFrame(later, 'keyboard', 1, { running: false, agentDone: true }).placeholder).toBe('This step was not captured');
    expect(panelFrame(later, 'keyboard', 1, { running: true, agentDone: false }).placeholder).toBe('Waiting for this step’s screenshot');
    for (const [mode, step] of [['standard', 0], ['standard', 5], ['keyboard', 1], ['keyboard', 9]] as const) {
      const p = panelFrame(frames, mode, step, { running: false, agentDone: true });
      expect(p.frame != null || !!p.placeholder).toBe(true);
    }
  });
  it('fills the rows from real actions and notes only', () => {
    const m = emptyModel('k');
    const press = (seq: number, key: string, step: number) => applyEvent(m, { seq, t, kind: 'action', data: { run_id: 'r', mode: 'keyboard', seq, action: { kind: 'press', key }, step_index: step } });
    press(1, 'Tab', 0); press(2, 'Tab', 0); press(3, 'Tab', 0); press(4, 'Enter', 0); press(5, 'Space', 1);
    applyEvent(m, { seq: 6, t, kind: 'action', data: { run_id: 'r', mode: 'standard', seq: 6, action: { kind: 'click', x: 1, y: 1 }, step_index: 0 } });
    expect(keysForStep(m, 'r', 0)).toEqual(['Tab ×3', 'Enter']);
    expect(keysForStep(m, 'r', 1)).toEqual(['Space']);
    expect(keysForStep(m, 'r', 2)).toEqual([]);
    expect(keysInNote('control never received focus with Tab; Enter did nothing')).toEqual(['Tab', 'Enter']);
    expect(keysInNote('')).toEqual([]);
    expect(parseFocusLabel("button 'Book now'")).toEqual({ role: 'button', name: 'Book now' });
    expect(parseFocusLabel('document body')).toEqual({ role: null, name: null });
    expect(parseFocusLabel('link')).toEqual({ role: 'link', name: null });
  });
});
