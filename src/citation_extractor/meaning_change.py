"""Does an edit to copied law change what the law says?

Text copied from the law without quotation marks is often reworded harmlessly
("the" for "a", "must" for "shall", list markers dropped). A few kinds of edit
change the rule itself, and those are worth a red flag even without quotation
marks:

  * negation added or dropped     "may not modify"  -> "may modify"
  * duty swapped with permission  "shall consider"  -> "may consider"
  * an absolute term added        "... under all circumstances", "always"
  * "only" added or dropped       "only if"         -> "if"
  * a number changed              "30 days"         -> "10 days"

A dropped negation is ignored when a negative word sits just outside the
copied text, because the writer moved it ("expressly prohibits a determination
of ..." for "a determination ... may not be made").

The rules were written from what changes legal meaning, then checked on the
benchmark (reports/site-accuracy-report.md). The benchmark's planted edits to
unquoted text are all one kind (an appended "under all circumstances"), so it
tests only the absolute-term rule; natural misquotes and clean documents are
the check on the rest.
"""

from __future__ import annotations

import re

_WORD = re.compile(r"[^\W_]+(?:[-'][^\W_]+)*")
_MARKER = re.compile(r"\(\w{1,4}\)")          # (a), (4), (iv)
_CITE_NUMBER = re.compile(r"\d+(?:\.\d+)+")   # 25.24.150, 90.3

# "nor" / "neither" are left out: dropping one from a list is usually grammar.
NEGATION = frozenset({"not", "no", "never", "without", "unless", "except"})
# Words that carry a negation the writer moved outside the copied text.
NEGATIVE_CONTEXT = NEGATION | frozenset({
    "nor", "neither", "cannot", "prohibit", "prohibits", "prohibited", "bar", "bars", "barred",
    "forbid", "forbids", "forbidden", "preclude", "precludes", "precluded",
})
DUTY = frozenset({"shall", "must"})
PERMISSION = frozenset({"may", "can"})
ABSOLUTE = frozenset({"all", "always", "never", "regardless", "only"})
CONTEXT_WORDS = 6


def _words(text: str) -> list[str]:
    text = _CITE_NUMBER.sub(" ", _MARKER.sub(" ", text))
    return [w.lower() for w in _WORD.findall(text)]


def meaning_change(diff: list[dict], before: str = "", after: str = "") -> str | None:
    """A short reason if the edit in `diff` changes what the law says, else None.

    `diff` is check.word_diff(draft, source). `before` and `after` are the
    document text just outside the copied passage.
    """
    added = _words(" ".join(o["text"] for o in diff if o["op"] == "added"))
    missing = _words(" ".join(o["text"] for o in diff if o["op"] == "missing"))
    a, m = set(added), set(missing)

    negation = sorted((a ^ m) & NEGATION)
    if negation:
        word = negation[0]
        context = set(_words(before)[-CONTEXT_WORDS:] + _words(after)[:CONTEXT_WORDS])
        if word in a or not (context & NEGATIVE_CONTEXT):
            return f"{'adds' if word in a else 'leaves out'} “{word}”"

    for was, now in ((m & DUTY, a & PERMISSION), (m & PERMISSION, a & DUTY)):
        if was and now:
            return f"changes “{sorted(was)[0]}” to “{sorted(now)[0]}”"

    if (a - m) & ABSOLUTE:
        return f"adds “{sorted((a - m) & ABSOLUTE)[0]}”"
    if "only" in m - a:
        return "leaves out “only”"

    numbers_added = {w for w in added if w.isdigit()}
    numbers_missing = {w for w in missing if w.isdigit()}
    if numbers_added != numbers_missing:
        return "changes a number"
    return None
