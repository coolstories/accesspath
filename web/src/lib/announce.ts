/** Screen-reader announcements through two persistent live regions (polite and assertive), rendered in the shell. */
export function announce(text: string, assertive = false): void {
  const el = document.getElementById(assertive ? 'live-assertive' : 'live-polite');
  if (!el) return;
  el.textContent = '';
  window.setTimeout(() => { el.textContent = text; }, 40);
}
