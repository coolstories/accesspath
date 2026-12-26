import { describe, expect, it } from 'vitest';
import { type CloudLimits, limitMessages, localClock, startsText, untilText, usageText, utcClock } from '../lib/limits';

const DAY = 1798156800; // a UTC midnight
const HIT = DAY + 22 * 3600 + 32 * 60; // 22:32 UTC
const NOW_MS = (DAY + 22 * 3600 + 32 * 60) * 1000;

const base = (you: CloudLimits['you'], everyone: Partial<CloudLimits['everyone']> = {}): CloudLimits => ({
  now: NOW_MS / 1000, day: '2026-12-25', reset_at: DAY + 86400, you,
  everyone: { used_usd: 3, limit_usd: 25, can_start: true, hit_at: null, audits: 4, audit_limit: 60, ...everyone },
});

describe('daily limit wording', () => {
  it('counts down to the reset', () => {
    expect(untilText((1 * 3600 + 28 * 60) * 1000)).toBe('1 h 28 m');
    expect(untilText(12 * 60 * 1000)).toBe('12 m');
    expect(untilText(0)).toBe('under a minute');
    expect(utcClock(HIT)).toBe('22:32 UTC');
  });

  it('says exactly when the person reached their limit, in their time and UTC, and when audits start', () => {
    const l = base({ owner: false, used_usd: 9.8, reserved_usd: 9.8, limit_usd: 10, can_start: false, hit_at: HIT });
    const [b, ...rest] = limitMessages(l, NOW_MS);
    expect(rest).toEqual([]);
    expect(b.kind).toBe('person');
    expect(b.text).toContain('You reached your $10.00 daily testing limit at ');
    expect(b.text).toContain(`${localClock(HIT)} (your time) / 22:32 UTC.`);
    expect(b.text).toContain('begin automatically after the reset at 00:00 UTC (in 1 h 28 m)');
    expect(b.text).toContain('as soon as the server is awake');
  });

  it('words the shared limit as everyone’s', () => {
    const l = base({ owner: false, used_usd: 1, limit_usd: 10, can_start: true, hit_at: null }, { can_start: false, hit_at: HIT });
    const [b] = limitMessages(l, NOW_MS);
    expect(b.kind).toBe('everyone');
    expect(b.text).toMatch(/^Everyone’s shared daily limit \(\$25\.00 of AI spend, 60 audits\) was reached at /);
  });

  it('shows no banner to the owner or below the limit, and the usage line', () => {
    expect(limitMessages(base({ owner: true }, { can_start: false }), NOW_MS)).toEqual([]);
    const ok = base({ owner: false, used_usd: 1.25, reserved_usd: 1.75, limit_usd: 10, can_start: true });
    expect(limitMessages(ok, NOW_MS)).toEqual([]);
    expect(usageText(ok)).toBe('Today: $1.25 of $10.00 used ($0.50 held for a running audit)');
    expect(usageText(base({ owner: false, used_usd: 0, reserved_usd: 0, limit_usd: 10, can_start: true }))).toBe('Today: $0.00 of $10.00 used');
    expect(usageText(base({ owner: true }))).toBe('Owner, no daily limit');
  });

  it('says when a waiting audit starts, honestly about the sleeping server', () => {
    expect(startsText(DAY + 86400, NOW_MS)).toBe('Starts automatically after 00:00 UTC (in 1 h 28 m), as soon as the server is awake.');
    expect(startsText(DAY, NOW_MS)).toMatch(/reset has passed: it starts as soon as the server is awake/);
  });
});
