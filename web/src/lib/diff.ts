export interface DiffLine {
  kind: 'add' | 'del' | 'ctx' | 'hunk' | 'file';
  text: string;
  oldNo: number | null;
  newNo: number | null;
}

/** A unified diff as rows with old/new line numbers (GitHub-style rendering). */
export function parseUnifiedDiff(diff: string): DiffLine[] {
  const out: DiffLine[] = [];
  let o = 0;
  let n = 0;
  for (const raw of diff.replace(/\n$/, '').split('\n')) {
    if (raw.startsWith('---') || raw.startsWith('+++')) {
      out.push({ kind: 'file', text: raw, oldNo: null, newNo: null });
      continue;
    }
    const h = raw.match(/^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@(.*)$/);
    if (h) {
      o = Number(h[1]);
      n = Number(h[2]);
      out.push({ kind: 'hunk', text: raw, oldNo: null, newNo: null });
      continue;
    }
    if (raw.startsWith('+')) out.push({ kind: 'add', text: raw.slice(1), oldNo: null, newNo: n++ });
    else if (raw.startsWith('-')) out.push({ kind: 'del', text: raw.slice(1), oldNo: o++, newNo: null });
    else out.push({ kind: 'ctx', text: raw.startsWith(' ') ? raw.slice(1) : raw, oldNo: o++, newNo: n++ });
  }
  return out;
}

/** A before/after pair of snippets as a diff (both whole: no line numbers from a file). */
export function snippetDiff(before: string, after: string): DiffLine[] {
  const a = before ? before.split('\n') : [];
  const b = after ? after.split('\n') : [];
  // Longest common subsequence on lines: small snippets only.
  const m = a.length;
  const n = b.length;
  const dp: number[][] = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0));
  for (let i = m - 1; i >= 0; i--) for (let j = n - 1; j >= 0; j--) dp[i][j] = a[i] === b[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
  const out: DiffLine[] = [];
  let i = 0;
  let j = 0;
  while (i < m || j < n) {
    if (i < m && j < n && a[i] === b[j]) { out.push({ kind: 'ctx', text: a[i], oldNo: i + 1, newNo: j + 1 }); i++; j++; }
    // Removals before additions, as in a unified diff.
    else if (i < m && (j >= n || dp[i + 1][j] >= dp[i][j + 1])) { out.push({ kind: 'del', text: a[i], oldNo: i + 1, newNo: null }); i++; }
    else { out.push({ kind: 'add', text: b[j], oldNo: null, newNo: j + 1 }); j++; }
  }
  return out;
}
