import { useEffect, useState } from 'react';
import { api } from './api';

/** The public server's daily limits for this visitor (GET /api/cloud/status). Times are seconds since the epoch. */
export interface CloudLimits {
  now: number;
  day: string;
  reset_at: number;
  you: {
    owner: boolean;
    used_usd?: number;
    reserved_usd?: number;
    limit_usd?: number;
    can_start?: boolean;
    hit_at?: number | null;
    scheduled?: number;
    scheduled_limit?: number;
  };
  everyone: { used_usd: number; limit_usd: number; can_start: boolean; hit_at: number | null; audits: number; audit_limit: number };
}

/** "1 h 28 m", "12 m", "under a minute". */
export function untilText(ms: number): string {
  const m = Math.ceil(Math.max(0, ms) / 60000);
  if (m < 1) return 'under a minute';
  const h = Math.floor(m / 60);
  return h ? `${h} h ${m % 60} m` : `${m} m`;
}

/** 14:32 in the browser's own time zone. */
export function localClock(tS: number): string {
  return new Date(tS * 1000).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
}

/** 22:32 UTC. */
export function utcClock(tS: number): string {
  const d = new Date(tS * 1000);
  return `${String(d.getUTCHours()).padStart(2, '0')}:${String(d.getUTCMinutes()).padStart(2, '0')} UTC`;
}

const money = (v: number) => `$${v.toFixed(2)}`;

/** Render's free server sleeps when nobody visits: a queued audit starts at the reset or when the server next wakes. */
export const AWAKE = 'as soon as the server is awake (a free server sleeps when nobody visits, so it may be your next visit)';

/** When a waiting audit may start: "Starts automatically after 00:00 UTC (in 1 h 28 m), as soon as the server is awake." */
export function startsText(runAfterS: number | null | undefined, nowMs: number = Date.now()): string {
  if (!runAfterS) return 'Starts automatically after the daily reset at 00:00 UTC, as soon as the server is awake.';
  const left = runAfterS * 1000 - nowMs;
  return left > 0
    ? `Starts automatically after 00:00 UTC (in ${untilText(left)}), as soon as the server is awake.`
    : 'The daily reset has passed: it starts as soon as the server is awake and a slot is free.';
}

/** The banner text when this visitor (or everyone) cannot start another audit today; null when they can. */
export function limitMessages(l: CloudLimits | null, nowMs: number = Date.now()): { kind: 'person' | 'everyone'; text: string }[] {
  if (!l || l.you.owner) return [];
  const out: { kind: 'person' | 'everyone'; text: string }[] = [];
  const reset = `Audits you start now are saved and begin automatically after the reset at 00:00 UTC (in ${untilText(l.reset_at * 1000 - nowMs)}), ${AWAKE}.`;
  const at = (t: number | null | undefined) => (t ? ` at ${localClock(t)} (your time) / ${utcClock(t)}` : '');
  if (l.you.can_start === false) {
    out.push({ kind: 'person', text: `You reached your ${money(l.you.limit_usd ?? 0)} daily testing limit${at(l.you.hit_at)}. ${reset}` });
  }
  if (!l.everyone.can_start) {
    out.push({ kind: 'everyone', text: `Everyone’s shared daily limit (${money(l.everyone.limit_usd)} of AI spend, ${l.everyone.audit_limit} audits) was reached${at(l.everyone.hit_at)}. ${reset}` });
  }
  return out;
}

/** "Today: $1.25 of $10.00 used" for a visitor, "Owner, no daily limit" for the owner. */
export function usageText(l: CloudLimits | null): string | null {
  if (!l) return null;
  if (l.you.owner) return 'Owner, no daily limit';
  const used = l.you.used_usd ?? 0;
  const held = Math.max(0, (l.you.reserved_usd ?? used) - used);
  return `Today: ${money(used)} of ${money(l.you.limit_usd ?? 0)} used${held >= 0.005 ? ` (${money(held)} held for a running audit)` : ''}`;
}

let shared: CloudLimits | null = null;
const listeners = new Set<(l: CloudLimits | null) => void>();

/** Refresh every component's view of the limits (after starting or cancelling an audit). */
export function refreshLimits(): Promise<void> {
  return api.cloudStatus().then((l) => {
    shared = l;
    listeners.forEach((f) => f(l));
  }).catch(() => undefined);
}

/** The visitor's limits on the public server (null elsewhere, or while loading); refreshed every minute. */
export function useCloudLimits(enabled: boolean): CloudLimits | null {
  const [l, setL] = useState<CloudLimits | null>(enabled ? shared : null);
  const [, tick] = useState(0);
  useEffect(() => {
    if (!enabled) return;
    listeners.add(setL);
    void refreshLimits();
    const t = window.setInterval(() => { void refreshLimits(); tick((x) => x + 1); }, 60000);
    return () => { listeners.delete(setL); window.clearInterval(t); };
  }, [enabled]);
  return enabled ? l : null;
}
