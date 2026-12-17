import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import { describeEvent } from '../pages/Exploration';
import { layoutGraph } from '../components/AccessGraph';
import fixture from './fixtures/exploration-library.json';

function mockFetch(routes: Record<string, unknown>) {
  return vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    const key = Object.keys(routes).sort((a, b) => b.length - a.length).find((k) => url.startsWith(k));
    if (!key) return new Response(JSON.stringify({ detail: 'not found' }), { status: 404 });
    const body = typeof routes[key] === 'function' ? (routes[key] as (i?: RequestInit) => unknown)(init) : routes[key];
    return new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } });
  });
}

const cfgNoAi = { bench_origin: 'http://127.0.0.1:8766', authorized_origins: ['http://127.0.0.1:8766'], llm: { provider: 'none', ai_ready: false } };
const cfgAi = { ...cfgNoAi, llm: { provider: 'openrouter', model: 'deepseek/deepseek-v4.1-flash-1017', ai_ready: true } };

beforeEach(() => {
  window.location.hash = '';
});
afterEach(() => {
  vi.unstubAllGlobals();
});

describe('explore page', () => {
  it('is the landing page and requires a model', async () => {
    vi.stubGlobal('fetch', mockFetch({ '/api/config': cfgNoAi, '/api/explorations': [] }));
    render(<App />);
    expect(await screen.findByRole('heading', { level: 1, name: 'Explore a site' })).toBeInTheDocument();
    expect(await screen.findByText(/Exploration needs an LLM provider/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Start exploration' })).toBeDisabled();
    expect(screen.getByLabelText('Start URL')).toHaveValue('http://127.0.0.1:8766/sites/portal-school/home');
  });

  it('starts an exploration with the chosen options', async () => {
    let sent: any = null;
    const fetchMock = mockFetch({
      '/api/config': cfgAi,
      '/api/explorations': (init?: RequestInit) => {
        if (init?.method === 'POST') { sent = JSON.parse(String(init.body)); return { exploration_id: '20261205-000000-aaaaaa' }; }
        return [];
      },
    });
    vi.stubGlobal('fetch', fetchMock);
    const user = userEvent.setup();
    render(<App />);
    await screen.findByText('AI ready');
    await user.click(screen.getByRole('button', { name: 'Library portal' }));
    await user.type(screen.getByLabelText('Spending limit (USD, optional)'), '0.05');
    await user.click(screen.getByRole('button', { name: 'Start exploration' }));
    expect(sent).toEqual({ start_url: 'http://127.0.0.1:8766/sites/portal-library/home', max_states: 40, max_workflows: 20, repair: true, max_usd: 0.05 });
    expect(window.location.hash).toBe('#/explorations/20261205-000000-aaaaaa');
  });
});

describe('exploration page (real run fixture)', () => {
  beforeEach(() => {
    window.location.hash = `#/explorations/${fixture.id}`;
    vi.stubGlobal('fetch', mockFetch({ [`/api/explorations/${fixture.id}`]: fixture }));
  });

  it('opens on the overview for a run that predates the journey map, whose tab says so', async () => {
    const user = userEvent.setup();
    render(<App />);
    expect(await screen.findByRole('tab', { name: 'Overview', selected: true })).toBeInTheDocument();
    await user.click(screen.getByRole('tab', { name: 'Journey map' }));
    expect(screen.getByText(/run before the map existed/)).toBeInTheDocument();
  });

  it('shows impact, workflows and cost honestly', async () => {
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole('tab', { name: 'Overview' }));
    expect(await screen.findByRole('heading', { name: /Impact on keyboard-only users/ })).toBeInTheDocument();
    const lost = screen.getByRole('heading', { name: 'Lost functionality' }).nextElementSibling as HTMLElement;
    expect(within(lost).getByText(/Renew library card/)).toBeInTheDocument();
    expect(screen.getByText(/additional cost on alternatives/).textContent).toContain('$2.00');
    expect(screen.getByText(/reported by the provider/)).toBeInTheDocument();
  });

  it('graph is keyboard navigable and has a table equivalent', async () => {
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole('tab', { name: 'Accessibility graph' }));
    const group = screen.getByRole('group', { name: /Accessibility graph/ });
    const nodes = within(group).getAllByRole('button');
    expect(nodes).toHaveLength(fixture.result.graph.states.length);
    expect(nodes.filter((n) => n.getAttribute('tabindex') === '0')).toHaveLength(1);
    nodes[0].focus();
    await user.keyboard('{ArrowRight}');
    const focused = document.activeElement as HTMLElement;
    expect(focused).not.toBe(nodes[0]);
    expect(focused).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('heading', { level: 2, name: new RegExp(focused.getAttribute('aria-label')!.split(':')[0]) })).toBeInTheDocument();
    await user.keyboard('{Home}');
    expect(document.activeElement).toBe(nodes[0]);
    // An unreachable state is announced as such.
    expect(nodes.some((n) => /not reachable with the keyboard/.test(n.getAttribute('aria-label') ?? ''))).toBe(true);
    await user.click(screen.getByText('Table view of the graph'));
    expect(screen.getByRole('table', { name: /Transitions between states/ })).toBeInTheDocument();
  });

  it('repairs tab shows before/after and unverified repairs as not verified', async () => {
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole('tab', { name: /Repairs/ }));
    const table = screen.getByRole('table', { name: 'Before and after repair' });
    const rows = within(table).getAllByRole('row').slice(1);
    const verified = rows.map((r) => within(r).getAllByRole('cell').at(-2)!.textContent);
    const expected = fixture.result.workflows.filter((w: any) => w.repair).map((w: any) => (w.repair.verified ? 'Yes' : 'No'));
    expect(verified).toEqual(expected);
    // Phase 2 fixture: no source repair was attempted, and the source column says so (not "verified").
    expect(rows.map((r) => within(r).getAllByRole('cell').at(-1)!.textContent)).toEqual(expected.map(() => 'source not available'));
  });
});

