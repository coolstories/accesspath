export function host(url: string): string {
  try {
    const u = new URL(url);
    return /^(127\.0\.0\.1|localhost)$/.test(u.hostname) ? u.host : u.hostname.replace(/^www\./, '');
  } catch {
    return url;
  }
}

export function pathOf(url: string): string {
  try {
    const u = new URL(url);
    return (u.pathname || '/') + (u.search || '');
  } catch {
    return url;
  }
}

export function duration(ms: number): string {
  const s = Math.max(0, Math.round(ms / 1000));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  if (h) return `${h}h ${String(m).padStart(2, '0')}m`;
  return m ? `${m}m ${String(s % 60).padStart(2, '0')}s` : `${s}s`;
}

export function clock(ms: number): string {
  const s = Math.max(0, Math.floor(ms / 1000));
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}

export function ago(tMs: number): string {
  const s = (Date.now() - tMs) / 1000;
  if (s < 60) return 'just now';
  if (s < 3600) return `${Math.floor(s / 60)} min ago`;
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`;
  if (s < 86400 * 7) return `${Math.floor(s / 86400)} d ago`;
  return new Date(tMs).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
}

export function dateTime(tMs: number): string {
  return new Date(tMs).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
}

export function usd(v: number | null | undefined, digits = 3): string {
  if (v == null || Number.isNaN(v)) return '—';
  if (v === 0) return '$0';
  return v < 0.001 ? '<$0.001' : `$${v.toFixed(digits)}`;
}

export function pct(v: number | null | undefined, digits = 0): string {
  if (v == null || Number.isNaN(v)) return '—';
  return `${(v * 100).toFixed(digits)}%`;
}

export function short(s: string, n = 60): string {
  const t = (s || '').replace(/\s+/g, ' ').trim();
  return t.length > n ? `${t.slice(0, n - 1)}…` : t;
}

export function plural(n: number, one: string, many?: string): string {
  return `${n.toLocaleString()} ${n === 1 ? one : many ?? `${one}s`}`;
}

/** A page title without the site name most titles repeat ("Book a room | Saltmarsh Hotels" -> "Book a room"). */
export function pageTitle(title: string, url: string): string {
  const parts = (title || '').split(/\s+[|–—·•]\s+|\s+-\s+/).map((x) => x.trim()).filter(Boolean);
  const head = parts.length > 1 ? parts[0] : (title || '').trim();
  if (head) return head;
  const p = pathOf(url);
  return p === '/' ? 'Home' : p;
}

/** Engine reasons in plain words where they use internal check names (the meaning is unchanged). */
export function plainReason(s: string | null | undefined): string {
  if (!s) return '';
  return s
    .replace(/ambiguous: all steps finished but Failed checks: submission/gi, 'unclear: every step ran, but the page showed no sign that the task was done')
    .replace(/all steps finished but Failed checks: submission/gi, 'every step ran, but the page showed no sign that the task was done')
    .replace(/Failed checks: submission/gi, 'the page showed no sign that the task was done');
}
