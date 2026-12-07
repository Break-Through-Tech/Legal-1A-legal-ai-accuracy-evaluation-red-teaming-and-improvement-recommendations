"""Evaluate quote fidelity against answer-key.json.

Extracts quoted and unquoted passages of law from each document, checks
each against its source text, and scores the FAITHFUL/ALTERED predictions against the answer key's quotes.
The answer key is used only to pair extracted quotes with key entries and to
score; predictions use only the document text and the corpus.

Scoring follows DATA_DICTIONARY §9.3:
  - planted score (primary): the planted altered quotes against the faithful ones
  - natural misquotes: reported separately as a hit rate, never merged in
  - passages not in the key: reported separately, never scored as negatives

Natural misquotes are split into a development set and a held-out set by
source, so rows repeating the same edit stay on one side. The meaning-word
rules in unquoted_passages.py were built looking only at the development rows.

Writes every scored quote to data/quote-fidelity-results.json for the
threshold analysis.

    python scripts/evaluate_quotes.py                # quoted + unquoted passages
    python scripts/evaluate_quotes.py --quoted-only  # quote-mark passages only
    python scripts/evaluate_quotes.py --single-citation  # attribute each quote to one citation only
    python scripts/evaluate_quotes.py --no-corpus-search # no corpus-wide source search
    python scripts/evaluate_quotes.py --exact-pairing    # pair altered quotes by containment only
    python scripts/evaluate_quotes.py --no-omissions     # do not flag a dropped exception
    python scripts/evaluate_quotes.py --simple           # quoted + appended words only (no meaning-word, omission or reference rules)
    python scripts/evaluate_quotes.py --no-references    # do not flag a changed cross-reference
    python scripts/evaluate_quotes.py --min-severity medium  # drop wording-only and function-word flags
"""

import argparse
import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from citation_extractor.extractor import normalize_citation
from citation_extractor.quote_extractor import extract_quotes
from citation_extractor.quote_diff import SEVERITIES, flagged, grade
from citation_extractor.quote_fidelity import check_quote, omission_result
from citation_extractor.source_search import check_quote_candidates
from citation_extractor.source_lookup import clean_whitespace, get_source_text, load_corpus
from citation_extractor.unquoted_passages import extract_passages

ANSWER_KEY_PATH = ROOT / "data" / "benchmark" / "answer-key.json"
DOCUMENTS_DIR = ROOT / "data" / "benchmark" / "documents"
RESULTS_PATH = ROOT / "data" / "quote-fidelity-results.json"

# Natural misquotes held out from rule development, by source_cite (12 of 40):
# a replaced phrase, a dropped "only", and dropped or changed quantifiers.
HELDOUT_SOURCES = {
    "AS 25.24.170", "AS 25.24.170(a)", "Civil Rule 90.7(a)",
    "Civil Rule 26.1(b)", "Civil Rule 65(e)", "AS 25.24.310",
}


def safe_divide(a, b):
    return a / b if b else 0.0


def same_cite(a, b):
    return bool(a and b) and normalize_citation(a) == normalize_citation(b)


# An extracted passage that shares this many words in a row, and at least this
# share of the key's altered text, is the same passage even if the edges differ.
MIN_OVERLAP_WORDS = 6
MIN_OVERLAP_SHARE = 0.5


def _word_tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def find_by_overlap(key_quote, extracted, used_indexes):
    """Pair by the longest run of shared words, for passages whose edges differ from the key's.

    Containment pairing fails when the key's altered text starts a little
    earlier or later than the extracted passage, or differs in punctuation or
    list markers. Only used when containment finds nothing.
    """
    altered = _word_tokens(key_quote["altered_text"])
    best, best_size = None, 0
    for i, item in enumerate(extracted):
        if i in used_indexes:
            continue
        words = _word_tokens(item["text"])
        block = SequenceMatcher(None, altered, words, autojunk=False).find_longest_match(
            0, len(altered), 0, len(words))
        if block.size > best_size:
            best, best_size = (i, item), block.size
    if best and best_size >= MIN_OVERLAP_WORDS and best_size >= MIN_OVERLAP_SHARE * len(altered):
        return best
    return None


