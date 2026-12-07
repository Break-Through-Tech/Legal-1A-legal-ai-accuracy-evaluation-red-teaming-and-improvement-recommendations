"""Find verbatim passages of law that are NOT in quote marks.

Drafts often copy statute text straight into a sentence:

    Under AS 25.24.200, a petition ... may be filed when incompatibility of
    temperament has caused the irremediable breakdown of the marriage.

The quote extractor only sees text between quote marks, so this module finds
these passages by aligning each paragraph's words against the text of every
authority cited near it. The citation may come before or after the passage.

Unquoted text is usually paraphrase: a drafter copies a run of statute words,
then carries on in their own words. That is not a misquote. So a passage is
a run of at least MIN_RUN words copied verbatim, extended only when the run
reaches the end of a source clause and the draft adds 1-MAX_TAIL words before
its own punctuation ("... of the marriage under all circumstances."). The
fidelity checker then decides; a plain verbatim run is an exact match.

A passage can also be flagged for what the draft LEAVES OUT: if a copied run ends
where the source goes on with an exception ("..., except that the court may not
consider ...") and the draft stops there, the passage is flagged as an
omission and carries the dropped text as evidence.

A copied run that stops in the middle of a citation is a CHANGED REFERENCE when
the draft cites something else there ("... of the child under AS 25.24.150(c)"
for the statute's "under AS 25.20.060 - 25.20.130"), unless the draft started a
new sentence first.

A changed word next to a verbatim run is checked only when it is a MEANING
WORD: one that limits, negates, permits or counts ("only", "not", "may",
"any"; see MEANING_CLASSES). An earlier rule flagged every changed word and
raised ~600 false alarms, because in unquoted text most changed words are
ordinary paraphrase. Two placements are checked:

  - boundary: a meaning word just before a run on one side has no
    counterpart earlier in the same clause on the other side
    ("determination only if (1) this state" -> "determination if this state")
  - gap: two runs of MIN_ANCHOR+ words separated by 1-MAX_GAP words whose
    meaning words differ ("underemployed when" -> "underemployed only when")

The passage then includes the changed words, so the fidelity checker scores
it below 100. Quoted passages, which promise to be verbatim, still get the
full check.
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher

from .extractor import normalize_citation
from .quote_extractor import CITATION_PATTERNS, extract_quotes
from .quote_fidelity import LIST_MARKER_RE, _PUNCT_MAP
from .source_lookup import get_source_text
from .source_search import get_index

# Shortest run of matching words that counts as copied text.
MIN_RUN = 8

# Most words added after the end of a source clause.
MAX_TAIL = 4

# Shortest verbatim run on each side of a gap.
MIN_ANCHOR = 4

# Most words in a gap, on either side.
MAX_GAP = 3

# Words that open an exception to the sentence before them. A draft that stops
# just before one has dropped the exception.
EXCEPTION_WORDS = {"except", "unless", "provided"}

# Most source words between the end of a run and the exception word. Allows a
# word the draft changed at the end ("child" written as "children").
OMISSION_GAP = 2

# Most words of dropped text kept as evidence.
OMITTED_MAX_WORDS = 30

# Words checked just before a run.
WINDOW = 2

# Words checked just before a run for limit words ("only", "unless", "except").
# These change what the law covers more than any other word, so they are looked
# for further back than the rest. Widening WINDOW for every class flags far more
# ordinary paraphrase (see improvement.md, method G).
LIMIT_WINDOW = 3

# Words whose loss or gain changes what the law says, by kind. Words in the
# same class stand in for each other ("each"/"every"). "shall", "must" and
# "will" are left out: swaps between them keep the same force (DATA_DICTIONARY
# §8.6), and only "may" makes a duty permissive.
MEANING_CLASSES = {
    **dict.fromkeys(("only", "solely", "unless", "except"), "limit"),
    **dict.fromkeys(("not", "no", "never", "neither", "nor"), "negation"),
    "may": "permission",
    **dict.fromkeys(("any", "all", "each", "every", "either"), "quantifier"),
}

WORD_RE = re.compile(r"[^\W_]+")
# A period ends a clause only before a space or the end: "AS 25.24.150" does not.
CLAUSE_END_RE = re.compile(r"[;:,!?\"“”()]|\.(?=\s|$)")
# Where a clause starts, for the boundary rule. Commas and list markers do not
# count: statutes list conditions with them ("only if (1) ..., (2) ...").
SENTENCE_END_RE = re.compile(r"[;:!?]|\.(?=\s|$)")
NEXT_CHAR_RE = re.compile(r"\s*(\S|$)")


def _strip_markers(text: str) -> str:
    """Same length as `text`, with list markers blanked and curly punctuation straightened."""
    return LIST_MARKER_RE.sub(lambda m: " " * len(m.group()), text.translate(_PUNCT_MAP))


def _words(text: str) -> list[re.Match]:
    """Word tokens with character offsets, normalized like normalize_text."""
    # Both steps replace characters one-for-one, so offsets stay valid.
    return list(WORD_RE.finditer(_strip_markers(text)))


def _meaning(tokens: list[str]) -> set[str]:
    return {MEANING_CLASSES[t] for t in tokens if t in MEANING_CLASSES}


def _near_run(clause: list[str]) -> set[str]:
    """Meaning classes close enough to the run to count: WINDOW words, or LIMIT_WINDOW for limit words."""
    return _meaning(clause[-WINDOW:]) | (_meaning(clause[-LIMIT_WINDOW:]) & {"limit"})


def _clause_tokens(text: str, words: list[re.Match], tokens: list[str], i: int) -> list[str]:
    """Tokens from the start of the clause containing token i, up to (not including) i."""
    if i == 0:
        return []
    clause_start = 0
    for m in SENTENCE_END_RE.finditer(_strip_markers(text), 0, words[i].start()):
        clause_start = m.end()
    first = next(j for j in range(i + 1) if j == i or words[j].start() >= clause_start)
    return tokens[first:i]


def _boundary_change(para: tuple, src: tuple, a: int, b: int) -> bool:
    """True if a meaning word just before the run (para token a, source token b) changed.

    A word near the run on one side must have a counterpart anywhere earlier in
    the same clause on the other side, so "has jurisdiction only where ... if
    this state" keeps its "only".
    """
    para_clause = _clause_tokens(*para, a)
    src_clause = _clause_tokens(*src, b)
    dropped = _near_run(src_clause) - _meaning(para_clause)
    added = _near_run(para_clause) - _meaning(src_clause)
    return bool(dropped or added)


def _cites_in(text: str) -> list[str]:
    found = []
    for pattern in CITATION_PATTERNS:
        found.extend(m.group(0) for m in pattern.finditer(text))
    return found


def _ends_clause(text: str, pos: int) -> bool:
    """True if the next non-space character after `pos` ends a clause (or the text)."""
    at = NEXT_CHAR_RE.match(text, pos).start(1)
    # Match in place, not on the lone character: a period ends a clause only
    # before a space or the end of the text, so the period in "25.20.060" does not.
    return at >= len(text) or bool(CLAUSE_END_RE.match(text, at))


def _appended_end(paragraph: str, end: int) -> int | None:
    """End of 1-MAX_TAIL words added after `end`, up to the draft's punctuation; else None."""
    stop = CLAUSE_END_RE.search(paragraph, end)
    stop = stop.start() if stop else len(paragraph)
    tail = paragraph[end:stop]
    # A trailing citation ("under AS 25.24.150") is attribution, not an alteration.
    if any(p.search(tail) for p in CITATION_PATTERNS):
        return None
    return stop if 1 <= len(WORD_RE.findall(tail)) <= MAX_TAIL else None


