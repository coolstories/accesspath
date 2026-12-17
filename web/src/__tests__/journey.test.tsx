// @vitest-environment jsdom
import { cleanup, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import type { AuditRecord } from '../lib/api';
import { applyRecord, emptyModel } from '../lib/audit';
import { GraphTable } from '../components/graph/GraphView';
import { NAV_ID, buildGraph, outcomeOf, siteNavigation } from '../lib/graph';

// A synthetic site (no real data). Every page carries header links to About (S1) and Contact (S2).
//   S0 Home ── S1 About ── S8 Team
//          ├── S2 Contact
//          ├── S3 Shop ── S6 Cart ──[Checkout: confirmed keyboard barrier]── S7 Checkout ── S10 Receipt
//          ├── S4 Blog ──[Read post: failed by keyboard, not reproduced]── S5 Post
//          └── S9 Careers
// Tasks: T1 "Buy a gift card" starts on S7 (inconclusive); T2 "Subscribe" on S0 is a confirmed barrier at step 2.
const t = 1_800_000_000;
const state = (id: string, path: string, title: string, parent: string | null) =>
  ({ id, url: `https://x.test${path}`, path, title: `${title} | X`, parent, depth: parent ? 1 : 0 });
const edge = (id: string, source: string, target: string | null, label: string, kb: boolean | null) =>
  ({ id, source, target, label, kind: 'navigate', how: 'click', role: 'link', pointer_ok: true, keyboard_ok: kb, control_fp: id, note: kb === false ? 'never received focus' : '' });

const STATES = [
  state('S0', '/', 'Home', null), state('S1', '/about', 'About', 'S0'), state('S2', '/contact', 'Contact', 'S0'),
  state('S3', '/shop', 'Shop', 'S0'), state('S4', '/blog', 'Blog', 'S0'), state('S9', '/careers', 'Careers', 'S0'),
  state('S6', '/cart', 'Cart', 'S3'), state('S5', '/blog/post', 'Post', 'S4'), state('S7', '/checkout', 'Checkout', 'S6'),
  state('S8', '/about/team', 'Team', 'S1'), state('S10', '/receipt', 'Receipt', 'S7'),
];
const EDGES: ReturnType<typeof edge>[] = [
  edge('E-0-3', 'S0', 'S3', 'Shop', true), edge('E-0-4', 'S0', 'S4', 'Blog', true), edge('E-0-9', 'S0', 'S9', 'Careers', true),
  edge('E-1-8', 'S1', 'S8', 'Team', true), edge('E-3-6', 'S3', 'S6', 'Cart', true),
  edge('E-6-7', 'S6', 'S7', 'Checkout', false), edge('E-4-5', 'S4', 'S5', 'Read post', false), edge('E-7-10', 'S7', 'S10', 'Receipt', true),
];
for (const s of STATES) {
  if (s.id !== 'S1') EDGES.push(edge(`H-${s.id}-about`, s.id, 'S1', 'About', true));
  if (s.id !== 'S2') EDGES.push(edge(`H-${s.id}-contact`, s.id, 'S2', 'Contact', true));
}
const kfg = (id: string, edgeId: string, st: string, confirmed: boolean) =>
  ({ workflow: { id, name: `Follow '${id}'`, state: st, steps: [] }, verdict: 'barrier_confirmed', confirmed, verdict_reason: 'r', kfg: { edge: edgeId, how: 'click', kind: 'navigate' }, findings: [] });
const task = (id: string, name: string, st: string, verdict: string, confirmed: boolean, failed: number | null) =>
  ({ workflow: { id, name, state: st, steps: [{ label: 'Open the form' }, { label: 'Choose a plan' }] }, verdict, confirmed, verdict_reason: 'r',
     failed_step: failed, standard_completed: true, keyboard_completed: false, findings: [] });

const RECORD: AuditRecord = {
  id: 'j1', start_url: 'https://x.test/', status: 'finished', phase: 'done', error: null, created_at: t, finished_at: t + 1,
  options: { depth: 'deep', provider: 'local' },
  result: {
    graph: { states: STATES, edges: EDGES, stats: {} },
    workflows: [
      kfg('k-checkout', 'E-6-7', 'S6', true),
      kfg('k-post', 'E-4-5', 'S4', false), // failed once, not reproduced: potential, never "blocked"
      task('T1', 'Buy a gift card', 'S7', 'inconclusive', false, null),
      task('T2', 'Subscribe', 'S0', 'barrier_confirmed', true, 1),
    ],
    impact: {
      unavailable_choices: [
        { workflow: 'Buy a gift card', control: 'Amount', options: ['$25', '$50', '$100'] },
        { workflow: 'Subscribe', control: 'Plan', options: ['Basic', 'Pro'] },
      ],
    },
  },
};

function model() {
  const m = emptyModel('j1');
  applyRecord(m, RECORD);
  return m;
}
const base = { mode: 'both' as const, barriersOnly: false, workflow: null, allLinks: false, expanded: [] as string[] };
const sel = { selected: null, showPath: true, showAffected: true };

describe('journey graph: site navigation grouping', () => {
  it('a link to the same page from most pages becomes one group, not an edge from every page', () => {
    const m = model();
    const nav = siteNavigation(m);
    expect(nav.targets.map((x) => x.id)).toEqual(['S1', 'S2']);
    expect(nav.targets.find((x) => x.id === 'S1')!.pages).toBe(10); // every page except About itself

    const g = buildGraph(m, 'journey', { ...base, allLinks: true }, sel);
    const groups = g.nodes.filter((n) => n.data.kind === 'group');
    expect(groups.map((n) => n.id)).toEqual([NAV_ID]);
    expect(groups[0].data.label).toBe('Site navigation');
    expect(groups[0].data.members!.map((x) => x.id)).toEqual(['S1', 'S2']);
    expect(groups[0].data.hidden).toBe(2); // collapsed by default: no barrier behind them
    expect(g.edges.some((e) => e.source === 'S0' && e.target === NAV_ID)).toBe(true);

    // Expanded: About and Contact hang on the group; even with every link drawn, only the group points at them.
    const g2 = buildGraph(m, 'journey', { ...base, allLinks: true, expanded: [NAV_ID] }, sel);
    expect(g2.nodes.some((n) => n.id === 'S1')).toBe(true);
    expect(g2.edges.filter((e) => e.target === 'S1').map((e) => e.source)).toEqual([NAV_ID]);
    expect(g2.edges.filter((e) => e.target === 'S2').map((e) => e.source)).toEqual([NAV_ID]);
  });

  it('a small site (fewer than three other pages) has no site navigation group', () => {
    const m = emptyModel('s');
    applyRecord(m, { ...RECORD, result: { graph: { states: STATES.slice(0, 3), edges: EDGES.filter((e) => ['S0', 'S1', 'S2'].includes(e.source) && ['S1', 'S2'].includes(e.target!)), stats: {} } } });
    expect(siteNavigation(m).targets).toEqual([]);
    expect(buildGraph(m, 'journey', base, sel).nodes.some((n) => n.data.kind === 'group')).toBe(false);
  });
});

describe('journey graph: branches collapse by default', () => {
  it('keeps the start, every barrier path and the task pages; folds the rest into "more" nodes', () => {
    const m = model();
    const g = buildGraph(m, 'journey', base, sel);
    const states = g.nodes.filter((n) => n.data.kind === 'page' || n.data.kind === 'view').map((n) => n.id).sort();
    // The barrier path S0 → S3 → S6 → S7 and the unconfirmed one S0 → S4 → S5 stay; About, Contact, Team, Careers, Receipt fold.
    expect(states).toEqual(['S0', 'S3', 'S4', 'S5', 'S6', 'S7']);
    expect(g.direction).toBe('RIGHT');
    const more = g.nodes.find((n) => n.id === 'more:S0')!;
    expect(more.data.kind).toBe('more');
    expect(more.data.hidden).toBe(1); // Careers
    expect(g.hiddenCount).toBe(5); // About, Team, Contact, Careers, Receipt
    // Expanding a branch shows its children, with a "Show fewer" node to collapse it again.
    const g2 = buildGraph(m, 'journey', { ...base, expanded: ['more:S0'] }, sel);
    expect(g2.nodes.some((n) => n.id === 'S9')).toBe(true);
    expect(g2.nodes.find((n) => n.id === 'more:S0')!.data.sub).toBe('Show fewer');
  });

  it('keeps the selected route open, through the site navigation group', () => {
    const m = model();
    const g = buildGraph(m, 'journey', base, { selected: 'S8', showPath: true, showAffected: false });
    expect(g.nodes.some((n) => n.id === 'S8')).toBe(true);
    expect(g.nodes.some((n) => n.id === 'S1')).toBe(true);
    const onPath = g.edges.filter((e) => e.onPath).map((e) => `${e.source}>${e.target}`).sort();
    expect(onPath).toEqual([`${NAV_ID}>S1`, `S0>${NAV_ID}`, 'S1>S8'].sort());
  });

  it('barriers-only keeps each barrier with its route', () => {
    const m = model();
    const g = buildGraph(m, 'journey', { ...base, barriersOnly: true }, sel);
    const ids = g.nodes.map((n) => n.id);
    expect(ids).toEqual(expect.arrayContaining(['S0', 'S3', 'S6', 'S7', 'out:S7', 'task:T2']));
    expect(ids).not.toContain('S4');
  });
});

describe('journey graph: blocked transitions', () => {
  it('a confirmed barrier is a blocked edge with its control; a failure not reproduced is unconfirmed, never blocked', () => {
    const m = model();
    const g = buildGraph(m, 'journey', base, sel);
    const intoCheckout = g.edges.find((e) => e.target === 'S7')!;
    expect(intoCheckout.style).toBe('barrier');
    expect(intoCheckout.label).toBe('Keyboard blocked: “Checkout”');
    expect(g.nodes.find((n) => n.id === 'S7')!.data.reach).toBe('barrier');

    const intoPost = g.edges.find((e) => e.target === 'S5')!;
    expect(intoPost.style).toBe('suspected');
    expect(intoPost.label).toContain('Unconfirmed');
    expect(intoPost.label).not.toMatch(/blocked/i);

    // A blocked task names the step that failed.
    const t2 = g.edges.find((e) => e.target === 'task:T2')!;
    expect(t2.style).toBe('barrier');
    expect(t2.label).toBe('Keyboard blocked: “Choose a plan”');
    expect(g.edges.find((e) => e.target === 'task:T1')!.style).toBe('control'); // inconclusive: not drawn as a barrier
  });
});

describe('journey graph: downstream affected outcomes', () => {
  it('attaches "Affects: N tasks, M choices" to the blocked step, from the model\'s reachability and impact', () => {
    const m = model();
    const o = outcomeOf(m, { edgeIds: ['E-6-7'] });
    expect(o.pages).toEqual(['S7', 'S10']);
    expect(o.tasks.map((x) => x.id)).toEqual(['T1']);
    expect(o.choiceCount).toBe(3);

    const g = buildGraph(m, 'journey', base, sel);
    const out = g.nodes.find((n) => n.id === 'out:S7')!;
    expect(out.data.kind).toBe('outcome');
    expect(out.data.label).toBe('Affects: 1 task, 3 choices');
    expect(out.data.sub).toBe('2 pages only a mouse reaches');
    expect(out.data.hidden).toBe(1); // Receipt, behind the barrier, collapsed
    const link = g.edges.find((e) => e.target === 'out:S7')!;
    expect([link.source, link.style]).toEqual(['S7', 'affects']);

    // A blocked task that takes choices away gets its own outcome.
    const t2 = g.nodes.find((n) => n.id === 'out:task:T2')!;
    expect(t2.data.label).toBe('Affects: 1 task, 2 choices');
    // No outcome for the unconfirmed step.
    expect(g.nodes.some((n) => n.id === 'out:S5')).toBe(false);

    // Expanding the outcome shows the affected pages.
    const g2 = buildGraph(m, 'journey', { ...base, expanded: ['out:S7'] }, sel);
    expect(g2.nodes.some((n) => n.id === 'S10')).toBe(true);
  });
});

describe('graph table lists the same groups and blocked steps', () => {
  afterEach(cleanup);
  it('shows the site navigation group, the collapsed branches, and every blocked and unconfirmed step with what it affects', () => {
    const m = model();
    const g = buildGraph(m, 'journey', base, sel);
    render(<GraphTable m={m} g={g} selected={null} onSelect={() => {}} onToggle={() => {}} expanded={[]} />);
    const groups = screen.getByRole('table', { name: 'Groups and collapsed branches' });
    expect(within(groups).getByText('Site navigation')).toBeTruthy();
    expect(within(groups).getAllByText('1 more page').length).toBe(2); // Careers under Home, Receipt under Checkout
    expect(within(groups).getByText('Affects: 1 task, 3 choices')).toBeTruthy();
    const nav = screen.getByRole('table', { name: /Site navigation: links found on most pages/ });
    expect(within(nav).getAllByRole('row').length).toBe(3); // header + About + Contact
    const steps = screen.getByRole('table', { name: 'Blocked and unconfirmed steps' });
    const rows = within(steps).getAllByRole('row').slice(1);
    const barrierEdges = g.edges.filter((e) => e.style === 'barrier' || e.style === 'suspected');
    expect(rows.length).toBe(barrierEdges.length);
    expect(within(steps).getByText('Keyboard blocked: “Checkout”')).toBeTruthy();
    expect(within(steps).getAllByText('Unconfirmed').length).toBe(1);
    expect(within(steps).getByText(/Affects: 1 task, 3 choices/)).toBeTruthy();
  });
});
