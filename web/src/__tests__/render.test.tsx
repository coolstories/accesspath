// @vitest-environment jsdom
import { cleanup, render } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { Impact, Summary } from '../components/report/Summary';
import { applyEvent, emptyModel } from '../lib/audit';
import { fromRecord } from './fixtures';

afterEach(cleanup);

describe('Summary renders consequences first, with names and consistent counts', () => {
  it('leads with blocked tasks, mouse-only choices, verified alternatives and restored functionality', () => {
    const { container } = render(<Summary m={fromRecord()} />);
    const text = container.textContent || '';
    const order = ['What this means for keyboard users', 'Blocked tasks', 'Choices available to a mouse only', 'Verified alternatives', 'Restored functionality', 'Confirmed barriers'];
    const at = order.map((s) => text.indexOf(s));
    expect(at.every((i) => i >= 0)).toBe(true);
    expect([...at].sort((a, b) => a - b)).toEqual(at);
    // Names, each linking to its finding.
    const links = [...container.querySelectorAll('a')].map((a) => [a.textContent, a.getAttribute('href')]);
    expect(links).toContainEqual(['Book a room', '#/audits/d1/findings?f=t3']);
    expect(links).toContainEqual(['Join newsletter', '#/audits/d1/findings?f=t2']);
    expect(text).toContain('Room type');
    expect(text).toContain('Single, Double');
    // Passed is split into tasks and controls; the Findings tab count is explained.
    expect(text).toContain('2 tasks both agents completed · 1 control cleared on a closer check');
    expect(text).toContain('The Findings tab counts 5: every result above except the 3 passed');
    expect(text).not.toMatch(/undefined|NaN|kfg-|\[object/);
  });

  it('the Impact tab keeps a control out of the blocked tasks', () => {
    const { container } = render(<Impact m={fromRecord()} />);
    const text = container.textContent || '';
    expect(text).toContain('Tasks a keyboard cannot complete1');
    expect(text).toContain('Controls a keyboard cannot use1');
    expect(text).not.toMatch(/undefined|NaN/);
  });

  it('while running, consequences that need the impact analysis say so instead of showing zero', () => {
    const m = emptyModel('live');
    applyEvent(m, { seq: 1, t: 1, kind: 'status', data: { status: 'running' } });
    const { container } = render(<Summary m={m} />);
    expect(container.textContent).toContain('Worked out once every check has finished.');
  });
});
