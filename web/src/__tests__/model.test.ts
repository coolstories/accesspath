import { describe, expect, it } from 'vitest';
import type { AuditRecord, RawEvent } from '../lib/api';
import { applyEvent, applyRecord, emptyModel, findingStatus, reachability, restoredBy, stateReach, unreachablePages } from '../lib/audit';
import { parseUnifiedDiff, snippetDiff } from '../lib/diff';
import { buildGraph, defaultExpanded, routeTo } from '../lib/graph';
import { consequence, fixKind, repairItems, reproSteps, similarKey, revealedBy, ownLabel } from '../lib/report';

// A small synthetic audit: S0 (home) → S1 (about) by keyboard; S0 → S2 (spa) by mouse only (confirmed);
// S2 → S3 (gallery); S0 → V1 (a menu view) with a time slot row that fails by keyboard.
const t = 1_800_000_000;
const state = (id: string, url: string, title: string, parent: string | null, extra: Record<string, unknown> = {}) =>
  ({ id, url, path: new URL(url).pathname, title, parent, depth: parent ? 1 : 0, ...extra });
const edge = (id: string, source: string, target: string | null, label: string, kb: boolean | null, kind = 'navigate', extra: Record<string, unknown> = {}) =>
  ({ id, source, target, label, kind, how: 'click', role: 'link', pointer_ok: true, keyboard_ok: kb, control_fp: id, note: kb === false ? 'control never received focus with Tab' : '', ...extra });
const result = (id: string, name: string, st: string, edgeId: string, confirmed: boolean, verdict: string, kind = 'navigate') =>
  ({ workflow: { id, name, state: st, steps: [] }, verdict, confirmed, verdict_reason: 'r', kfg: { edge: edgeId, how: 'click', kind }, findings: [], run_id: `run-${id}` });

const EVENTS: RawEvent[] = [
  { seq: 1, t, kind: 'status', data: { status: 'running' } },
  { seq: 2, t, kind: 'phase', data: { phase: 'crawl' } },
  { seq: 3, t: t + 1, kind: 'crawl_state', data: state('S0', 'https://x.test/home', 'Home | X', null) },
  { seq: 4, t: t + 2, kind: 'crawl_state', data: state('S1', 'https://x.test/about', 'About | X', 'S0') },
  { seq: 5, t: t + 3, kind: 'crawl_edge', data: edge('E1', 'S0', 'S1', 'About', true) },
  { seq: 6, t: t + 4, kind: 'crawl_state', data: state('S2', 'https://x.test/spa', 'Spa | X', 'S0') },
  { seq: 7, t: t + 5, kind: 'crawl_edge', data: edge('E2', 'S0', 'S2', 'Spa promo', false) },
  { seq: 8, t: t + 6, kind: 'crawl_state', data: state('S3', 'https://x.test/gallery', 'Gallery | X', 'S2') },
  { seq: 9, t: t + 7, kind: 'crawl_edge', data: edge('E3', 'S2', 'S3', 'Gallery', true) },
  { seq: 10, t: t + 8, kind: 'crawl_state', data: state('V1', 'https://x.test/home', 'Home | X', 'S0', { reveal: 'Choose a time', how: 'click' }) },
  { seq: 11, t: t + 9, kind: 'crawl_edge', data: edge('E4', 'V1', null, '06:00', false, 'effect') },
  { seq: 12, t: t + 9, kind: 'crawl_edge', data: edge('E5', 'V1', null, '06:30', false, 'effect') },
  { seq: 13, t: t + 10, kind: 'workflow_result', data: result('k-E2', "Follow 'Spa promo'", 'S0', 'E2', true, 'barrier_confirmed') },
  { seq: 14, t: t + 11, kind: 'workflow_result', data: result('k-E4', "Use '06:00'", 'V1', 'E4', true, 'barrier_confirmed', 'effect') },
  { seq: 15, t: t + 11, kind: 'workflow_result', data: result('k-E5', "Use '06:30'", 'V1', 'E5', false, 'barrier_confirmed', 'effect') },
  { seq: 16, t: t + 12, kind: 'fix', data: { finding_id: 'k-E2', name: "Follow 'Spa promo'", title: 'Make it a real link', why: 'w', before: '<div id="p">Spa</div>', after: '<a href="/spa">Spa</a>', lang: 'html', verified: true, note: 'with the fix, the keyboard reached with 2 Tab press(es)' } },
  { seq: 17, t: t + 12, kind: 'fix', data: { finding_id: 'k-E4', name: "Use '06:00'", title: 'Make Enter work', why: 'w', before: '<span>06:00</span>', after: '<button>06:00</button>', lang: 'html', verified: false, note: 'with the fix, the keyboard still fails (x)' } },
  { seq: 18, t: t + 13, kind: 'status', data: { status: 'finished' } },
];