def _changed_reference(paragraph: str, para_words: list[re.Match], source: str,
                       source_words: list[re.Match], run: dict, start: int) -> int | None:
    """If the run stops inside a citation and the draft cites a different one, return the end of the draft's citation.

    Tokenizing ignores punctuation, so a run can stop partway through
    "AS 25.20.060" when the draft says "AS 25.24.150". A new sentence in the
    draft before the citation ("... of the child. Under AS 25.24.996, ...")
    is the draft's own sentence, not a changed reference.
    """
    source_end = source_words[run["b_end"] - 1].end()
    draft_end = para_words[run["a_end"] - 1].end()
    source_cite = next((m for p in CITATION_PATTERNS for m in p.finditer(source)
                        if m.start() < source_end < m.end()), None)
    draft_cite = next((m for p in CITATION_PATTERNS for m in p.finditer(paragraph)
                       if m.start() < draft_end < m.end()), None)
    if not source_cite or not draft_cite:
        return None
    a, b = normalize_citation(draft_cite.group(0)), normalize_citation(source_cite.group(0))
    if a.startswith(b) or b.startswith(a):
        return None
    if SENTENCE_END_RE.search(paragraph, start, draft_cite.start()):
        return None
    return draft_cite.end()


def _dropped_exception(paragraph: str, end: int, source: str, source_words: list[re.Match],
                       source_tokens: list[str], b_end: int) -> tuple[int, str] | None:
    """If the draft stops where the source goes on with an exception, return (passage end, dropped text).

    The run ends at source token b_end. An exception word must follow within
    OMISSION_GAP words, in the same sentence. On the draft side, the rest of
    its clause must be short, cite nothing, and not bring the exception back
    in its own words.
    """
    for j in range(b_end, min(b_end + OMISSION_GAP + 1, len(source_tokens))):
        if source_tokens[j] in EXCEPTION_WORDS:
            break
    else:
        return None
    if SENTENCE_END_RE.search(source[source_words[b_end - 1].end():source_words[j].start()]):
        return None

    stop = CLAUSE_END_RE.search(paragraph, end)
    stop = stop.start() if stop else len(paragraph)
    rest = paragraph[end:stop]
    if any(p.search(rest) for p in CITATION_PATTERNS) or len(WORD_RE.findall(rest)) > MAX_TAIL:
        return None
    sentence = SENTENCE_END_RE.search(paragraph, end)
    draft_sentence = paragraph[end:sentence.start() if sentence else len(paragraph)]
    if any(w.group().lower() in EXCEPTION_WORDS for w in WORD_RE.finditer(draft_sentence)):
        return None

    sentence = SENTENCE_END_RE.search(source, source_words[j].start())
    dropped = source[source_words[j].start():sentence.start() if sentence else len(source)]
    dropped_words = dropped.split()
    return stop, " ".join(dropped_words[:OMITTED_MAX_WORDS])


