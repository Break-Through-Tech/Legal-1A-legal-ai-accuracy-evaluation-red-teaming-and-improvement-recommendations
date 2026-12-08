"""Corpus-wide source search, for quotes whose cited source cannot judge them.

The fidelity checker compares a quote to the source it cites. That fails when
the cited authority has no text in the corpus (a fabricated citation hides the
real source) or when the quote belongs to another nearby citation. This module
adds two things:

  - check_quote_candidates: try each nearby citation, best match wins
  - CorpusIndex: a word-trigram index over every statute and rule, so a quote
    (or a paragraph) can be traced to the source it was really copied from

Trigram search only proposes sources. The fidelity checker still decides
whether the quote is faithful to the source it found.
"""

from __future__ import annotations

from collections import Counter, defaultdict

from .quote_fidelity import check_quote, normalize_text
from .source_lookup import get_source_text

# A quote needs at least this many word trigrams to be searched at all.
MIN_TRIGRAMS = 4

# Share of a quote's trigrams that must appear in a source to propose it.
MIN_COVERAGE = 0.7

# Shared trigrams that mark a paragraph as copying from a source: a verbatim
# run of MIN_RUN (8) words gives 6 trigrams.
MIN_PARAGRAPH_HITS = 6


def _trigrams(text: str) -> set[str]:
    tokens = normalize_text(text).split()
    return {" ".join(tokens[i:i + 3]) for i in range(len(tokens) - 2)}


class CorpusIndex:
    """Inverted index {word trigram: {corpus citation}} over the source texts."""

    def __init__(self, corpus: dict[str, str]):
        self.corpus = corpus
        self.postings: dict[str, set[str]] = defaultdict(set)
        for cite, text in corpus.items():
            for gram in _trigrams(text):
                self.postings[gram].add(cite)

    @staticmethod
    def _best(hits: Counter, top: int) -> list[tuple[str, int]]:
        """Highest hit counts first; ties by citation, so results do not depend on set order."""
        return sorted(hits.items(), key=lambda item: (-item[1], item[0]))[:top]

    def _hits(self, text: str) -> tuple[Counter, int]:
        grams = _trigrams(text)
        hits: Counter = Counter()
        for gram in grams:
            for cite in self.postings.get(gram, ()):
                hits[cite] += 1
        return hits, len(grams)

    def search_quote(self, quote: str, top: int = 3) -> list[tuple[str, float]]:
        """Sources containing at least MIN_COVERAGE of the quote's trigrams, best first."""
        hits, total = self._hits(quote)
        if total < MIN_TRIGRAMS:
            return []
        return [(c, n / total) for c, n in self._best(hits, top) if n / total >= MIN_COVERAGE]

    def search_paragraph(self, paragraph: str, top: int = 3) -> list[str]:
        """Sources sharing a verbatim-length stretch of words with the paragraph."""
        hits, _ = self._hits(paragraph)
        return [c for c, n in self._best(hits, top) if n >= MIN_PARAGRAPH_HITS]


_INDEXES: dict[int, tuple[dict, CorpusIndex]] = {}


def get_index(corpus: dict[str, str]) -> CorpusIndex:
    """One index per corpus dict, built on first use."""
    cached = _INDEXES.get(id(corpus))
    if cached is None or cached[0] is not corpus:
        cached = (corpus, CorpusIndex(corpus))
        _INDEXES[id(corpus)] = cached
    return cached[1]


def check_quote_candidates(
    quote: str,
    candidates: list[str],
    corpus: dict[str, str],
    fallback: bool = True,
) -> dict:
    """check_quote against the best of several nearby citations.

    Candidates are tried in order. An exact or normalized match settles it.
    Otherwise the closest fuzzy match wins. If no candidate gives either (the
    cited authority has no text, or the quote is unrelated to it), and
    `fallback` is on, search the whole corpus for the source the quote was
    copied from.

    Returns check_quote's dict plus:
        "citation":    the citation whose text was used (None if none)
        "attribution": "cited" (first candidate), "nearby" (another candidate)
                       or "corpus_search" (found by the fallback)
    """
    best = None       # best fuzzy result
    unrelated = None  # first result with tier "unrelated"
    for i, cite in enumerate(candidates):
        source = get_source_text(cite, corpus)
        if not source:
            continue
        result = dict(check_quote(quote, source), citation=cite,
                      attribution="cited" if i == 0 else "nearby")
        if result["tier"] in ("exact", "normalized"):
            return result
        if result["tier"] == "fuzzy":
            if best is None or result["score"] > best["score"]:
                best = result
        elif unrelated is None:
            unrelated = result
    if best:
        return best

    if fallback:
        for cite, _coverage in get_index(corpus).search_quote(quote):
            result = check_quote(quote, corpus[cite])
            if result["tier"] in ("exact", "normalized", "fuzzy"):
                return dict(result, citation=cite, attribution="corpus_search")

    if unrelated:
        return unrelated
    return dict(check_quote(quote, None), citation=None, attribution=None)
