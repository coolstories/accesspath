import type { AuditRecord, RawEvent } from '../lib/api';
import { applyEvent, applyRecord, emptyModel } from '../lib/audit';

// A synthetic Deep audit. Pages S0 (home) and S1 (about); V1 is a view S0's "Slots" control opens (mouse only, confirmed).
// Controls: E1 works by keyboard; E2 failed in the crawl but passed its re-test; E3 is a confirmed barrier; E4 was not
// checked by keyboard; E5 is a link in the Tab order (not pressed).
// Tasks: t1 passed, t1v is t1 with another option (passed), t2 confirmed but has a verified keyboard alternative,
// t3 confirmed with no alternative (repair and source patch verified: "resolved"), t4 timed out, t5 identified but not
// run; nav1 checks a page can be reached (failed once).
const t = 1_800_000_000;
const st = (id: string, url: string, title: string, parent: string | null, extra: Record<string, unknown> = {}) =>
  ({ id, url, path: new URL(url).pathname, title, parent, depth: parent ? 1 : 0, ...extra });
const ed = (id: string, source: string, target: string | null, label: string, kb: boolean | null, kind = 'navigate', note = '') =>
  ({ id, source, target, label, kind, how: 'click', role: 'button', pointer_ok: true, keyboard_ok: kb, control_fp: id, note });
const wf = (id: string, name: string, verdict: string, confirmed: boolean, extra: Record<string, unknown> = {}, kind = 'task') =>
  ({ workflow: { id, name, state: 'S0', kind, steps: [] }, verdict, confirmed, verdict_reason: 'r', findings: [], run_id: `run-${id}`, ...extra });
const kfg = (edge: string, name: string, verdict: string, confirmed: boolean, kind = 'navigate') =>
  ({ workflow: { id: `kfg-${edge}`, name, state: 'S0', kind: 'control', steps: [] }, verdict, confirmed, verdict_reason: 'r', findings: [], run_id: '',
     kfg: { edge, how: 'click', kind } });

export const STATES = [
  st('S0', 'https://x.test/', 'Home | X', null),
  st('S1', 'https://x.test/about', 'About | X', 'S0'),
  st('V1', 'https://x.test/', 'Home | X', 'S0', { reveal: 'Slots', how: 'click' }),
];
export const EDGES = [
  ed('E1', 'S0', 'S1', 'About', true),
  ed('E2', 'S0', null, 'Carousel', false, 'effect', 'control never received focus with Tab'),
  ed('E3', 'S0', 'V1', 'Slots', false, 'reveal', 'Enter and Space did nothing'),
  ed('E4', 'S1', null, 'Map', null, 'effect'),
  ed('E5', 'S0', null, 'Contact', true, 'navigate', 'native link in the Tab order: the browser follows it with Enter (not probed)'),
];
const RESULTS = [
  wf('t1', 'Find opening hours', 'no_barrier', false),
  wf('t1v', 'Find opening hours (Sunday)', 'no_barrier', false, { variant_of: 't1' }),
  wf('t2', 'Join newsletter', 'barrier_confirmed', true, { alternative: { keyboard_completed: true, outcome: { outcome_preserved: true }, workflow_name: 'Footer form' } }),
  wf('t3', 'Book a room', 'barrier_confirmed', true, {
    failed_step: 1, repair: { verified: true, attempts: [{ comparison: { verified_fix: true } }] }, source_repair: { verified: true },
  }),
  wf('t4', 'Send a message', 'timeout', false),
  wf('nav1', "Reach 'Spa'", 'barrier_confirmed', false, {}, 'navigation'),
  kfg('E2', "Use 'Carousel'", 'no_barrier', false, 'effect'),
  kfg('E3', "Open 'Slots'", 'barrier_confirmed', true, 'reveal'),
];
const DISCOVERED = ['t1', 't2', 't3', 't4', 't5'].map((id, i) => ({ id, name: ['Find opening hours', 'Join newsletter', 'Book a room', 'Send a message', 'Print a voucher'][i], state: 'S0' }));
const IMPACT = {
  lost_workflows: [{ workflow: 'Book a room', workflow_id: 't3' }, { workflow: "Open 'Slots'", workflow_id: 'kfg-E3' }],
  degraded_workflows: [],
  available_via_alternative: [{ workflow: 'Join newsletter', workflow_id: 't2', alternative: 'Footer form' }],
  unavailable_choices: [{ workflow: 'Book a room', control: 'Room type', options: ['Single', 'Double'] }],
  unavailable_choice_count: 2,
};
const FIXES = [{ finding_id: 'kfg-E3', name: "Open 'Slots'", title: 'Make it a button', why: 'w', before: '<div>', after: '<button>', lang: 'html', verified: true }];

export const RECORD: AuditRecord = {
  id: 'd1', start_url: 'https://x.test/', status: 'finished', phase: 'done', error: null, created_at: t, finished_at: t + 60,
  options: { depth: 'deep', provider: 'local' },
  result: {
    graph: { states: STATES, edges: EDGES, stats: {} },
    workflows: RESULTS, workflows_discovered: DISCOVERED, fixes: FIXES, impact: IMPACT,
    coverage: { candidates: 40, candidates_probed: 12, unexplored_branches: 2 },
  },
};

export function fromRecord() {
  const m = emptyModel('d1');
  applyRecord(m, RECORD);
  return m;
}

export function fromEvents() {
  const m = emptyModel('d1');
  const evs: RawEvent[] = [
    { seq: 1, t, kind: 'status', data: { status: 'running' } },
    ...STATES.map((d, i) => ({ seq: 2 + i, t, kind: 'crawl_state', data: d })),
    ...EDGES.map((d, i) => ({ seq: 10 + i, t, kind: 'crawl_edge', data: d })),
    { seq: 20, t, kind: 'workflows', data: { count: DISCOVERED.length, names: DISCOVERED.map((w) => w.name) } },
    ...RESULTS.map((d, i) => ({ seq: 30 + i, t, kind: 'workflow_result', data: d })),
  ];
  for (const ev of evs) applyEvent(m, ev);
  return m;
}