const RECORD: AuditRecord = {
  id: 'a1', start_url: 'https://x.test/home', status: 'finished', phase: 'done', error: null, created_at: t, finished_at: t + 13,
  options: { depth: 'quick', provider: 'local' },
  result: {
    graph: {
      states: EVENTS.filter((e) => e.kind === 'crawl_state').map((e) => e.data),
      edges: EVENTS.filter((e) => e.kind === 'crawl_edge').map((e) => e.data),
      stats: {},
    },
    workflows: EVENTS.filter((e) => e.kind === 'workflow_result').map((e) => e.data),
    fixes: EVENTS.filter((e) => e.kind === 'fix').map((e) => e.data),
  },
};

function fromEvents() {
  const m = emptyModel('a1');
  for (const ev of EVENTS) applyEvent(m, ev);
  return m;
}
function fromRecord() {
  const m = emptyModel('a1');
  applyRecord(m, RECORD);
  return m;
}

describe('audit model', () => {
  it('builds the same pages, edges and findings from the event stream and from the stored record', () => {
    const a = fromEvents();
    const b = fromRecord();
    expect(a.pages.map((p) => [p.id, p.kind, p.parent])).toEqual(b.pages.map((p) => [p.id, p.kind, p.parent]));
    expect(a.edges.map((e) => [e.id, e.keyboardOk])).toEqual(b.edges.map((e) => [e.id, e.keyboardOk]));
    expect(a.findings.map((f) => [f.id, f.status])).toEqual(b.findings.map((f) => [f.id, f.status]));
    expect(Object.keys(a.fixes).sort()).toEqual(Object.keys(b.fixes).sort());
  });

  it('labels in-page views and pages', () => {
    const m = fromEvents();
    expect(m.pages.find((p) => p.id === 'V1')?.kind).toBe('view');
    expect(m.pages.find((p) => p.id === 'V1')?.label).toContain('Choose a time');
    expect(m.pages.find((p) => p.id === 'S1')?.label).toBe('About');
  });

  it('maps verdicts to the status taxonomy without inventing barriers', () => {
    expect(findingStatus({ verdict: 'barrier_confirmed', confirmed: true })).toBe('confirmed');
    expect(findingStatus({ verdict: 'barrier_confirmed', confirmed: false })).toBe('potential');
    expect(findingStatus({ verdict: 'no_barrier' })).toBe('passed');
    expect(findingStatus({ verdict: 'dependent' })).toBe('dependent');
    expect(findingStatus({ verdict: 'timeout' })).toBe('agent_failure');
    expect(findingStatus({ verdict: 'app_failure' })).toBe('site_error');
    expect(findingStatus({ verdict: 'something new' })).toBe('inconclusive');
    // Resolved needs a verified repair AND a verified source repair.
    expect(findingStatus({ verdict: 'barrier_confirmed', confirmed: true, repair: { verified: true, attempts: [{ comparison: { verified_fix: true } }] } })).toBe('confirmed');
    expect(findingStatus({ verdict: 'barrier_confirmed', confirmed: true, repair: { verified: true, attempts: [{ comparison: { verified_fix: true } }] }, source_repair: { verified: true } })).toBe('resolved');
  });

  it('writes timeline sentences for barriers and fixes', () => {
    const m = fromEvents();
    const texts = m.timeline.map((x) => x.text);
    expect(texts.some((x) => x.startsWith('Barrier confirmed'))).toBe(true);
    expect(texts.some((x) => x.startsWith('Fix verified in the browser'))).toBe(true);
    expect(texts.some((x) => x.startsWith('Fix written, not verified'))).toBe(true);
    expect(texts).toContain('Audit finished');
  });
});