def _runs(para_tokens: list[str], source_tokens: list[str], join_gaps: bool = True) -> list[dict]:
    """Verbatim runs, joined across a small gap where a meaning word changed.

    Each run is {"a", "b", "a_end", "b_end", "rule"}: paragraph tokens a:a_end
    line up with source tokens b:b_end. A run must match at least MIN_RUN
    words in total; "rule" is "gap" if a gap was joined, else "run".
    """
    matcher = SequenceMatcher(None, para_tokens, source_tokens, autojunk=False)
    runs = []
    for block in matcher.get_matching_blocks():
        if not block.size:
            continue
        if runs:
            last = runs[-1]
            gap_para = para_tokens[last["a_end"]:block.a]
            gap_src = source_tokens[last["b_end"]:block.b]
            if (
                join_gaps and last["last_size"] >= MIN_ANCHOR and block.size >= MIN_ANCHOR
                and len(gap_para) <= MAX_GAP and len(gap_src) <= MAX_GAP
                and _meaning(gap_para) != _meaning(gap_src)
            ):
                last.update(a_end=block.a + block.size, b_end=block.b + block.size,
                            matched=last["matched"] + block.size, last_size=block.size, rule="gap")
                continue
        runs.append({"a": block.a, "b": block.b, "a_end": block.a + block.size,
                     "b_end": block.b + block.size, "matched": block.size,
                     "last_size": block.size, "rule": "run"})
    return [r for r in runs if r["matched"] >= MIN_RUN]


