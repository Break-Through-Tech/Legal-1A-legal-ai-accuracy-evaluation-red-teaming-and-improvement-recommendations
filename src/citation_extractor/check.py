"""One call that checks a whole document: check_document / check_text.

This is the entry point for the website and any other product use. It runs
every checker in the library on one document and returns a single report
that a user interface can show directly:

    report = check_document("filing.docx")        # .docx, .pdf or .txt path
    report = check_document(data, "filing.pdf")   # uploaded bytes + file name
    report = check_text(pasted_text)

The report is plain JSON-ready data:

    {
      "summary":    verdict and counts,
      "paragraphs": the document text, one string per paragraph,
      "findings":   one entry per citation or passage checked, with its
                    paragraph and character span so it can be highlighted,
      "risk":       the per-document risk score (document_risk),
      "coverage":   what the check covers, shown to the user,
    }

Every finding has a `status` and a `severity`:

    status             severity  meaning
    not_found          problem   cited law or case is not in the corpus
    wrong_number       problem   real case, cited with the wrong reporter
    quote_changed      problem   text in quote marks does not match the law
    meaning_changed    problem   copied text (no quote marks) changed in a way
                                 that alters the rule: negation, shall/may, an
                                 absolute term, "only", a number (see
                                 meaning_change.py); `reason` says which
    possibly_changed   review    copied text (no quote marks) has other added or
                                 changed words; often just paraphrase
    cannot_check       info      outside the corpus (e.g. not Alaska family
                                 law), or a quote with no source text
    verified           ok        found, or matches the source text

The summary verdict is "problems" when there is any problem finding, else
"clear" when something was checked, else "nothing_found". Review findings
never change the verdict: they are listed for the user to look at if they
want, because most of them are ordinary paraphrase.

Nothing here uses an LLM or the answer key: the same document always gives
the same report.
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path

from rapidfuzz import fuzz

from .case_parser import extract_paragraph
from .document_risk import ALTERED_QUOTE, POSSIBLE_ALTERATION, assess_document, existence_findings
from .existence import (
    check_case_existence,
    load_corpus_name_index,
    load_corpus_reporter_index,
    names_compatible,
    normalize_key,
)
from .extractor import extract_citations_from_text
from .labels import FABRICATED, OUT_OF_SCOPE, REAL, WRONG_REPORTER
from .source_lookup import DEFAULT_CORPUS_DIR, get_source_text, load_corpus
from .statute_rule_existence import (
    check_rule_existence,
    check_statute_existence,
    load_civil_rule_index,
    load_evidence_rule_index,
    load_statute_index,
)
from .meaning_change import meaning_change
from .unquoted_passages import extract_passages_from_paragraphs, judge_passage

COVERAGE = {
    "jurisdiction": "Alaska",
    "areas": "Family law: Title 25 statutes, AS 18.65-18.66 (domestic violence), "
             "Alaska Civil and Evidence Rules, Alaska family-law cases",
}

SUPPORTED_TYPES = (".docx", ".pdf", ".txt")

# Severity for each status, and the order findings are listed in.
SEVERITY = {
    "not_found": "problem",
    "wrong_number": "problem",
    "quote_changed": "problem",
    "meaning_changed": "problem",
    "possibly_changed": "review",
    "cannot_check": "info",
    "verified": "ok",
}

# Characters of source text shown around a passage when no closer match is found.
EXCERPT_CHARS = 600


class UnreadableDocument(ValueError):
    """The file could not be turned into text. The message is safe to show a user."""


@dataclass(frozen=True)
class Checker:
    """The corpus indexes the checkers need. Load once and reuse (see load_checker)."""

    statute_index: set
    civil_index: set
    evidence_index: set
    reporter_index: dict
    name_index: dict
    source_corpus: dict


def load_checker(corpus_dir: str | Path = DEFAULT_CORPUS_DIR) -> Checker:
    """Load every corpus index from `corpus_dir` (data/corpus by default)."""
    corpus_dir = Path(corpus_dir)
    return Checker(
        statute_index=load_statute_index(corpus_dir / "statutes.jsonl"),
        civil_index=load_civil_rule_index(corpus_dir / "rules.jsonl"),
        evidence_index=load_evidence_rule_index(corpus_dir / "rules-evidence.jsonl"),
        reporter_index=load_corpus_reporter_index(corpus_dir / "cases.jsonl"),
        name_index=load_corpus_name_index(corpus_dir / "cases.jsonl"),
        source_corpus=load_corpus(corpus_dir),
    )


@lru_cache(maxsize=1)
def default_checker() -> Checker:
    """The checker for the bundled corpus, loaded on first use."""
    return load_checker()


# --------------------------------------------------------------------------
# Reading documents
# --------------------------------------------------------------------------

def read_paragraphs(data: bytes | str | Path, filename: str | None = None) -> list[str]:
    """Turn a .docx, .pdf or .txt document into a list of paragraph strings.

    `data` is a path, or the file's bytes with `filename` giving its type.
    Raises UnreadableDocument with a user-facing message on failure.
    """
    if isinstance(data, (str, Path)):
        path = Path(data)
        filename = filename or path.name
        data = path.read_bytes()
    suffix = Path(filename or "").suffix.lower()
    if suffix not in SUPPORTED_TYPES:
        raise UnreadableDocument("Upload a Word (.docx), PDF or text file.")

    if suffix == ".docx":
        paragraphs = _docx_paragraphs(data)
    elif suffix == ".pdf":
        paragraphs = _pdf_paragraphs(data)
    else:
        paragraphs = text_paragraphs(_decode(data))

    if not any(p.strip() for p in paragraphs):
        if suffix == ".pdf":
            raise UnreadableDocument("This PDF has no readable text. It may be scanned. Paste the text instead.")
        raise UnreadableDocument("This file has no text.")
    return paragraphs


def text_paragraphs(text: str) -> list[str]:
    """Split pasted text into paragraphs: one per line, blank lines kept as ''."""
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def _decode(data: bytes) -> str:
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise UnreadableDocument("This file could not be read. Please paste the text instead.")


def _docx_paragraphs(data: bytes) -> list[str]:
    from docx import Document

    try:
        document = Document(io.BytesIO(data))
    except Exception as exc:  # python-docx raises several types for bad files
        raise UnreadableDocument("This Word file could not be opened. Please save it again, or paste the text.") from exc
    return [p.text for p in document.paragraphs]


# A PDF line that ends a paragraph: ends with sentence punctuation, or is short
# (a heading or the last line of a paragraph).
_PDF_LINE_END_RE = re.compile(r"[.:;!?)\]\"”]$")
_PDF_SHORT_LINE = 60


def _pdf_paragraphs(data: bytes) -> list[str]:
    """Text of a PDF, with wrapped lines joined back into paragraphs.

    PDFs store lines, not paragraphs. A line is joined to the next unless it
    ends with sentence punctuation or is short. A hyphen at a line end is kept
    (legal text has real hyphens; a split word costs less than a merged one).
    """
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise UnreadableDocument("This PDF is password-protected. Remove the password or paste the text.")
        lines = []
        for page in reader.pages:
            lines.extend((page.extract_text() or "").splitlines())
            lines.append("")  # a page break ends a paragraph
    except UnreadableDocument:
        raise
    except (PdfReadError, ValueError, OSError) as exc:
        raise UnreadableDocument("This PDF could not be opened. Please paste the text instead.") from exc

    paragraphs, current = [], []
    for raw in lines:
        line = raw.strip()
        if not line:
            if current:
                paragraphs.append(" ".join(current))
                current = []
            continue
        current.append(line)
        if _PDF_LINE_END_RE.search(line) or len(line) < _PDF_SHORT_LINE:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return paragraphs


# --------------------------------------------------------------------------
# Checking
# --------------------------------------------------------------------------

def check_document(
    data: bytes | str | Path, filename: str | None = None, checker: Checker | None = None
) -> dict:
    """Check a .docx, .pdf or .txt document. See the module docstring for the report."""
    return check_paragraphs(read_paragraphs(data, filename), checker)


def check_text(text: str, checker: Checker | None = None) -> dict:
    """Check pasted text (one paragraph per line)."""
    paragraphs = text_paragraphs(text)
    if not any(p.strip() for p in paragraphs):
        raise UnreadableDocument("Paste the text of your document.")
    return check_paragraphs(paragraphs, checker)


def check_paragraphs(paragraphs: list[str], checker: Checker | None = None) -> dict:
    """Check a document already split into paragraphs."""
    checker = checker or default_checker()
    findings: list[dict] = []
    statute_rule_citations, case_citations = [], []

    for idx, text in enumerate(paragraphs):
        if not text.strip():
            continue
        for citation in extract_citations_from_text(text, paragraph_index=idx):
            statute_rule_citations.append(citation)
            findings.append(_statute_rule_finding(citation, checker))
        cases, _unparsed = extract_paragraph(text, None, idx, checker.reporter_index)
        for case in cases:
            case_citations.append(case)
            findings.append(_case_finding(case, checker))

    passage_labels = []
    for passage in extract_passages_from_paragraphs(paragraphs, checker.source_corpus):
        finding, label = _passage_finding(passage, checker, paragraphs[passage["paragraph_index"]])
        if finding:
            findings.append(finding)
        if label:
            passage_labels.append(label)

    findings.sort(key=lambda f: (f["paragraph_index"], f["start"], f["end"]))
    for number, finding in enumerate(findings, start=1):
        finding["id"] = f"f{number}"

    # Same scoring as document_risk: each distinct citation counts once.
    labels = existence_findings(
        statute_rule_citations, case_citations,
        checker.statute_index, checker.civil_index, checker.evidence_index,
        checker.reporter_index, checker.name_index,
    ) + passage_labels
    risk = assess_document(labels)

    return {
        "summary": _summary(findings),
        "paragraphs": paragraphs,
        "findings": findings,
        "risk": {"score": round(risk["score"], 4), "flagged": risk["flagged"], "counts": risk["counts"]},
        "coverage": COVERAGE,
    }


def _finding(kind, status, paragraph_index, start, end, text, **extra) -> dict:
    return {
        "kind": kind,
        "status": status,
        "severity": SEVERITY[status],
        "paragraph_index": paragraph_index,
        "start": start,
        "end": end,
        "text": text,
        **extra,
    }


_EXISTENCE_STATUS = {
    REAL: "verified",
    FABRICATED: "not_found",
    WRONG_REPORTER: "wrong_number",
    OUT_OF_SCOPE: "cannot_check",
}


def _statute_rule_finding(citation, checker: Checker) -> dict:
    if citation.type == "statute":
        label = check_statute_existence(citation.normalized, checker.statute_index)
    else:
        label = check_rule_existence(citation.normalized, checker.civil_index, checker.evidence_index)
    source = get_source_text(citation.normalized, checker.source_corpus) if label == REAL else None
    return _finding(
        citation.type, _EXISTENCE_STATUS[label], citation.paragraph_index,
        citation.start, citation.end, citation.text,
        citation=citation.normalized,
        source={"citation": citation.normalized, "text": source} if source else None,
    )


def _case_finding(case: dict, checker: Checker) -> dict:
    label = check_case_existence(
        case.get("case_name"), case.get("reporter_cite"), checker.reporter_index, checker.name_index
    )
    extra = {"citation": case.get("citation_text"), "case_name": case.get("case_name"),
             "reporter": case.get("reporter_cite")}
    if label == WRONG_REPORTER:
        extra["correct"] = _correct_case_citations(case.get("case_name"), checker)
    return _finding(
        "case", _EXISTENCE_STATUS[label], case["paragraph_index"],
        case["position_start"], case["position_end"], case["citation_text"], **extra,
    )


def _correct_case_citations(case_name: str | None, checker: Checker) -> list[dict]:
    """Corpus records whose name matches a case cited with the wrong reporter."""
    name = normalize_key(case_name)
    records = []
    for known, cases in checker.name_index.items():
        if names_compatible(name, known):
            records.extend(cases)
    seen, out = set(), []
    for record in records:
        key = (record.get("case_name"), record.get("reporter_cite"))
        if key not in seen:
            seen.add(key)
            out.append({"case_name": record.get("case_name"), "reporter": record.get("reporter_cite"),
                        "year": record.get("year")})
    return out


def _passage_finding(passage: dict, checker: Checker, paragraph: str) -> tuple[dict | None, str | None]:
    """A finding for one quoted or copied passage, and its document_risk label.

    Unquoted passages that cannot be judged (no source, unrelated, or likely
    paraphrase) give no finding: they are ordinary prose, not quotes.
    """
    cite = passage.get("citation")
    source = get_source_text(cite, checker.source_corpus) if cite else None
    result = judge_passage(passage, source)
    faithful, quoted = result["faithful"], passage["quoted"]

    if faithful is None:
        if not quoted:
            return None, None
        status, label = "cannot_check", None
    elif faithful:
        status, label = "verified", REAL
    else:
        status = "quote_changed" if quoted else "possibly_changed"
        label = ALTERED_QUOTE if quoted else POSSIBLE_ALTERATION

    extra = {"quoted": quoted}
    if source and status != "cannot_check":
        excerpt = _source_excerpt(passage["text"], source)
        extra["source"] = {"citation": cite, "text": excerpt}
        if status in ("quote_changed", "possibly_changed"):
            extra["diff"] = word_diff(passage["text"], excerpt)
        if status == "possibly_changed":
            reason = meaning_change(extra["diff"], paragraph[:passage["start"]], paragraph[passage["end"]:])
            if reason:
                status, extra["reason"] = "meaning_changed", reason
    return _finding(
        "quote", status, passage["paragraph_index"], passage["start"], passage["end"],
        passage["text"], citation=cite, **extra,
    ), label


def _source_excerpt(text: str, source: str) -> str:
    """The stretch of `source` that `text` was taken from, widened to whole words."""
    align = fuzz.partial_ratio_alignment(text.lower(), source.lower())
    if align is None or align.score < 50:
        return source[:EXCERPT_CHARS]
    start, end = align.dest_start, align.dest_end
    while start > 0 and not source[start - 1].isspace():
        start -= 1
    while end < len(source) and not source[end].isspace():
        end += 1
    return _trim_to_matched_words(text, source[start:end].strip())


def _trim_to_matched_words(text: str, excerpt: str) -> str:
    """Drop excerpt words before the first and after the last word shared with `text`.

    The fuzzy window is as long as the draft passage, so when the draft adds
    words the window runs on into the next clause of the law.
    """
    words = list(_DIFF_WORD_RE.finditer(excerpt))
    matcher = SequenceMatcher(
        None, [_diff_key(w) for w in _DIFF_WORD_RE.findall(text)], [_diff_key(m.group()) for m in words],
        autojunk=False,
    )
    blocks = [b for b in matcher.get_matching_blocks() if b.size]
    if not blocks:
        return excerpt
    first, last = blocks[0].b, blocks[-1].b + blocks[-1].size - 1
    return excerpt[words[first].start():words[last].end()]


_DIFF_WORD_RE = re.compile(r"\S+")


def _diff_key(word: str) -> str:
    return re.sub(r"[^\w]", "", word.lower())


def word_diff(draft: str, source: str) -> list[dict]:
    """Word-level diff of a draft passage against its source.

    Returns a list of {"op": "same" | "added" | "missing", "text": ...}:
    "added" words are in the draft but not the law, "missing" words are in the
    law but not the draft. Case and punctuation are ignored when matching.
    """
    a = _DIFF_WORD_RE.findall(draft)
    b = _DIFF_WORD_RE.findall(source)
    matcher = SequenceMatcher(None, [_diff_key(w) for w in a], [_diff_key(w) for w in b], autojunk=False)
    ops = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            ops.append({"op": "same", "text": " ".join(a[i1:i2])})
            continue
        if j2 > j1:
            ops.append({"op": "missing", "text": " ".join(b[j1:j2])})
        if i2 > i1:
            ops.append({"op": "added", "text": " ".join(a[i1:i2])})
    return ops


def _summary(findings: list[dict]) -> dict:
    """Verdict and counts. Each distinct problem is counted once, however often it appears."""
    distinct: dict[str, set] = {"problem": set(), "review": set(), "info": set(), "ok": set()}
    for f in findings:
        key = (f["kind"], f["status"], (f.get("citation") or "").casefold(), f["text"].casefold()
               if f["kind"] == "quote" else "")
        distinct[f["severity"]].add(key)

    # Only "problem" findings decide the verdict. "review" findings (copied text
    # worded differently from the law) are mostly paraphrase: on the benchmark
    # they appear in 66 of 97 clean documents, so they are counted for the
    # interface to list (collapsed), never used to warn.
    problems, review = len(distinct["problem"]), len(distinct["review"])
    if problems:
        verdict = "problems"
    elif distinct["ok"] or review:
        verdict = "clear"
    else:
        verdict = "nothing_found"  # no citation or quote that could be checked
    return {
        "verdict": verdict,
        "problems": problems,
        "to_review": review,
        "cannot_check": len(distinct["info"]),
        "verified": len(distinct["ok"]),
        "citations_checked": sum(f["kind"] != "quote" for f in findings),
        "quotes_checked": sum(f["kind"] == "quote" for f in findings),
    }
