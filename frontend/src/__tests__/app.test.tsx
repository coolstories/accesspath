import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { App, parseHash } from '../App';
import { reduceLive } from '../pages/Run';
import type { LiveEvent } from '../types';

const scenarios = [
  {
    id: 'ctrl-div-button-registration', title: 'Student portal account creation', workflow: 'Account registration',
    objective: 'Create an account', variants: ['broken', 'fixed'],
    steps: [{ action: 'fill', target: 'Full name', value: 'Sam Rivera' }, { action: 'activate', target: 'Create account' }],
    completion: { text_present: 'Account created' }, url: { broken: 'http://x/broken', fixed: 'http://x/fixed' },
  },
  {
    id: 'ok-native-registration', title: 'Patient portal registration', workflow: 'Account registration',
    objective: 'Create a patient account', variants: ['accessible'], steps: [{ action: 'activate', target: 'Create account' }],
    completion: {}, url: { accessible: 'http://x/a' },
  },
];

const trace = (mode: string, status: string, stepStatus: string) => ({
  run_id: 'r', mode, status, status_reason: '', duration_s: 1.5, actions: [
    { seq: 1, t: 0.1, action: { kind: 'press', key: 'Tab' }, allowed: true, step_index: 0, focus_label: "textbox 'Full name'" },
  ], denials: [], frames: [], blocked_requests: [], page_errors: [],
  verification: { verified: status === 'completed', message: 'm', checks: [] },
  steps: [{ index: 0, step: { action: 'activate', target: 'Create account' }, status: stepStatus, failure_kind: stepStatus === 'failed' ? 'unreachable' : null,
    message: stepStatus === 'failed' ? 'never received focus' : '', key_presses: 3, actions: 3, attempts: 1, notes: [], sweeps: [], started_t: 0, ended_t: 1 }],
});

const finishedRun = {
  id: '20261205-120000-abcdef', kind: 'differential', scenario_id: 'ctrl-div-button-registration', variant: 'broken',
  execution_mode: 'deterministic', status: 'finished', verdict: 'barrier_confirmed', created_at: 1765000000, finished_at: 1765000010,
  task: { id: 't', title: 'Student portal account creation', objective: 'Create an account', start_url: 'http://x', steps: [] },
  extra: {},
  report: {
    run_id: '20261205-120000-abcdef', verdict: 'barrier_confirmed', verdict_reason: 'Control cannot be reached', execution_mode: 'deterministic',
    task: { id: 't', title: 'T', objective: 'O', start_url: 'http://x', steps: [] },
    standard: trace('standard', 'completed', 'ok'), keyboard: trace('keyboard', 'blocked', 'failed'),
    milestones: [{ index: 0, label: "activate 'Create account'", standard: 'ok', keyboard: 'failed' }],
    first_divergence: { index: 0, milestone: "activate 'Create account'", standard: 'completed', keyboard: 'unreachable' },
    findings: [{
      id: 'F-1', kind: 'unreachable', title: 'Control cannot be reached with the keyboard', severity: 'critical', confidence: 'high', blocking: true,
      step_index: 0, milestone: "activate 'Create account'", element: { tag: 'div', name: 'Create account', outer_html: '<div class="btn">Create account</div>' },
      expected: 'Reachable', observed: 'Never focused', reproduction: ['Open x', 'Press Tab x5'], evidence: [{ type: 'tab_sweep', source: 'keyboard agent trace', detail: 'cycle' }],
      wcag: [{ sc: '2.1.1', name: 'Keyboard', level: 'A', url: 'https://www.w3.org/WAI/WCAG22/Understanding/keyboard.html' }],
      remediation: 'Use a native button.', remediation_source: 'rule-based', source: 'automated-observation', related_axe: [],
    }],
    axe_summary: { states_scanned: 3, rules: [] }, metrics: {},
  },
};

function mockFetch(routes: Record<string, unknown>) {
  return vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    const key = Object.keys(routes).find((k) => url.startsWith(k));
    if (!key) return new Response(JSON.stringify({ detail: 'not found' }), { status: 404 });
    return new Response(JSON.stringify(routes[key]), { status: 200, headers: { 'Content-Type': 'application/json' } });
  });
}

