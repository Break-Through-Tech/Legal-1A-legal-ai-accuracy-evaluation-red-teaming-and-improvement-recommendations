import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { Finding, Report, Severity } from "../api";
import { explain, results, STATUS_LABEL, verdictDetail, verdictTitle } from "../copy";
import { download, makeDocx } from "../docx";
import {
  byParagraph, diffSides, fixesFor, groupFindings, openFindings, paragraphPieces, relocate,
  replaceSpan, type Group, type Spans,
} from "../report";
import { SelfHelp } from "./Layout";

interface Props {
  report: Report;
  onReset: () => void;
  /** Check the edited text again. */
  onRecheck: (text: string) => void;
}

type Resolution = "corrected" | "edited";

function reducedMotion() {
  return window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
}

function scrollToId(id: string, fallbackId?: string) {
  const el = document.getElementById(id) ?? (fallbackId ? document.getElementById(fallbackId) : null);
  el?.scrollIntoView({ behavior: reducedMotion() ? "auto" : "smooth", block: "center" });
}

export function SeverityIcon({ severity }: { severity: Severity }) {
  const paths: Record<Severity, string> = {
    problem: "M8 4.5v4.5M8 11.5v.01",
    review: "M4.5 9c1-1.5 2-1.5 3.5 0s2.5 1.5 3.5 0",
    info: "M8 7.5v4M8 4.5v.01",
    ok: "M5 8.2l2 2 4-4.4",
  };
  return (
    <svg aria-hidden="true" viewBox="0 0 16 16" width="18" height="18" className={`icon icon-${severity}`}>
      <circle cx="8" cy="8" r="7.25" fill="currentColor" />
      <path d={paths[severity]} fill="none" stroke="#fff" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

/** What a card can do to the document. */
interface CardActions {
  active: string | null;
  setActive: (id: string) => void;
  spans: Spans;
  paragraphs: string[];
  resolved: Map<string, Resolution>;
  accept: (group: Group, fixIndex: number) => void;
  editAt: (f: Finding) => void;
}

export function Results({ report, onReset, onRecheck }: Props) {
  const [active, setActive] = useState<string | null>(null);
  const [paragraphs, setParagraphs] = useState(report.paragraphs);
  const [spans, setSpans] = useState<Spans>(
    () => new Map(report.findings.map((f) => [f.id, { start: f.start, end: f.end }])));
  const [resolved, setResolved] = useState<Map<string, Resolution>>(new Map());
  const [editing, setEditing] = useState(false);
  const [focus, setFocus] = useState<{ index: number; start: number; end: number } | null>(null);
  const issues = useRef<HTMLDivElement>(null);

  const groups = useMemo(() => ({
    problem: groupFindings(report.findings, "problem"),
    review: groupFindings(report.findings, "review"),
    info: groupFindings(report.findings, "info"),
    ok: groupFindings(report.findings, "ok"),
  }), [report]);

  // finding id -> the card that shows it
  const cardOf = useMemo(() => {
    const map = new Map<string, string>();
    for (const list of Object.values(groups)) {
      for (const g of list) for (const f of g.findings) map.set(f.id, g.first.id);
    }
    return map;
  }, [groups]);

  const changes = paragraphs.reduce((n, p, i) => n + (p !== report.paragraphs[i] ? 1 : 0), 0);

  // Printing shows every section, open.
  useEffect(() => {
    const open = () => issues.current?.querySelectorAll("details").forEach((d) => { d.open = true; });
    window.addEventListener("beforeprint", open);
    return () => window.removeEventListener("beforeprint", open);
  }, []);

  function markResolved(ids: string[], how: Resolution) {
    if (ids.length === 0) return;
    setResolved((prev) => {
      const next = new Map(prev);
      for (const id of ids) if (!next.has(id)) next.set(id, how);
      return next;
    });
  }

  function showCard(findingId: string) {
    const card = cardOf.get(findingId);
    if (!card) return;
    const el = document.getElementById(`card-${card}`);
    const details = el?.closest("details");
    if (details) details.open = true;
    setActive(card);
    scrollToId(`card-${card}`);
  }

  /** Apply the chosen correction to every open occurrence of this issue. */
  function accept(group: Group, fixIndex: number) {
    let text = paragraphs;
    let current = spans;
    const done: string[] = [];
    const stale: string[] = [];
    for (const f of group.findings) {
      const at = current.get(f.id);
      if (!at) continue;
      const fix = fixesFor(f, text[f.paragraph_index].slice(at.start, at.end))[fixIndex];
      if (!fix) continue;
      const out = replaceSpan(text, report.findings, current, f, fix.text);
      text = out.paragraphs;
      current = out.spans;
      done.push(f.id);
      stale.push(...out.stale);
    }
    setParagraphs(text);
    setSpans(current);
    markResolved(done, "corrected");
    markResolved(stale, "edited");
    setActive(group.first.id);
  }

  function editAt(f: Finding) {
    const at = spans.get(f.id);
    setEditing(true);
    setActive(cardOf.get(f.id) ?? null);
    setFocus({ index: f.paragraph_index, start: at?.start ?? 0, end: at?.end ?? 0 });
  }

  function editParagraph(index: number, text: string) {
    const out = relocate(paragraphs[index], text, index, report.findings, spans);
    setParagraphs((prev) => prev.map((p, i) => (i === index ? text : p)));
    setSpans(out.spans);
    markResolved(out.stale, "edited");
  }

  const actions: CardActions = { active, setActive, spans, paragraphs, resolved, accept, editAt };
  const kept = paragraphs.filter((p) => p.trim());

  const verdict = report.summary.verdict;
  return (
    <div className="results">
      <section className={`verdict glass verdict-${verdict}`} aria-live="polite">
        <SeverityIcon severity={verdict === "problems" ? "problem" : verdict === "clear" ? "ok" : "info"} />
        <div>
          <h1>{verdictTitle(report)}</h1>
          <p>{verdictDetail(report)}</p>
        </div>
      </section>
      <p className="muted small scope-note">{results.scopeNote}</p>

      <div className="actions no-print">
        <button type="button" className="button lime" onClick={onReset}>{results.again}</button>
        <button type="button" className="button glass-button" onClick={() => window.print()}>{results.print}</button>
      </div>

      <div className="results-grid">
        <div className="issues" ref={issues}>
          {groups.problem.map((g) => <Card key={g.key} group={g} actions={actions} />)}
          <Section title={results.reviewTitle} note={results.reviewNote} groups={groups.review} actions={actions} />
          <Section title={results.infoTitle} groups={groups.info} actions={actions} />
          <Section title={results.okTitle} groups={groups.ok} actions={actions} compact />

          <aside className="help glass no-print">
            <h2>{results.helpTitle}</h2>
            <SelfHelp parts={results.help} />
          </aside>
        </div>

        <section className="document" aria-label={results.documentTitle}>
          <div className="document-head">
            <h2 className="document-title">
              {results.documentTitle}
              {changes > 0 && <span className="muted small"> · {results.changes(changes)}</span>}
            </h2>
            <button type="button" className="button small-button glass-button no-print"
              aria-pressed={editing} onClick={() => { setEditing(!editing); setFocus(null); }}>
              {editing ? results.doneEditing : results.editDocument}
            </button>
          </div>

          {editing
            ? <EditView paragraphs={paragraphs} findings={openFindings(report.findings, spans)}
                activeCard={active} cardOf={cardOf} focus={focus} onChange={editParagraph} />
            : <DocumentView paragraphs={paragraphs} findings={openFindings(report.findings, spans)}
                activeCard={active} cardOf={cardOf} onMarkClick={showCard} />}

          <div className="export no-print">
            {(changes > 0 || editing) && <p className="muted small">{results.editNote}</p>}
            <div className="export-buttons">
              {changes > 0 && (
                <button type="button" className="button lime small-button"
                  onClick={() => onRecheck(kept.join("\n\n"))}>{results.recheck}</button>
              )}
              <button type="button" className="button small-button glass-button"
                onClick={() => download(makeDocx(kept), "checked-document.docx")}>{results.downloadWord}</button>
              <button type="button" className="button small-button glass-button"
                onClick={() => download(new Blob([kept.join("\r\n\r\n")], { type: "text/plain;charset=utf-8" }),
                  "checked-document.txt")}>{results.downloadText}</button>
            </div>
            <p className="muted small">{results.exportNote}</p>
          </div>
        </section>
      </div>
    </div>
  );
}

function Section({ title, note, groups, actions, compact = false }: {
  title: string; note?: string; groups: Group[]; actions: CardActions; compact?: boolean;
}) {
  if (groups.length === 0) return null;
  return (
    <details className="section">
      <summary>
        <span>{title}</span>
        <span className="count">{groups.length}</span>
      </summary>
      {note && <p className="muted small">{note}</p>}
      {groups.map((g) => <Card key={g.key} group={g} actions={actions} compact={compact} />)}
    </details>
  );
}

/** Clicks on a card's own buttons and links do not count as clicking the card. */
function fromControl(target: EventTarget | null) {
  return target instanceof Element && target.closest("button, a, summary") !== null;
}

function Card({ group, actions, compact = false }: { group: Group; actions: CardActions; compact?: boolean }) {
  const f = group.first;
  const [next, setNext] = useState(0);
  const count = group.findings.length;
  const active = actions.active === f.id;
  const open = group.findings.filter((x) => actions.spans.has(x.id));
  const state: Resolution | null = open.length > 0 ? null
    : group.findings.some((x) => actions.resolved.get(x.id) === "corrected") ? "corrected"
    : group.findings.some((x) => actions.resolved.has(x.id)) ? "edited" : null;

  // The corrections offered, worked out from the first open occurrence.
  const firstAt = open[0] && actions.spans.get(open[0].id);
  const fixes = open[0] && firstAt
    ? fixesFor(open[0], actions.paragraphs[open[0].paragraph_index].slice(firstAt.start, firstAt.end))
    : [];

  function show() {
    const list = open.length ? open : group.findings;
    const target = list[next % list.length];
    setNext(next + 1);
    actions.setActive(f.id);
    // Verified and resolved findings have no highlight, so fall back to their paragraph.
    scrollToId(`mark-${target.id}`, `para-${target.paragraph_index}`);
  }

  if (compact) {
    return (
      <div id={`card-${f.id}`} className={`card compact${active ? " active" : ""}`}>
        <SeverityIcon severity={f.severity} />
        <button type="button" className="link-button cite" onClick={show}>{f.text}</button>
      </div>
    );
  }

  return (
    <article
      id={`card-${f.id}`}
      className={`card glass card-${f.severity} clickable${active ? " active" : ""}${state ? " resolved" : ""}`}
      title={results.showInDocument}
      tabIndex={0}
      aria-label={`${STATUS_LABEL[f.status]}: ${f.text}. ${results.showInDocument}`}
      onClick={(e) => { if (!fromControl(e.target)) show(); }}
      onKeyDown={(e) => {
        if (e.target === e.currentTarget && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); show(); }
      }}
    >
      <header className="card-head">
        <SeverityIcon severity={f.severity} />
        <span className="card-label">{STATUS_LABEL[f.status]}</span>
        {state && <span className={`state-pill state-${state}`}>{results[state]}</span>}
      </header>
      {/* A changed quote is shown in full in its comparison below. */}
      {!f.diff && <p className="cite">{f.kind === "quote" ? `“${f.text}”` : f.text}</p>}
      {!state && explain(f) && <p className="explain">{explain(f)}</p>}
      {!state && <Details finding={f} fixes={fixes} onAccept={(i) => actions.accept(group, i)} />}
      {!state && (
        <div className="card-foot no-print">
          {fixes.length > 0 && !f.correct?.length && (
            <button type="button" className="button lime small-button" onClick={() => actions.accept(group, 0)}>
              {results.accept}
            </button>
          )}
          {f.severity !== "ok" && (
            <button type="button" className="button small-button glass-button" onClick={() => actions.editAt(open[0] ?? f)}>
              {results.editHere}
            </button>
          )}
          {count > 1 && <span className="muted small">{results.appears(count)}</span>}
        </div>
      )}
    </article>
  );
}

function Details({ finding, fixes, onAccept }: {
  finding: Finding; fixes: { text: string }[]; onAccept: (i: number) => void;
}) {
  if (finding.status === "wrong_number" && finding.correct?.length) {
    return (
      <ul className="correct">
        {finding.correct.map((c, i) => {
          const cite = `${c.case_name}, ${c.reporter}${c.year ? ` (Alaska ${c.year})` : ""}`;
          return (
            <li key={cite}>
              <span className="cite">{cite}</span>
              {fixes[i]
                ? <button type="button" className="button lime small-button no-print" onClick={() => onAccept(i)}>
                    {results.useCitation}
                  </button>
                : <CopyButton text={cite} label={results.copy} />}
            </li>
          );
        })}
      </ul>
    );
  }
  if (finding.diff && finding.source) {
    const { draft, law } = diffSides(finding.diff);
    return (
      <div className="diff">
        <p className="diff-label">{results.yourDocument}</p>
        <p className="diff-text">
          {joinWords(draft.map((d, i) => d.op === "added"
            ? <mark key={i} className="added" title={results.added}>{d.text}</mark>
            : <span key={i}>{d.text}</span>))}
        </p>
        <p className="diff-label">{results.lawSays} <span className="muted">({finding.source.citation})</span></p>
        <p className="diff-text">
          {joinWords(law.map((d, i) => d.op === "missing"
            ? <mark key={i} className="missing" title={results.missing}>{d.text}</mark>
            : <span key={i}>{d.text}</span>))}
        </p>
        <p className="legend muted small">
          <mark className="added">&nbsp;&nbsp;</mark> {results.added}
          {law.some((d) => d.op === "missing") && <> · <mark className="missing">&nbsp;&nbsp;</mark> {results.missing}</>}
        </p>
        <CopyButton text={finding.source.text} label={results.copyLaw} />
      </div>
    );
  }
  return null;
}

/** Put a space between word runs. */
function joinWords(parts: ReactNode[]): ReactNode[] {
  return parts.flatMap((part, i) => (i ? [" ", part] : [part]));
}

function CopyButton({ text, label }: { text: string; label: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      type="button"
      className="button small-button no-print"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text);
          setCopied(true);
          setTimeout(() => setCopied(false), 2000);
        } catch {
          // clipboard blocked: nothing to do, the text is on screen
        }
      }}
    >
      {copied ? results.copied : label}
    </button>
  );
}

