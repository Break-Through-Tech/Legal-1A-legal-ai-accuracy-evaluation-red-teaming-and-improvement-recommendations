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

// ---------- editing the document on the site ----------

/** A correction the user can accept: the text that replaces the finding's span. */
export interface Fix {
  text: string;
}

/** Corrections the site can apply for a finding (none for "not found" and "could not be checked"). */
export function fixesFor(f: Finding, current: string): Fix[] {
  if (f.status === "wrong_number" && f.correct?.length) {
    const hasYear = /\(Alaska\s+\d{4}\)\s*$/.test(current);
    return f.correct.map((c) => ({
      text: `${c.case_name}, ${c.reporter}${hasYear && c.year ? ` (Alaska ${c.year})` : ""}`,
    }));
  }
  if (f.diff && f.source) {
    let law = f.diff.filter((d) => d.op !== "added").map((d) => d.text).join(" ").trim();
    if (!law) return [];
    // Keep the sentence's own end punctuation and capital letter.
    const tail = current.match(/[.,;:]$/)?.[0];
    if (tail && !law.endsWith(tail)) law = law.replace(/[.,;:]$/, "") + tail;
    if (/^[A-Z]/.test(current) && /^[a-z]/.test(law)) law = law[0].toUpperCase() + law.slice(1);
    return law === current ? [] : [{ text: law }];
  }
  return [];
}

/** Where each open finding sits now: paragraph index, start, end. */
export type Spans = Map<string, { start: number; end: number }>;

/**
 * Replace one finding's span. Findings after it in the same paragraph move;
 * findings that overlap it can no longer be shown and are returned as stale.
 */
export function replaceSpan(
  paragraphs: string[], findings: Finding[], spans: Spans, target: Finding, text: string,
): { paragraphs: string[]; spans: Spans; stale: string[] } {
  const at = spans.get(target.id);
  if (!at) return { paragraphs, spans, stale: [] };
  const p = target.paragraph_index;
  const old = paragraphs[p];
  const next = [...paragraphs];
  next[p] = old.slice(0, at.start) + text + old.slice(at.end);
  const delta = text.length - (at.end - at.start);

  const moved: Spans = new Map(spans);
  const stale: string[] = [];
  moved.delete(target.id);
  for (const f of findings) {
    const s = moved.get(f.id);
    if (!s || f.paragraph_index !== p) continue;
    if (s.start >= at.end) moved.set(f.id, { start: s.start + delta, end: s.end + delta });
    else if (s.end > at.start) { moved.delete(f.id); stale.push(f.id); }
  }
  return { paragraphs: next, spans: moved, stale };
}

/**
 * After the user edits a paragraph by hand, find each open finding's text
 * again. Findings whose text is gone are returned as stale.
 */
export function relocate(
  oldText: string, newText: string, index: number, findings: Finding[], spans: Spans,
): { spans: Spans; stale: string[] } {
  const moved: Spans = new Map(spans);
  const stale: string[] = [];
  for (const f of findings) {
    const s = moved.get(f.id);
    if (!s || f.paragraph_index !== index) continue;
    const piece = oldText.slice(s.start, s.end);
    if (newText.slice(s.start, s.end) === piece) continue;
    // Nearest occurrence of the same words, else gone.
    let best = -1;
    for (let i = newText.indexOf(piece); i !== -1; i = newText.indexOf(piece, i + 1)) {
      if (best === -1 || Math.abs(i - s.start) < Math.abs(best - s.start)) best = i;
    }
    if (piece && best !== -1) moved.set(f.id, { start: best, end: best + piece.length });
    else { moved.delete(f.id); stale.push(f.id); }
  }
  return { spans: moved, stale };
}

/** The report's findings with their current spans; findings no longer open are left out. */
export function openFindings(findings: Finding[], spans: Spans): Finding[] {
  return findings.flatMap((f) => {
    const s = spans.get(f.id);
    return s ? [{ ...f, ...s }] : [];
  });
}