beforeEach(() => {
  window.location.hash = '';
});
afterEach(() => {
  vi.unstubAllGlobals();
});

describe('routing', () => {
  it('parses hashes', () => {
    expect(parseHash('#/runs/abc')).toEqual({ name: 'run', id: 'abc' });
    expect(parseHash('#/runs')).toEqual({ name: 'runs' });
    expect(parseHash('#/benchmark')).toEqual({ name: 'benchmark' });
    expect(parseHash('')).toEqual({ name: 'explore' });
    expect(parseHash('#/test')).toEqual({ name: 'configure' });
    expect(parseHash('#/explorations/x1')).toEqual({ name: 'exploration', id: 'x1' });
  });
});

describe('configure page', () => {
  beforeEach(() => {
    window.location.hash = '#/test';
  });

  it('renders scenarios and their steps', async () => {
    vi.stubGlobal('fetch', mockFetch({ '/api/scenarios': scenarios, '/api/config': { authorized_origins: [], llm: { provider: 'none' } } }));
    render(<App />);
    expect(await screen.findByRole('heading', { name: 'Student portal account creation' })).toBeInTheDocument();
    expect(screen.getByText('Sam Rivera')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Run differential test' })).toBeEnabled();
  });

  it('is operable with the keyboard: skip link, nav, tabs with arrow keys', async () => {
    vi.stubGlobal('fetch', mockFetch({ '/api/scenarios': scenarios, '/api/config': { authorized_origins: ['http://127.0.0.1:8766'], llm: { provider: 'none' } } }));
    const user = userEvent.setup();
    render(<App />);
    await screen.findByRole('heading', { name: 'Student portal account creation' });
    await user.tab();
    expect(screen.getByRole('link', { name: 'Skip to content' })).toHaveFocus();
    await user.tab();
    expect(screen.getByRole('link', { name: 'Explore' })).toHaveFocus();
    await user.tab();
    expect(screen.getByRole('link', { name: 'Single test' })).toHaveFocus();
    await user.tab();
    await user.tab();
    await user.tab();
    expect(screen.getByRole('tab', { name: 'Benchmark scenario' })).toHaveFocus();
    await user.keyboard('{ArrowRight}');
    const urlTab = screen.getByRole('tab', { name: 'Authorized URL' });
    expect(urlTab).toHaveFocus();
    expect(urlTab).toHaveAttribute('aria-selected', 'true');
    expect(await screen.findByLabelText('Start URL')).toBeInTheDocument();
  });

  it('selects a different scenario with the keyboard', async () => {
    vi.stubGlobal('fetch', mockFetch({ '/api/scenarios': scenarios, '/api/config': {} }));
    const user = userEvent.setup();
    render(<App />);
    const radio = await screen.findByRole('radio', { name: /ctrl-div-button-registration/ });
    radio.focus();
    await user.keyboard('{ArrowDown}');
    expect(await screen.findByRole('heading', { name: 'Patient portal registration' })).toBeInTheDocument();
  });
});

describe('run page', () => {
  it('shows verdict, divergence, findings with WCAG links and remediation label', async () => {
    window.location.hash = `#/runs/${finishedRun.id}`;
    vi.stubGlobal('fetch', mockFetch({ [`/api/runs/${finishedRun.id}`]: finishedRun }));
    render(<App />);
    expect((await screen.findAllByText('Barrier confirmed')).length).toBeGreaterThan(0);
    expect(screen.getByRole('heading', { name: 'Control cannot be reached with the keyboard' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /2.1.1 Keyboard/ })).toHaveAttribute('href', 'https://www.w3.org/WAI/WCAG22/Understanding/keyboard.html');
    expect(screen.getByText(/not verified until a retest passes/)).toBeInTheDocument();
    const kbPanel = screen.getByRole('region', { name: 'Keyboard-only agent' });
    expect(within(kbPanel).getByText('Blocked')).toBeInTheDocument();
    expect(within(kbPanel).getByText(/never received focus/)).toBeInTheDocument();
  });

  it('result tabs follow the APG keyboard pattern', async () => {
    window.location.hash = `#/runs/${finishedRun.id}`;
    vi.stubGlobal('fetch', mockFetch({ [`/api/runs/${finishedRun.id}`]: finishedRun }));
    const user = userEvent.setup();
    render(<App />);
    const findingsTab = await screen.findByRole('tab', { name: /Findings/ });
    findingsTab.focus();
    await user.keyboard('{ArrowRight}');
    expect(screen.getByRole('tab', { name: 'Milestones' })).toHaveFocus();
    expect(screen.getByText(/First semantic divergence/)).toBeInTheDocument();
    await user.keyboard('{End}');
    expect(screen.getByRole('tab', { name: 'Retest' })).toHaveFocus();
    expect(screen.getByRole('button', { name: 'Retest against repaired version' })).toBeEnabled();
  });

  it('shows an error state for unknown runs', async () => {
    window.location.hash = '#/runs/20990101-000000-000000';
    vi.stubGlobal('fetch', mockFetch({}));
    render(<App />);
    expect(await screen.findByRole('alert')).toHaveTextContent('not found');
  });
});

describe('live event reducer', () => {
  it('tracks steps, actions, focus and status per agent', () => {
    const empty = () => ({ status: 'waiting', presses: 0, steps: {} });
    let s: ReturnType<typeof reduceLive> = { standard: empty(), keyboard: empty() };
    const ev = (kind: string, data: Record<string, unknown>): LiveEvent => ({ seq: 1, t: 0, kind, data });
    s = reduceLive(s, ev('agent_started', { mode: 'keyboard' }));
    s = reduceLive(s, ev('step_started', { mode: 'keyboard', index: 0, label: 'fill' }));
    s = reduceLive(s, ev('action', { mode: 'keyboard', action: { kind: 'press', key: 'Tab' }, focus_label: 'link Home' }));
    s = reduceLive(s, ev('action', { mode: 'keyboard', action: { kind: 'wait', ms: 100 } }));
    s = reduceLive(s, ev('step_finished', { mode: 'keyboard', index: 0, status: 'failed', failure_kind: 'trap' }));
    expect(s.keyboard.presses).toBe(1);
    expect(s.keyboard.focus).toBe('link Home');
    expect(s.keyboard.lastAction).toBe('Press Tab');
    expect(s.keyboard.steps[0].status).toBe('failed');
    expect(s.standard.status).toBe('waiting');
  });
});

describe('benchmark page', () => {
  it('explains how to run when no results exist', async () => {
    window.location.hash = '#/benchmark';
    vi.stubGlobal('fetch', mockFetch({ '/api/benchmark/results': { available: false } }));
    render(<App />);
    expect(await screen.findByText(/No benchmark has been run yet/)).toBeInTheDocument();
  });

  it('renders measured metrics', async () => {
    window.location.hash = '#/benchmark';
    const sys = { tp: 3, fp: 0, fn: 1, tn: 4, precision: 1, recall: 0.75, f1: 0.857, fpr_accessible_controls: 0 };
    vi.stubGlobal('fetch', mockFetch({
      '/api/benchmark/results': {
        available: true, generated_at: 1765000000, case_count: 8, scenario_count: 5, repeat: 1, accesspath_version: '0.1.0', axe_version: '4.10.3',
        metrics: { accesspath: { ...sys, inconclusive: 0 }, baseline_strict: sys, baseline_lenient: sys, completion: { standard_rate: 1, keyboard_rate: 0.5 }, runs: 8, by_split: {} },
        cases: [{ scenario_id: 'a', variant: 'broken', category: 'keyboard_trap', split: 'dev', ground_truth_blocker: true, majority_verdict: 'barrier_confirmed', consistent: true, correct: true }],
      },
    }));
    render(<App />);
    expect(await screen.findByRole('rowheader', { name: 'AccessPath (differential)' })).toBeInTheDocument();
    expect(screen.getAllByText('75.0%').length).toBeGreaterThan(0);
  });
});