describe('reachability and impact', () => {
  it('finds what the keyboard reaches and what only the mouse reaches', () => {
    const m = fromEvents();
    const r = reachability(m.pages, m.edges, null);
    expect([...r.mouse].sort()).toEqual(['S0', 'S1', 'S2', 'S3', 'V1']);
    expect(r.keyboard.has('S1')).toBe(true);
    expect(r.keyboard.has('S2')).toBe(false);
    expect(r.keyboard.has('S3')).toBe(false); // only through the barrier
    expect(stateReach(m, r, 'S2')).toBe('barrier');
    expect(stateReach(m, r, 'S3')).toBe('suspected'); // blocked upstream, not itself behind a confirmed edge
  });

  it('computes what one fix restores (downstream impact)', () => {
    const m = fromEvents();
    expect(restoredBy(m, 'E2').sort()).toEqual(['S2', 'S3']);
    expect(restoredBy(m, 'E1')).toEqual([]);
  });

  it('honours the stored list of keyboard-unreachable states', () => {
    const m = fromEvents();
    const r = reachability(m.pages, m.edges, { keyboard_unreachable_states: ['S2', 'S3'] });
    expect(r.keyboard.has('S2')).toBe(false);
    expect(r.keyboard.has('V1')).toBe(true);
  });
});

describe('re-test verdicts outrank the first keyboard try', () => {
  // Like a rotating carousel: the crawl's first keyboard try fails, the re-test from a fresh page passes.
  const events: RawEvent[] = [
    { seq: 1, t, kind: 'crawl_state', data: state('S0', 'https://x.test/home', 'Home | X', null) },
    { seq: 2, t, kind: 'crawl_state', data: state('S1', 'https://x.test/deal', 'Deal | X', 'S0') },
    { seq: 3, t, kind: 'crawl_state', data: state('S2', 'https://x.test/spa', 'Spa | X', 'S0') },
    { seq: 4, t, kind: 'crawl_edge', data: edge('E1', 'S0', 'S1', 'Deal slide', false) },
    { seq: 5, t, kind: 'crawl_edge', data: edge('E2', 'S0', 'S2', 'Spa promo', false) },
    { seq: 6, t, kind: 'workflow_result', data: result('k-E1', "Follow 'Deal slide'", 'S0', 'E1', false, 'no_barrier') },
    { seq: 7, t, kind: 'workflow_result', data: result('k-E2', "Follow 'Spa promo'", 'S0', 'E2', false, 'inconclusive') },
  ];
  it('a passed re-test makes the control count as working, and says the first try failed', () => {
    const m = emptyModel('r');
    for (const ev of events) applyEvent(m, ev);
    const e1 = m.edges.find((e) => e.id === 'E1')!;
    expect(e1.keyboardOk).toBe(true);
    expect(e1.firstTryFailed).toBe(true);
    expect(e1.note).toContain('first try');
    expect(m.edges.find((e) => e.id === 'E2')!.keyboardOk).toBe(false);
  });
  it('the engine\'s first-pass unreachable list is not trusted once a re-test overturned it', () => {
    const m = emptyModel('r');
    for (const ev of events) applyEvent(m, ev);
    const r = reachability(m.pages, m.edges, { keyboard_unreachable_states: ['S1', 'S2'] });
    expect(r.keyboard.has('S1')).toBe(true);
    const u = unreachablePages(m, r);
    expect(u.map((x) => [x.page.id, x.confirmed])).toEqual([['S2', false]]);
  });
  it('the order of edge and verdict does not matter', () => {
    const m = emptyModel('r');
    for (const ev of [events[0], events[1], events[5], events[3]]) applyEvent(m, ev);
    expect(m.edges.find((e) => e.id === 'E1')!.keyboardOk).toBe(true);
  });
});