function DocumentView({ paragraphs, findings, activeCard, cardOf, onMarkClick }: {
  paragraphs: string[]; findings: Finding[]; activeCard: string | null;
  cardOf: Map<string, string>; onMarkClick: (id: string) => void;
}) {
  const perParagraph = useMemo(() => byParagraph(findings), [findings]);
  return (
    <div className="paper glass">
      {paragraphs.map((text, idx) => {
        if (!text.trim()) return null;
        const pieces = paragraphPieces(text, perParagraph.get(idx) ?? []);
        const seen = new Set<string>(); // a finding split by an overlap gets its id once
        return (
          <p key={idx} id={`para-${idx}`}>
            {pieces.map((piece, i) => {
              const f = piece.finding;
              if (!f) return <span key={i}>{piece.text}</span>;
              const isActive = activeCard !== null && cardOf.get(f.id) === activeCard;
              return (
                <mark
                  key={i}
                  id={seen.has(f.id) ? undefined : (seen.add(f.id), `mark-${f.id}`)}
                  className={`hl hl-${f.severity}${isActive ? " active" : ""}`}
                  tabIndex={0}
                  role="button"
                  aria-label={`${STATUS_LABEL[f.status]}: ${piece.text}`}
                  onClick={() => onMarkClick(f.id)}
                  onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onMarkClick(f.id); } }}
                >
                  {piece.text}
                </mark>
              );
            })}
          </p>
        );
      })}
    </div>
  );
}

