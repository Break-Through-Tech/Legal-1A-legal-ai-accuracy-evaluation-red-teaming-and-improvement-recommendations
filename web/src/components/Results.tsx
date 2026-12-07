import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { Finding, Report, Severity } from "../api";
import {
  explain, results, SELF_HELP_URL, STATUS_LABEL, verdictDetail, verdictTitle,
} from "../copy";
import { byParagraph, diffSides, groupFindings, paragraphPieces, plural, type Group } from "../report";

interface Props {
  report: Report;
  onReset: () => void;
}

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

export function Results({ report, onReset }: Props) {
  const [active, setActive] = useState<string | null>(null);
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

  // Printing shows every section, open.
  useEffect(() => {
    const open = () => issues.current?.querySelectorAll("details").forEach((d) => { d.open = true; });
    window.addEventListener("beforeprint", open);
    return () => window.removeEventListener("beforeprint", open);
  }, []);

  function showCard(findingId: string) {
    const card = cardOf.get(findingId);
    if (!card) return;
    const el = document.getElementById(`card-${card}`);
    const details = el?.closest("details");
    if (details) details.open = true;
    setActive(card);
    scrollToId(`card-${card}`);
  }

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
          {groups.problem.map((g) => (
            <Card key={g.key} group={g} active={active === g.first.id} onActivate={setActive} />
          ))}
          <Section title={results.reviewTitle} note={results.reviewNote} groups={groups.review}
            active={active} onActivate={setActive} />
          <Section title={results.infoTitle} groups={groups.info} active={active} onActivate={setActive} />
          <Section title={results.okTitle} groups={groups.ok} active={active} onActivate={setActive} compact />

          <aside className="help glass no-print">
            <h2>{results.helpTitle}</h2>
            <p>{results.helpText}</p>
            <a href={SELF_HELP_URL} target="_blank" rel="noopener noreferrer">{results.helpLink} ↗</a>
          </aside>
        </div>

        <DocumentView report={report} activeCard={active} cardOf={cardOf} onMarkClick={showCard} />
      </div>
    </div>
  );
}

function Section({ title, note, groups, active, onActivate, compact = false }: {
  title: string; note?: string; groups: Group[]; active: string | null;
  onActivate: (id: string) => void; compact?: boolean;
}) {
  if (groups.length === 0) return null;
  return (
    <details className="section">
      <summary>
        <span>{title}</span>
        <span className="count">{groups.length}</span>
      </summary>
      {note && <p className="muted small">{note}</p>}
      {groups.map((g) => (
        <Card key={g.key} group={g} active={active === g.first.id} onActivate={onActivate} compact={compact} />
      ))}
    </details>
  );
}

function Card({ group, active, onActivate, compact = false }: {
  group: Group; active: boolean; onActivate: (id: string) => void; compact?: boolean;
}) {
  const f = group.first;
  const [next, setNext] = useState(0);
  const count = group.findings.length;

  function show() {
    const target = group.findings[next % count];
    setNext(next + 1);
    onActivate(f.id);
    // Verified findings have no highlight, so fall back to their paragraph.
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
    <article id={`card-${f.id}`} className={`card glass card-${f.severity}${active ? " active" : ""}`}>
      <header className="card-head">
        <SeverityIcon severity={f.severity} />
        <span className="card-label">{STATUS_LABEL[f.status]}</span>
      </header>
      {/* A changed quote is shown in full in its comparison below. */}
      {!f.diff && <p className="cite">{f.kind === "quote" ? `“${f.text}”` : f.text}</p>}
      {explain(f) && <p className="explain">{explain(f)}</p>}
      <Details finding={f} />
      <div className="card-foot no-print">
        <button type="button" className="link-button" onClick={show}>{results.showInDocument}</button>
        {count > 1 && <span className="muted small">{results.appears(count)}</span>}
      </div>
    </article>
  );
}

function Details({ finding }: { finding: Finding }) {
  if (finding.status === "wrong_number" && finding.correct?.length) {
    return (
      <ul className="correct">
        {finding.correct.map((c) => {
          const cite = `${c.case_name}, ${c.reporter}${c.year ? ` (Alaska ${c.year})` : ""}`;
          return (
            <li key={cite}>
              <span className="cite">{cite}</span>
              <CopyButton text={cite} label={results.copy} />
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

function DocumentView({ report, activeCard, cardOf, onMarkClick }: {
  report: Report; activeCard: string | null; cardOf: Map<string, string>; onMarkClick: (id: string) => void;
}) {
  const perParagraph = useMemo(() => byParagraph(report.findings), [report]);
  const marked = report.findings.filter((f) => f.severity !== "ok").length;
  return (
    <section className="document" aria-label={results.documentTitle}>
      <h2 className="document-title">
        {results.documentTitle}
        {marked > 0 && <span className="muted small"> · {plural(marked, results.mark, results.marks)}</span>}
      </h2>
      <div className="paper glass">
        {report.paragraphs.map((text, idx) => {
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
    </section>
  );
}
