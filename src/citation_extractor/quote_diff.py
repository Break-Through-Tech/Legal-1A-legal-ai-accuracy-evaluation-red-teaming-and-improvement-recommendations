"""Word-level differences between a flagged passage and its source, with severity.

check_quote says a passage is altered; this module says HOW, so flags can be
ranked, explained and filtered. Each difference gets one severity:

    high         touches a word that changes what the law says: a limit
                 (only, unless, except), a negation, "may", a quantifier
                 (any, all, each, every, either), or a number
    medium       other words added, left out or changed ("and" and "or" too)
    low          only articles, prepositions and other function words
    immaterial   wording only: shall/must/will, is/are, a/an, singular or
                 plural, "ten" for "10"

A passage takes the severity of its worst difference. A flagged passage whose
differences are all immaterial is "immaterial": a wording-only change, which
the benchmark does not count as a misquote.

Words that start or end the source window but are not in the passage are not
differences: a passage may begin or end mid-sentence. Words an ellipsis or
bracket skips are not differences either.
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher

from .quote_fidelity import _segments
from .unquoted_passages import EXCEPTION_WORDS, MEANING_CLASSES

SEVERITIES = ("immaterial", "low", "medium", "high")

# Custody and support qualifiers: "sole" for "primary" changes who decides.
# Added by hand from family-law usage, not derived from the benchmark data.
QUALIFIER_WORDS = {"sole", "primary", "joint", "shared", "exclusive"}

# Words whose presence in a difference makes it high severity.
HIGH_WORDS = set(MEANING_CLASSES) | set(EXCEPTION_WORDS) | QUALIFIER_WORDS

# Words that mean the same thing for the law, so swapping them is wording only.
EQUIVALENT = [
    {"shall", "must", "will"},
    {"is", "are", "was", "were", "be", "been", "being"},
    {"a", "an"},
    {"has", "have", "had"},
    {"does", "do"},
]

LOW_WORDS = {
    "the", "a", "an", "of", "to", "in", "for", "by", "on", "at", "as", "that", "which",
    "this", "these", "those", "its", "their", "his", "her", "with", "it", "from", "into",
}

NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    "hundred": 100,
}
DIGITS_RE = re.compile(r"\d")


def _number(token: str) -> int | None:
    if token in NUMBER_WORDS:
        return NUMBER_WORDS[token]
    return int(token) if token.isdigit() else None


def _is_number(token: str) -> bool:
    return token in NUMBER_WORDS or bool(DIGITS_RE.search(token))


def _stem(token: str) -> str:
    """Crude singular form: children -> child, parties -> party, orders -> order."""
    if token.endswith("ren") and len(token) > 5:
        return token[:-3]
    if token.endswith("ies") and len(token) > 4:
        return token[:-3] + "y"
    if token.endswith("es") and len(token) > 4:
        return token[:-2]
    if token.endswith("s") and len(token) > 3 and not token.endswith("ss"):
        return token[:-1]
    return token


def same_meaning(a: str, b: str) -> bool:
    """True if two single words differ in wording only."""
    if a == b:
        return True
    if any(a in group and b in group for group in EQUIVALENT):
        return True
    na, nb = _number(a), _number(b)
    if na is not None and nb is not None:
        return na == nb
    return _stem(a) == _stem(b) or _stem(a) in (b, b + "e") or _stem(b) in (a, a + "e")


def _severity(quote_words: list[str], source_words: list[str]) -> str:
    if len(quote_words) == len(source_words) and all(
        same_meaning(a, b) for a, b in zip(quote_words, source_words)
    ):
        return "immaterial"
    words = quote_words + source_words
    if any(w in HIGH_WORDS or _is_number(w) for w in words):
        return "high"
    if all(w in LOW_WORDS for w in words):
        return "low"
    return "medium"


def diff_quote(quote: str, closest: str) -> list[dict]:
    """Differences between a quote and the stretch of source it was compared to.

    `closest` is the normalized source stretch from check_quote, ideally
    widened to whole words (its "window"). Each result:
        {"kind": "added" | "omitted" | "changed",
         "quote": words the passage has, "source": words the source has,
         "severity": one of SEVERITIES}
    """
    segments = _segments(quote)
    quote_tokens = " ".join(segments).split()
    source_tokens = closest.split()
    matcher = SequenceMatcher(None, quote_tokens, source_tokens, autojunk=False)

    diffs = []
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == "equal":
            continue
        q, s = quote_tokens[i1:i2], source_tokens[j1:j2]
        if op == "insert" and (len(segments) > 1 or i1 == 0 or i1 == len(quote_tokens)):
            continue  # source words the passage skips at an edge or inside an ellipsis
        kind = {"delete": "added", "insert": "omitted", "replace": "changed"}[op]
        diffs.append({"kind": kind, "quote": " ".join(q), "source": " ".join(s),
                      "severity": _severity(q, s)})
    return diffs


def worst(diffs: list[dict]) -> str:
    """Severity of a passage: its worst difference, or "immaterial" if there are none."""
    ranks = [SEVERITIES.index(d["severity"]) for d in diffs]
    return SEVERITIES[max(ranks)] if ranks else "immaterial"


def grade(quote: str, result: dict) -> dict:
    """Add "diffs" and "severity" to a check_quote or omission result that flagged the passage."""
    if result.get("faithful") is not False:
        return result
    if result["tier"] == "omission":
        diffs = [{"kind": "omitted", "quote": "", "source": result["closest"], "severity": "high"}]
    else:
        diffs = diff_quote(quote, result.get("window") or result["closest"] or "")
    return dict(result, diffs=diffs, severity=worst(diffs))


def flagged(result: dict, min_severity: str = "any") -> bool:
    """True if the result flags the passage at or above `min_severity` ("any" keeps every flag)."""
    if result.get("faithful") is not False:
        return False
    if min_severity == "any":
        return True
    return SEVERITIES.index(result.get("severity", "high")) >= SEVERITIES.index(min_severity)