describe('graph model', () => {
  const base = { mode: 'both' as const, barriersOnly: false, workflow: null, allLinks: false, expanded: [] as string[] };
  const sel = { selected: null, showPath: true, showAffected: true };

  it('structure view: one node per page and view, a tree of edges, the barrier edge marked', () => {
    const m = fromEvents();
    const g = buildGraph(m, 'structure', base, sel);
    expect(g.nodes.map((n) => n.id).sort()).toEqual(['S0', 'S1', 'S2', 'S3', 'V1']);
    expect(g.direction).toBe('DOWN');
    const toSpa = g.edges.find((e) => e.target === 'S2')!;
    expect(toSpa.style).toBe('barrier');
    expect(toSpa.label).toContain('mouse only');
    expect(g.edges.find((e) => e.target === 'S1')!.style).toBe('nav');
  });

  it('access view groups similar controls and keeps failing ones visible when collapsed', () => {
    const m = fromEvents();
    const g = buildGraph(m, 'access', base, sel);
    const ctl = g.nodes.filter((n) => n.data.kind === 'control');
    // E2 (barrier) on S0, and E4 (barrier) + E5 (failed, not confirmed) on V1: different results are not grouped.
    expect(ctl.map((n) => n.data.edge!.id).sort()).toEqual(['E2', 'E4', 'E5']);
    expect(ctl.find((n) => n.data.edge!.id === 'E4')!.data.reach).toBe('barrier');
    expect(ctl.find((n) => n.data.edge!.id === 'E5')!.data.reach).toBe('suspected');
    // Expanding S0 shows its working control too.
    const g2 = buildGraph(m, 'access', { ...base, expanded: ['S0'] }, sel);
    expect(g2.nodes.some((n) => n.id === 'c:E1')).toBe(true);
  });

  it('highlights the route from the start and what a barrier blocks', () => {
    const m = fromEvents();
    const g = buildGraph(m, 'structure', base, { selected: 'S3', showPath: true, showAffected: false });
    expect(g.nodes.filter((n) => n.data.onPath).map((n) => n.id).sort()).toEqual(['S0', 'S2', 'S3']);
    expect(g.edges.filter((e) => e.onPath).length).toBe(2);
    const g2 = buildGraph(m, 'access', base, { selected: 'c:E2', showPath: false, showAffected: true });
    expect(g2.nodes.filter((n) => n.data.affected).map((n) => n.id).sort()).toEqual(['S2', 'S3']);
  });

  it('barriers-only keeps each barrier with its route from the start', () => {
    const m = fromEvents();
    const g = buildGraph(m, 'structure', { ...base, barriersOnly: true }, sel);
    // S2 is blocked; V1 holds a confirmed barrier (06:00); S0 is their route. S1 and S3 are dropped.
    expect(g.nodes.map((n) => n.id).sort()).toEqual(['S0', 'S2', 'V1']);
  });

  it('keyboard mode dims what the keyboard cannot reach', () => {
    const m = fromEvents();
    const g = buildGraph(m, 'structure', { ...base, mode: 'keyboard' }, sel);
    expect(g.nodes.find((n) => n.id === 'S3')!.data.dim).toBe(true);
    expect(g.nodes.find((n) => n.id === 'S1')!.data.dim).toBe(false);
  });

  it('routes and default expansion', () => {
    const m = fromEvents();
    expect(routeTo(m, 'S3').edges.map((e) => e.id)).toEqual(['E2', 'E3']);
    expect(defaultExpanded(m).sort()).toEqual(['S0', 'V1']);
  });
});

describe('wide fan-outs fold', () => {
  it('shows 5 of 14 leaf pages plus a "more pages" node, keeps the one with a barrier, and expands on request', () => {
    const m = emptyModel('w');
    applyEvent(m, { seq: 1, t, kind: 'crawl_state', data: state('S0', 'https://x.test/', 'Home | X', null) });
    for (let i = 1; i <= 14; i++) {
      applyEvent(m, { seq: 1 + i * 2, t, kind: 'crawl_state', data: state(`S${i}`, `https://x.test/p${i}`, `P${i} | X`, 'S0') });
      applyEvent(m, { seq: 2 + i * 2, t, kind: 'crawl_edge', data: edge(`E${i}`, 'S0', `S${i}`, `P${i}`, i !== 13) });
    }
    applyEvent(m, { seq: 99, t, kind: 'workflow_result', data: result('k-E13', "Follow 'P13'", 'S0', 'E13', true, 'barrier_confirmed') });
    const base = { mode: 'both' as const, barriersOnly: false, workflow: null, allLinks: false, expanded: [] as string[] };
    const sel = { selected: null, showPath: true, showAffected: true };
    const g = buildGraph(m, 'structure', base, sel);
    const pages = g.nodes.filter((n) => n.data.kind === 'page').map((n) => n.id);
    expect(pages.length).toBe(1 + 5);
    expect(pages).toContain('S13');
    const more = g.nodes.find((n) => n.id === 'more:S0')!;
    expect(more.data.hidden).toBe(9);
    const g2 = buildGraph(m, 'structure', { ...base, expanded: ['more:S0'] }, sel);
    expect(g2.nodes.filter((n) => n.data.kind === 'page').length).toBe(15);
    expect(g2.nodes.find((n) => n.id === 'more:S0')!.data.label).toContain('All 14');
  });
});