describe('helpers', () => {
  it('describes events and lays out the graph deterministically', () => {
    expect(describeEvent('workflow_result', { workflow: { name: 'Pay' }, verdict: 'barrier_confirmed', confirmed: true })).toBe('Pay: Barrier confirmed (reproduced on repeat)');
    expect(describeEvent('crawl_edge', { keyboard_ok: true })).toBeNull();
    expect(describeEvent('llm_call', {})).toBeNull();
    const a = layoutGraph(fixture.result.graph as any);
    const b = layoutGraph(fixture.result.graph as any);
    expect(a.map((n) => [n.x, n.y])).toEqual(b.map((n) => [n.x, n.y]));
  });
});

describe('coverage view', () => {
  it('separates confirmed, passed and not-established results', async () => {
    const { CoverageView } = await import('../pages/Exploration');
    const c = {
      workflows: [
        { id: 'w1', name: 'Book a slot', state: 'S1', status: 'confirmed_barrier', confidence: 'high', reason: 'reproduced' },
        { id: 'w2', name: 'Join', state: 'S2', status: 'inconclusive', confidence: 'low', reason: 'result inconclusive' },
      ],
      workflow_status_counts: { confirmed_barrier: 1, inconclusive: 1 },
      confirmed_barriers: 2,
      keyboard_unreachable: [{ state: 'S3', path: '/sites/x/prefs', reveal: 'Account', evidence: "hover 'Account': control never received focus" }],
      untested_task_states: [{ state: 'S4', path: '/sites/x/form', why: '1 form(s)' }],
      untested_pointer_only_controls: [],
      unexplored_branches: 3,
      unexplored_by_reason: { 'state budget or depth limit reached': 3 },
      candidates: 20, candidates_probed: 10, probed_ratio: 0.5,
      crawl: 'partial', note: 'Only confirmed items are established barriers.',
    };
    render(<CoverageView c={c} />);
    const table = screen.getByRole('table', { name: 'What this exploration established' });
    expect(within(table).getByRole('row', { name: /Confirmed barriers \(reproduced\)/ })).toHaveTextContent('1');
    expect(within(table).getByRole('row', { name: /Inconclusive \(tested/ })).toHaveTextContent('1');
    expect(within(table).getByRole('row', { name: /Candidate controls probed/ })).toHaveTextContent('10 of 20 (50%)');
    expect(screen.getByRole('table', { name: 'Workflow status' })).toHaveTextContent('Inconclusive');
    expect(screen.getByText(/\/sites\/x\/prefs/)).toBeInTheDocument();
  });

  it('shows how the AI did the task, and says it is not evidence', async () => {
    const { RehearsalView } = await import('../pages/Exploration');
    const r = {
      completed: true, reason: 'completed: the verifier observed the submission', calls: 3, actions: 2, minimised: true,
      turns: [
        { n: 1, thought: 'submit first', tool: 'click', args: { id: 4 }, status: 'ok', effect: 'new text: "Choose a plan."', message: '' },
        { n: 2, thought: '', tool: 'hover', args: { id: 2 }, status: 'failed', effect: '', message: 'no_effect: Hovering revealed nothing' },
      ],
      plan: [{ action: 'activate', target: 'Select', context: 'Premium' }],
    };
    render(<RehearsalView r={r} />);
    expect(screen.getByText(/How the AI did the task \(2 turns, completed\)/)).toBeInTheDocument();
    expect(screen.getByText(/not evidence of a barrier/)).toBeInTheDocument();
    expect(screen.getByText(/failed: no_effect/)).toBeInTheDocument();
  });
});