def find_unquoted_passages(paragraph: str, sources: dict[str, str], omissions: bool = True,
                           references: bool = True, meaning_rules: bool = True) -> list[dict]:
    """Find passages of `paragraph` copied from any of `sources` ({citation: text}).

    Each result is {"text", "start", "end", "citation", "rule"}, like a quote
    from the quote extractor; "rule" says which rule found it ("run",
    "boundary", "gap", "append", "reference" or "omission"). An omission also carries
    "omitted", the source text the draft dropped. Overlapping passages from
    different sources keep only the longest.
    """
    para_words = _words(paragraph)
    para_tokens = [m.group().lower() for m in para_words]
    para = (paragraph, para_words, para_tokens)
    found = []

    for cite, source in sources.items():
        source_words = _words(source)
        source_tokens = [m.group().lower() for m in source_words]
        src = (source, source_words, source_tokens)
        for run in _runs(para_tokens, source_tokens, join_gaps=meaning_rules):
            rule = run["rule"]
            start = para_words[run["a"]].start()
            end = para_words[run["a_end"] - 1].end()
            # Start at the draft's own words before the run, so the checker sees the change.
            if meaning_rules and run["a"] and _boundary_change(para, src, run["a"], run["b"]):
                start = para_words[max(0, run["a"] - max(WINDOW, LIMIT_WINDOW))].start()
                rule = "boundary"
            if _ends_clause(source, source_words[run["b_end"] - 1].end()):
                appended = _appended_end(paragraph, end)
                if appended:
                    end, rule = appended, "append"
            passage = {"text": paragraph[start:end], "start": start, "end": end,
                       "citation": cite, "rule": rule}
            if references and rule != "append":
                ref_end = _changed_reference(paragraph, para_words, source, source_words, run, start)
                if ref_end:
                    end, rule = ref_end, "reference"
                    passage.update(text=paragraph[start:end], end=end, rule=rule)
            if omissions and rule not in ("append", "reference"):
                dropped = _dropped_exception(paragraph, end, source, source_words,
                                             source_tokens, run["b_end"])
                if dropped:
                    end, omitted = dropped
                    passage.update(text=paragraph[start:end], end=end, rule="omission", omitted=omitted)
            found.append(passage)

    # Keep the longest of any overlapping passages.
    found.sort(key=lambda p: p["end"] - p["start"], reverse=True)
    kept = []
    for p in found:
        if all(p["end"] <= k["start"] or p["start"] >= k["end"] for k in kept):
            kept.append(p)
    return sorted(kept, key=lambda p: p["start"])


def extract_passages(
    docx_path: str,
    corpus: dict[str, str],
    doc_id: str | None = None,
    search_corpus: bool = True,
    omissions: bool = False,
    references: bool = False,
    meaning_rules: bool = False,
) -> list[dict]:
    """Every passage to fidelity-check in a .docx: quoted ones, then unquoted ones.

    Quoted passages come from extract_quotes. Unquoted passages are searched
    for against the authorities cited in the same paragraph and the one
    before it, skipping anything that overlaps a quote. Each result has the
    extract_quotes fields plus "quoted": True/False.

    The rules that look for natural misquotes (`meaning_rules`: boundary and
    gap; `omissions`; `references`) are OFF by default. They flag changes that
    the benchmark does not count as planted alterations, and the document risk
    score, which calls this function, turned from 1 to 11 false alarms on clean
    documents when they were on. scripts/evaluate_quotes.py turns them on.

    If a paragraph or the one before cites an authority with no corpus text
    (a fabricated citation), the real source is unknown, so with
    `search_corpus` the corpus is searched for the sources the paragraph
    copies from.
    """
    from docx import Document

    quotes = extract_quotes(docx_path, doc_id)
    results = [dict(q, quoted=True) for q in quotes]

    paragraphs = [p.text for p in Document(docx_path).paragraphs]
    for idx, text in enumerate(paragraphs):
        nearby = _cites_in(text) + (_cites_in(paragraphs[idx - 1]) if idx else [])
        sources = {}
        for cite in nearby:
            source = get_source_text(cite, corpus)
            # One entry per distinct source, keeping the first spelling seen.
            if source and source not in sources.values():
                sources[cite] = source
        # Blank spacer paragraphs (around lists) must not hide the citation above.
        before = next((paragraphs[i] for i in range(idx - 1, -1, -1) if paragraphs[i].strip()), "")
        if search_corpus and any(not get_source_text(c, corpus) for c in _cites_in(text) + _cites_in(before)):
            for cite in get_index(corpus).search_paragraph(text):
                if corpus[cite] not in sources.values():
                    sources[cite] = corpus[cite]

        quoted_spans = [(q["start"], q["end"]) for q in quotes if q["paragraph_index"] == idx]
        for p in find_unquoted_passages(text, sources, omissions=omissions, references=references,
                                      meaning_rules=meaning_rules):
            if any(p["start"] < e and p["end"] > s for s, e in quoted_spans):
                continue
            results.append(dict(p, doc_id=doc_id, paragraph_index=idx, quoted=False))
    return results
