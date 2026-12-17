// @vitest-environment jsdom
import { cleanup, render } from '@testing-library/react';
import { afterEach, beforeAll, describe, expect, it } from 'vitest';
import { Workspace } from '../components/audit/Workspace';
import type { RawEvent } from '../lib/api';
import { applyEvent, emptyModel } from '../lib/audit';
import { EDGES, STATES } from './fixtures';

beforeAll(() => {
  // jsdom has no layout APIs; the workspace only needs them to exist.
  window.matchMedia ||= ((q: string) => ({ matches: false, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {}, onchange: null, dispatchEvent: () => false })) as any;
  (globalThis as any).ResizeObserver ||= class { observe() {} unobserve() {} disconnect() {} };
});
afterEach(cleanup);

const t = 1_800_000_000;

describe('live workspace panels are never blank', () => {
  it('crawl view: the rows say why they are empty, and the screenshot labels say what they show', () => {
    const m = emptyModel('w');
    applyEvent(m, { seq: 1, t, kind: 'status', data: { status: 'running' } });
    const { container } = render(<Workspace m={m} />);
    expect(container.textContent).toContain('Waiting for the first page to open');
    expect(container.querySelector('[title="No page has been opened yet"]')).not.toBeNull();
    for (const [i, d] of STATES.entries()) applyEvent(m, { seq: 10 + i, t, kind: 'crawl_state', data: { ...d, shot: i === 0 ? null : undefined } });
    for (const [i, d] of EDGES.entries()) applyEvent(m, { seq: 20 + i, t, kind: 'crawl_edge', data: d });
    m.version++;
    cleanup();
    const r2 = render(<Workspace m={m} />);
    const text = r2.container.textContent || '';
    // Following the audit: the last control tried is E5 on the home page, a link in the Tab order (never pressed).
    expect(text).toContain('This page was not captured: no screenshot was taken of it');
    expect(text).toContain('Click “Contact”');
    expect(text).toContain('None pressed: a link in the Tab order');
    expect(text).toContain('2 pages · 1 view');
    expect(text).not.toMatch(/undefined|NaN/);
  });

  it('run view: placeholders, keys and focus come from recorded frames and actions', () => {
    const m = emptyModel('w');
    const evs: RawEvent[] = [
      { seq: 1, t, kind: 'status', data: { status: 'running' } },
      { seq: 2, t, kind: 'workflow_run', data: { run_id: 'r1', workflow_id: 't1', kind: 'initial' } },
      { seq: 3, t, kind: 'step_started', data: { run_id: 'r1', mode: 'keyboard', index: 0, label: 'Open the menu' } },
      { seq: 4, t, kind: 'action', data: { run_id: 'r1', mode: 'keyboard', seq: 1, action: { kind: 'press', key: 'Tab' }, step_index: 0 } },
      { seq: 5, t, kind: 'action', data: { run_id: 'r1', mode: 'keyboard', seq: 2, action: { kind: 'press', key: 'Tab' }, step_index: 0 } },
      { seq: 6, t, kind: 'frame', data: { run_id: 'r1', mode: 'keyboard', file: 'keyboard-001.png', step_index: 0, caption: 'Pressed Tab', focus_label: "button 'Menu'", url: 'https://x.test/' } },
    ];
    for (const ev of evs) applyEvent(m, ev);
    const { container } = render(<Workspace m={m} />);
    const text = container.textContent || '';
    expect(text).toContain('Waiting for the first screenshot from this agent'); // the mouse agent has no frame yet
    expect(text).toContain('Tab ×2');
    expect(text).toContain('button “Menu”');
    expect(text).toContain('Open the menu');
    expect(text).toContain('first run');
    expect(text).not.toMatch(/undefined|NaN/);
  });
});