describe('report helpers', () => {
  it('never calls an unchecked or failed fix verified', () => {
    const m = fromEvents();
    expect(fixKind(m.fixes['k-E2'])).toBe('browser_verified');
    expect(fixKind(m.fixes['k-E4'])).toBe('failed');
    expect(fixKind({ ...m.fixes['k-E4'], note: 'the check did not finish: Timeout' })).toBe('unverified');
    const items = repairItems(m);
    const failed = items.find((r) => r.findingId === 'k-E4')!;
    expect(failed.verification.find((v) => v.label === 'Mouse')!.after).toBe('Not measured');
    expect(failed.verification.find((v) => v.label === 'Keyboard')!.after).toBe('Still fails');
  });

  it('writes reproduction steps from the route and the action', () => {
    const m = fromEvents();
    const f = m.findings.find((x) => x.id === 'k-E2')!;
    const steps = reproSteps(m, f);
    expect(steps[0]).toBe('Open https://x.test/home');
    expect(steps.some((s) => s.includes('Tab to “Spa promo”'))).toBe(true);
    expect(consequence(m, f)[0]).toContain('2 pages and views');
  });

  it('groups similar controls on the same page', () => {
    const m = fromEvents();
    const a = m.findings.find((x) => x.id === 'k-E4')!;
    const b = { ...m.findings.find((x) => x.id === 'k-E5')!, how: a.how, kind: a.kind };
    expect(similarKey(a)).toBe(similarKey(b));
  });
});

describe('diff', () => {
  it('parses unified diffs with line numbers', () => {
    const lines = parseUnifiedDiff('--- a/x.html\n+++ b/x.html\n@@ -3,2 +3,2 @@\n ctx\n-old\n+new\n');
    expect(lines.map((l) => l.kind)).toEqual(['file', 'file', 'hunk', 'ctx', 'del', 'add']);
    expect(lines[3]).toMatchObject({ oldNo: 3, newNo: 3 });
    expect(lines[4]).toMatchObject({ oldNo: 4, newNo: null });
    expect(lines[5]).toMatchObject({ oldNo: null, newNo: 4 });
  });

  it('diffs snippets with removals before additions', () => {
    const lines = snippetDiff('<div>\nx\n</div>', '<button>\nx\n</button>');
    expect(lines.map((l) => l.kind)).toEqual(['del', 'add', 'ctx', 'del', 'add']);
  });
});

describe('a mouse-only control: what it reveals, by name', () => {
  const f = (id: string, name: string, status: string) => ({ id, name, status, edgeId: id === 'kfg-E5' ? 'E5' : undefined }) as any;
  const m = { findings: [
    f('kfg-E5', "Show what 'Pin Set as Current Location Plan a Trip' reveals", 'confirmed'),
    f('kfg-E5d1', "Use 'Pin Set as Current Location Plan a Trip' in what 'Pin Set as Current Location Plan a Trip' opens", 'dependent'),
    f('kfg-E5d2', "Use 'Close Popup' in what 'Pin Set as Current Location Plan a Trip' opens", 'dependent'),
    f('kfg-E5d3', "Use 'Set as Current Location' in what 'Pin Set as Current Location Plan a Trip' opens", 'dependent'),
    f('kfg-E5d4', "Use 'Set Current Location Icon' in what 'Pin Set as Current Location Plan a Trip' opens", 'dependent'),
    f('kfg-E5d5', "Use 'Plan a Trip' in what 'Pin Set as Current Location Plan a Trip' opens", 'dependent'),
    f('kfg-E5d6', "Use 'img' in what 'Pin Set as Current Location Plan a Trip' opens", 'dependent'),
    f('kfg-E50d1', "Use 'Other' in what 'X' opens", 'dependent'),
  ] } as any;
  it('names the revealed controls and the control by its own words', () => {
    const shows = revealedBy(m, m.findings[0]);
    expect(shows).toEqual(['Set as Current Location', 'Plan a Trip']);
    expect(ownLabel('Pin Set as Current Location Plan a Trip', shows)).toBe('Pin');
    expect(ownLabel('Plan a Trip', ['Plan a Trip'])).toBe('Plan a Trip');
  });
});
