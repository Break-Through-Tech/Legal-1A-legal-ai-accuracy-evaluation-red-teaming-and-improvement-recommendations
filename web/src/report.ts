// Pure helpers for showing a report: grouping repeated findings and splitting
// paragraphs into highlighted pieces. No React here, so it is easy to test.

import type { Finding, Severity } from "./api";

const RANK: Record<Severity, number> = { problem: 3, review: 2, info: 1, ok: 0 };

/** One issue as the user sees it: the same problem may appear several times. */
export interface Group {
  key: string;
  first: Finding;
  findings: Finding[];
}

export function groupKey(f: Finding): string {
  const cite = (f.citation ?? "").toLowerCase();
  const text = f.kind === "quote" ? f.text.toLowerCase() : "";
  return [f.kind, f.status, cite, text].join("|");
}

/** Group findings of the given severity, in document order of first appearance. */
export function groupFindings(findings: Finding[], severity: Severity): Group[] {
  const groups = new Map<string, Group>();
  for (const f of findings) {
    if (f.severity !== severity) continue;
    const key = groupKey(f);
    const group = groups.get(key);
    if (group) group.findings.push(f);
    else groups.set(key, { key, first: f, findings: [f] });
  }
  return [...groups.values()];
}

export interface Piece {
  text: string;
  /** The finding shown for this piece, if any (the most severe one covering it). */
  finding: Finding | null;
}

/**
 * Split one paragraph into plain and highlighted pieces. Verified findings
 * are not highlighted. Where findings overlap, the most severe one wins.
 */
export function paragraphPieces(text: string, findings: Finding[]): Piece[] {
  const marks = findings.filter((f) => f.severity !== "ok" && f.end > f.start);
  if (marks.length === 0) return [{ text, finding: null }];

  const cuts = new Set<number>([0, text.length]);
  for (const f of marks) {
    cuts.add(Math.max(0, Math.min(f.start, text.length)));
    cuts.add(Math.max(0, Math.min(f.end, text.length)));
  }
  const points = [...cuts].sort((a, b) => a - b);

  const pieces: Piece[] = [];
  for (let i = 0; i < points.length - 1; i++) {
    const [a, b] = [points[i], points[i + 1]];
    if (a === b) continue;
    let best: Finding | null = null;
    for (const f of marks) {
      if (f.start <= a && f.end >= b && (!best || RANK[f.severity] > RANK[best.severity])) best = f;
    }
    const last = pieces[pieces.length - 1];
    if (last && last.finding === best) last.text += text.slice(a, b);
    else pieces.push({ text: text.slice(a, b), finding: best });
  }
  return pieces;
}

/** Findings by paragraph index. */
export function byParagraph(findings: Finding[]): Map<number, Finding[]> {
  const map = new Map<number, Finding[]>();
  for (const f of findings) {
    const list = map.get(f.paragraph_index) ?? [];
    list.push(f);
    map.set(f.paragraph_index, list);
  }
  return map;
}

export function plural(n: number, one: string, many: string): string {
  return `${n.toLocaleString()} ${n === 1 ? one : many}`;
}

/** The draft's wording and the law's wording, from a word diff. */
export function diffSides(diff: { op: string; text: string }[]) {
  return {
    draft: diff.filter((d) => d.op !== "missing"),
    law: diff.filter((d) => d.op !== "added"),
  };
}
