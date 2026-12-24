import { describe, expect, it } from 'vitest';
import { keyboardDimensions } from '../components/report/Dimensions';
import { itemId, reviewItems } from '../components/report/Review';
import { applyRecord, emptyModel } from '../lib/audit';
import { RECORD } from './fixtures';

const FOCUS = {
  version: 1,
  summary: { counts: { visible: 2, missing: 0, insufficient: 1, obscured: 0, inconclusive: 1, not_tested: 0 }, reached: 4, discovered: 6, evaluated: 4, confirmed_failures: 0 },
  controls: [
    { fp: 'a', name: 'Home', state: 'S0', tab_index: 1, result: 'visible' },
    { fp: 'b', name: 'Faint', state: 'S0', tab_index: 2, result: 'insufficient', reason: 'its style changes only faintly' },
    { fp: 'c', name: 'Odd', state: 'S0', tab_index: 3, result: 'inconclusive' },
  ],
  findings: [],
  order: {
    version: 1,
    pages: [{ state: 'S0', url: 'https://x.test/', shot: 'order-x.jpg', width: 1280, height: 2000, vh: 800, stops: [], flags: ['FO-1'] }],
    flags: [{ id: 'FO-1', kind: 'jump', n: 3, prev: 2, text: 'One Tab press moves far', state: 'S0', url: 'https://x.test/' }],
  },
};

function model(focus: unknown) {
  const m = emptyModel('d1');
  applyRecord(m, { ...RECORD, result: { ...RECORD.result, focus } } as typeof RECORD);
  return m;
}

describe('focus order and the review queue', () => {
  it('reports focus order as needing review, never as a pass', () => {
    const dims = keyboardDimensions(model(FOCUS));
    const order = dims.find((d) => d.key === 'order')!;
    expect(order.result).toBe('Needs review (1)');
    expect(order.tone).toBe('review');
    const clean = keyboardDimensions(model({ ...FOCUS, order: { ...FOCUS.order, flags: [] } })).find((d) => d.key === 'order')!;
    expect(clean.result).toBe('No order problems spotted');
    expect(clean.tone).not.toBe('pass');
    expect(keyboardDimensions(model({ ...FOCUS, order: undefined })).find((d) => d.key === 'order')!.result).toBe('Not tested');
  });

  it('lists faint and inconclusive focus, order flags and untested parts for a person', () => {
    const items = reviewItems(model(FOCUS));
    const groups = items.map((i) => i.group);
    expect(items.filter((i) => i.group === 'Focus visibility')).toHaveLength(2);
    expect(items.map((i) => i.id)).toContain('order:FO-1');
    expect(items.map((i) => i.id)).toContain('dim:order');
    expect(items.map((i) => i.id)).toContain('dim:at');
    expect(groups.indexOf('Focus order')).toBeGreaterThan(-1);
    for (const i of items) expect(i.id).toMatch(/^[A-Za-z0-9][A-Za-z0-9:_.-]{0,79}$/);
  });

  it('gives stable short ids', () => {
    expect(itemId('ctl', 'S0|#main > a:nth-of-type(3)')).toBe(itemId('ctl', 'S0|#main > a:nth-of-type(3)'));
    expect(itemId('ctl', 'a')).not.toBe(itemId('ctl', 'b'));
  });
});
