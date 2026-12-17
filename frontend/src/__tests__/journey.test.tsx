import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import { describe, expect, it } from 'vitest';
import { JourneyDetails, JourneyList, JourneyMap, layoutJourney } from '../components/JourneyMap';
import type { Journey } from '../types';

const base = { runs: [], workflow_id: null, fix: null, path: '/x', state: 'S0' };
const journey: Journey = {
  nodes: [
    { ...base, id: 'S0', kind: 'page', name: 'Home page', parent: null, status: 'works', reason: 'start page' },
    { ...base, id: 'S1', kind: 'page', name: 'Search', parent: 'S0', status: 'works', reason: 'reached' },
    { ...base, id: 'S4', kind: 'page', name: 'Special offers', parent: 'S0', status: 'blocked', reason: 'link only in a hover menu',
      runs: ['r1', 'r2'], fix: { verified: true, overlay: { suggested_source_change: 'Open the Deals menu on focus.', transforms: ['open_on_focus'] } } },
    { ...base, id: 'S5', kind: 'page', name: 'Apply discount', parent: 'S4', status: 'blocked_upstream', reason: "only reachable through 'Special offers'" },
    { ...base, id: 'T:c', kind: 'task', name: 'Discounted cart', parent: 'S5', status: 'broken', reason: 'not completed with the mouse either' },
  ],
  edges: [{ source: 'S0', target: 'S1', tree: true }, { source: 'S0', target: 'S4', tree: true }, { source: 'S4', target: 'S5', tree: true },
    { source: 'S5', target: 'T:c', tree: true }],
  summary: { works: 2, blocked: 1, blocked_upstream: 1, broken: 1 },
  lines: [],
};

function Harness() {
  const [sel, setSel] = useState('S0');
  return (
    <>
      <JourneyMap journey={journey} selected={sel} onSelect={setSel} />
      <JourneyDetails node={journey.nodes.find((n) => n.id === sel)} explorationId="e1" />
    </>
  );
}

describe('journey map', () => {
  it('lays out home on top and each subtree below its parent', () => {
    const p = Object.fromEntries(layoutJourney(journey).map((n) => [n.id, n]));
    expect(p.S0.layer).toBe(0);
    expect([p.S1.layer, p.S4.layer, p.S5.layer, p['T:c'].layer]).toEqual([1, 1, 2, 3]);
    expect(layoutJourney(journey)).toEqual(layoutJourney(journey));
  });

  it('states every status in text, is keyboard navigable, and shows the verified fix', async () => {
    const user = userEvent.setup();
    render(<Harness />);
    const map = screen.getByRole('group', { name: /Journey map: 5 pages and tasks; 2 work, 2 blocked, 1 fail with the mouse too/ });
    const nodes = within(map).getAllByRole('button');
    expect(nodes.map((n) => n.getAttribute('tabindex'))).toEqual(['0', '-1', '-1', '-1', '-1']);
    expect(within(map).getByRole('button', { name: /Page Special offers: Blocked for keyboard users \(confirmed\); verified fix available/ })).toBeInTheDocument();
    nodes[0].focus();
    await user.keyboard('{ArrowDown}{ArrowRight}');
    expect(document.activeElement).toHaveAccessibleName(/Special offers/);
    expect(screen.getByRole('heading', { level: 2, name: 'Special offers' })).toBeInTheDocument();
    expect(screen.getByText(/Open the Deals menu on focus/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'run 2' })).toHaveAttribute('href', '#/runs/r2');
    await user.keyboard('{ArrowDown}{ArrowDown}');
    expect(screen.getByText(/not reported as an accessibility barrier/)).toBeInTheDocument();
  });

  it('lists blocked items first as text', () => {
    render(<JourneyList journey={journey} />);
    const items = screen.getAllByRole('listitem').map((li) => li.textContent ?? '');
    expect(items[0]).toMatch(/^Special offers \(page\): Blocked for keyboard users/);
    expect(items[items.length - 1]).toMatch(/Works with the keyboard/);
  });
  it('lists every way into a page and says which ones need a mouse', () => {
    const gifts = { ...base, id: 'S6', kind: 'page' as const, name: 'Gift cards', parent: 'S0', status: 'works' as const,
      reason: 'reached with the keyboard; 1 of 2 known routes need a mouse',
      routes: [{ from: 'S0', from_name: 'Home page', label: 'Gift cards', keyboard: false },
        { from: 'S1', from_name: 'Search', label: 'Gift cards', keyboard: true }] };
    render(<JourneyDetails node={gifts} explorationId="e1" />);
    expect(screen.getByText("'Gift cards' on Home page: needs a mouse")).toBeInTheDocument();
    expect(screen.getByText("'Gift cards' on Search: works with the keyboard")).toBeInTheDocument();
  });
});