def find_altered(key_quote, extracted, used_indexes, overlap=True):
    """Pair an altered key quote with the extracted quote containing its altered text."""
    altered = clean_whitespace(key_quote["altered_text"])
    # Prefer a quote containing all of the altered text; only then accept a
    # quote that is part of it, so a short phrase elsewhere does not steal the match.
    for contains in (lambda text: altered in text, lambda text: text in altered):
        for i, item in enumerate(extracted):
            if i not in used_indexes and contains(clean_whitespace(item["text"])):
                return i, item
    return find_by_overlap(key_quote, extracted, used_indexes) if overlap else None


def find_faithful(key_quote, extracted, used_indexes):
    """Pair a faithful key quote with the first unused extracted quote citing the same source.

    A quote may list several candidate citations; any of them can match.
    """
    for i, item in enumerate(extracted):
        cites = item.get("candidates") or [item["citation"]]
        if i not in used_indexes and any(same_cite(c, key_quote["source_cite"]) for c in cites):
            return i, item
    return None


def predict(item, corpus, candidates=True, corpus_search=True):
    """Judge one extracted passage.

    Quoted passages are checked against their best nearby citation, then the
    whole corpus. Unquoted passages already name the source they were copied
    from, so they are checked against that one only.
    """
    cite = item["citation"]
    if item["quoted"]:
        cites = item["candidates"] if candidates and item.get("candidates") else ([cite] if cite else [])
        result = check_quote_candidates(item["text"], cites, corpus, fallback=corpus_search)
    elif item.get("omitted"):
        result = dict(omission_result(item["omitted"]), citation=cite)
    else:
        source = get_source_text(cite, corpus) if cite else None
        result = dict(check_quote(item["text"], source), citation=cite)
    return grade(item["text"], result)


def report(title, rows):
    """Print metrics with ALTERED as the positive class."""
    tp = sum(r["true"] == 1 and r["pred"] == 1 for r in rows)
    fp = sum(r["true"] == 0 and r["pred"] == 1 for r in rows)
    fn = sum(r["true"] == 1 and r["pred"] == 0 for r in rows)
    tn = sum(r["true"] == 0 and r["pred"] == 0 for r in rows)
    precision = safe_divide(tp, tp + fp)
    recall = safe_divide(tp, tp + fn)
    f1 = safe_divide(2 * precision * recall, precision + recall)

    print(f"\n{title}")
    print("=" * 45)
    print(f"Quotes evaluated:      {len(rows)}")
    print(f"Accuracy:              {safe_divide(tp + tn, len(rows)):.2%}")
    print(f"Altered precision:     {precision:.2%}")
    print(f"Altered recall:        {recall:.2%}")
    print(f"Altered F1:            {f1:.2%}")
    print(f"TP: {tp} | FP: {fp} | FN: {fn} | TN: {tn}")


def at_least(row, threshold):
    """True if the row was flagged and its worst difference is at least `threshold`."""
    return bool(row.get("flagged_any")) and SEVERITIES.index(row["severity"]) >= SEVERITIES.index(threshold)


def print_severity_table(rows, natural, extras):
    """Scores if only flags at or above each severity count. Independent of --min-severity."""
    print("\nBY SEVERITY (flag a passage only if its worst difference is at least ...)")
    print("=" * 45)
    print(f"{'at least':<11} {'planted P':>9} {'R':>7} {'F1':>7}   {'TP':>3} {'FP':>3} {'FN':>3}"
          f"   {'natural dev':>11} {'held-out':>9}   {'extras':>6}")
    for threshold in SEVERITIES:
        tp = sum(r["true"] == 1 and at_least(r, threshold) for r in rows)
        fp = sum(r["true"] == 0 and at_least(r, threshold) for r in rows)
        fn = sum(r["true"] == 1 and not at_least(r, threshold) for r in rows)
        precision, recall = safe_divide(tp, tp + fp), safe_divide(tp, tp + fn)
        f1 = safe_divide(2 * precision * recall, precision + recall)
        dev = [r for r in natural if not r["heldout"]]
        held = [r for r in natural if r["heldout"]]
        print(f"{threshold:<11} {precision:>9.1%} {recall:>7.1%} {f1:>7.1%}   {tp:>3} {fp:>3} {fn:>3}"
              f"   {sum(at_least(r, threshold) for r in dev):>5}/{len(dev):<5} "
              f"{sum(at_least(r, threshold) for r in held):>4}/{len(held):<4}"
              f"   {sum(at_least(e, threshold) for e in extras):>6}")