/** The document as editable paragraphs, with flagged words still highlighted. */
function EditView({ paragraphs, findings, activeCard, cardOf, focus, onChange }: {
  paragraphs: string[]; findings: Finding[]; activeCard: string | null; cardOf: Map<string, string>;
  focus: { index: number; start: number; end: number } | null;
  onChange: (index: number, text: string) => void;
}) {
  const perParagraph = useMemo(() => byParagraph(findings), [findings]);
  return (
    <div className="paper glass editing">
      {paragraphs.map((text, idx) => (text.trim() || focus?.index === idx) ? (
        <EditableParagraph key={idx} id={`para-${idx}`} label={results.editLabel(idx + 1)} value={text}
          findings={perParagraph.get(idx) ?? []} activeCard={activeCard} cardOf={cardOf}
          focus={focus?.index === idx ? focus : null} onChange={(t) => onChange(idx, t)} />
      ) : null)}
    </div>
  );
}

/**
 * A textarea laid exactly over a copy of its text in which the flagged words
 * are highlighted. The copy's text is invisible, so only the highlights show
 * through, and they follow the words as the user types.
 */
function EditableParagraph({ id, label, value, findings, activeCard, cardOf, focus, onChange }: {
  id: string; label: string; value: string; findings: Finding[]; activeCard: string | null;
  cardOf: Map<string, string>; focus: { start: number; end: number } | null;
  onChange: (text: string) => void;
}) {
  const ref = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el || !focus) return;
    el.scrollIntoView({ behavior: reducedMotion() ? "auto" : "smooth", block: "center" });
    el.focus({ preventScroll: true });
    el.setSelectionRange(focus.start, focus.end);
  }, [focus]);
  const pieces = paragraphPieces(value, findings);
  return (
    <div className="edit-wrap">
      <div className="edit-highlights" aria-hidden="true">
        {pieces.map((piece, i) => {
          const f = piece.finding;
          if (!f) return <span key={i}>{piece.text}</span>;
          const isActive = activeCard !== null && cardOf.get(f.id) === activeCard;
          return <mark key={i} className={`hl hl-${f.severity}${isActive ? " active" : ""}`}>{piece.text}</mark>;
        })}
        {/* keeps a trailing line break from collapsing */}
        {"\u200b"}
      </div>
      <textarea ref={ref} id={id} className="edit-paragraph" aria-label={label} value={value} rows={1}
        spellCheck onChange={(e) => onChange(e.target.value)} />
    </div>
  );
}