def main():
    with ANSWER_KEY_PATH.open("r", encoding="utf-8") as f:
        answer_key = json.load(f)
    parser = argparse.ArgumentParser()
    parser.add_argument("--quoted-only", action="store_true", help="skip unquoted passages")
    parser.add_argument("--min-severity", choices=("any",) + SEVERITIES[1:], default="any",
                        help="flag a passage only if its worst difference is at least this severe "
                             "(any = every flag, the default)")
    parser.add_argument("--simple", action="store_true",
                        help="only quoted passages and words appended to copied text: no meaning-word "
                             "(boundary, gap), omission or reference rules")
    parser.add_argument("--no-references", action="store_true",
                        help="do not flag a copied passage whose citation differs from the source's")
    parser.add_argument("--no-omissions", action="store_true",
                        help="do not flag a copied passage that stops where its source goes on with an exception")
    parser.add_argument("--exact-pairing", action="store_true",
                        help="pair altered quotes by containment only, not by word overlap")
    parser.add_argument("--single-citation", action="store_true",
                        help="attribute each quote to the closest citation before it only")
    parser.add_argument("--no-corpus-search", action="store_true",
                        help="do not search the whole corpus when the cited source cannot judge a quote")
    args = parser.parse_args()
    corpus = load_corpus()

    rows = []       # one per answer-key quote
    extras = []     # extracted quotes that match no answer-key quote

    for document in answer_key:
        doc_id = document["doc_id"]
        key_quotes = document.get("quotes", [])
        path = str(DOCUMENTS_DIR / f"{doc_id}.docx")
        if args.quoted_only:
            extracted = [dict(q, quoted=True) for q in extract_quotes(path, doc_id)]
        else:
            extracted = extract_passages(path, corpus, doc_id, search_corpus=not args.no_corpus_search,
                                       omissions=not (args.no_omissions or args.simple),
                                       references=not (args.no_references or args.simple),
                                       meaning_rules=not args.simple)
        if args.single_citation:
            for item in extracted:
                item["candidates"] = [item["citation"]] if item["citation"] else []
        used_indexes = set()

        # Altered first: they can be paired by text, which is unambiguous.
        # Faithful quotes are then paired by citation from what is left.
        ordered = sorted(key_quotes, key=lambda q: q["quote_status"] != "altered")
        for key_quote in ordered:
            is_altered = key_quote["quote_status"] == "altered"
            if is_altered:
                match = find_altered(key_quote, extracted, used_indexes, overlap=not args.exact_pairing)
            else:
                match = find_faithful(key_quote, extracted, used_indexes)

            row = {
                "doc_id": doc_id,
                "source_cite": key_quote["source_cite"],
                "true": int(is_altered),
                # True for planted alterations, False for natural misquotes, None if faithful.
                "planted": key_quote.get("planted") if is_altered else None,
                "heldout": key_quote["source_cite"] in HELDOUT_SOURCES,
                "extracted": match is not None,
            }
            if match is None:
                row.update(text=None, citation=None, quoted=None, rule=None,
                           tier="not_extracted", score=None, pred=0)
            else:
                index, item = match
                used_indexes.add(index)
                result = predict(item, corpus, not args.single_citation, not args.no_corpus_search)
                row.update(
                    text=item["text"],
                    citation=result.get("citation") or item["citation"],
                    attribution=result.get("attribution"),
                    quoted=item["quoted"],
                    rule=item.get("rule"),
                    tier=result["tier"],
                    score=result["score"],
                    # Not flagged unless the checker says altered.
                    pred=int(flagged(result, args.min_severity)),
                    flagged_any=result["faithful"] is False,
                    severity=result.get("severity"),
                    diffs=result.get("diffs"),
                )
            rows.append(row)

        for i, item in enumerate(extracted):
            if i in used_indexes:
                continue
            result = predict(item, corpus, not args.single_citation, not args.no_corpus_search)
            extras.append({
                "doc_id": doc_id,
                "text": item["text"],
                "citation": result.get("citation") or item["citation"],
                "quoted": item["quoted"],
                "rule": item.get("rule"),
                "tier": result["tier"],
                "score": result["score"],
                "flagged": flagged(result, args.min_severity),
                "flagged_any": result["faithful"] is False,
                "severity": result.get("severity"),
                "diffs": result.get("diffs"),
            })

    # Natural misquotes are scored on their own, not in the planted score.
    natural = [r for r in rows if r["planted"] is False]
    rows = [r for r in rows if r["planted"] is not False]
    found = [r for r in rows if r["extracted"]]
    missing = [r for r in rows if not r["extracted"]]

    print("\nQUOTE EXTRACTION (planted + faithful)")
    print("=" * 45)
    for label, value in ((1, "altered"), (0, "faithful")):
        subset = [r for r in rows if r["true"] == label]
        n_found = sum(r["extracted"] for r in subset)
        n_unquoted = sum(r["quoted"] is False for r in subset)
        print(f"{value:<9} found {n_found}/{len(subset)} ({safe_divide(n_found, len(subset)):.0%})"
              f"  of which unquoted: {n_unquoted}")

    report("PLANTED SCORE: FIDELITY CHECKER (extracted quotes only)", found)
    report("PLANTED SCORE: END TO END (missed quotes count as not flagged)", rows)

    print("\nNATURAL MISQUOTES (separate metric, not in the planted score)")
    print("=" * 45)
    for name, heldout in (("development", False), ("held-out", True)):
        subset = [r for r in natural if r["heldout"] == heldout]
        caught = sum(r["pred"] for r in subset)
        n_found = sum(r["extracted"] for r in subset)
        print(f"{name:<12} caught {caught}/{len(subset)} ({safe_divide(caught, len(subset)):.0%})"
              f"  extracted: {n_found}")

    print_severity_table(rows, natural, extras)

    print("\nBY MATCH TIER (extracted quotes)")
    print("=" * 45)
    for tier in ("exact", "normalized", "fuzzy", "unrelated", "no_source"):
        subset = [r for r in found if r["tier"] == tier]
        n_altered = sum(r["true"] for r in subset)
        print(f"{tier:<11} n={len(subset):<4} altered: {n_altered:<3} faithful: {len(subset) - n_altered}")

    flagged_extras = [e for e in extras if e["flagged"]]
    print(f"\nExtracted passages not in answer key: {len(extras)}  (flagged altered: {len(flagged_extras)})")
    print("Not scored (§9.3): a flag here is neither a hit nor a false alarm until checked by hand.")
    by_rule = {}
    for e in flagged_extras:
        rule = "quoted" if e["quoted"] else str(e["rule"])
        by_rule[rule] = by_rule.get(rule, 0) + 1
    print("Flagged, by rule: " + ", ".join(f"{k}: {v}" for k, v in sorted(by_rule.items())))
    # Worst first: high-severity flags are the ones to read.
    ranked = sorted(flagged_extras, key=lambda e: -SEVERITIES.index(e["severity"]))
    for e in ranked[:20]:
        kind = "quoted" if e["quoted"] else e["rule"]
        d = max(e["diffs"], key=lambda d: SEVERITIES.index(d["severity"]))
        reason = f'{d["kind"]} "{d["quote"] or d["source"]}"'[:60]
        print(f"- {e['doc_id']} [{e['citation']}] {e['severity']} {kind}: {reason} | {e['text'][:50]}")

    if missing:
        print("\nMissed answer-key quotes (first 20):")
        for r in missing[:20]:
            status = "altered" if r["true"] else "faithful"
            print(f"- {r['doc_id']}: {r['source_cite']} ({status})")

    with RESULTS_PATH.open("w", encoding="utf-8") as f:
        json.dump({"quotes": rows, "natural": natural, "extras": extras}, f, indent=2, ensure_ascii=False)
    print(f"\nWrote {RESULTS_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
