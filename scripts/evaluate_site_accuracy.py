"""Score what the website shows against the final answer key.

Runs check_document (the website's checker) on all 200 benchmark documents and
scores its findings the way DATA_DICTIONARY §9 describes:

  * Existence: one target per authority per document (dedupe on `norm`),
    AS 11.56.807 / 11.56.810 excluded. A target counts as flagged when the site
    marks it a problem (Not found or Wrong citation number).
  * Quotes: planted alterations are the positives, faithful rows the negatives,
    natural misquotes reported apart. Passages are paired with key rows by the
    same rules as scripts/evaluate_quotes.py. "Flagged" means a red problem
    (Quote doesn't match); amber "Worded differently" is reported separately.
  * Documents: does each corrupt document get flagged *because of a planted
    error*, not just for anything; and how many clean documents get a red flag.

Flags on things the key doesn't label are listed, never scored.

    python scripts/evaluate_site_accuracy.py            # prints, writes reports/site-accuracy-report.md
"""

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

import json  # noqa: E402

from citation_extractor import check_document, load_checker  # noqa: E402
from evaluate_quotes import find_altered, find_faithful  # noqa: E402

BENCHMARK = ROOT / "data" / "benchmark"
REPORT = ROOT / "reports" / "site-accuracy-report.md"
EXCLUDED = {"AS 11.56.807", "AS 11.56.810"}  # real law outside the corpus (§3.2)
PROBLEM_CITATION = {"not_found", "wrong_number"}
RED_QUOTE = {"quote_changed", "meaning_changed"}  # red: "Quote doesn't match" / "Changes what the law says"
REPORTER = re.compile(r"\b\d+\s+P\.[23]d\s+\d+")


def finding_norm(f: dict) -> str | None:
    """The answer key's `norm` form of a citation finding."""
    if f["kind"] == "case":
        m = REPORTER.search(f.get("reporter") or f.get("citation") or "")
        return re.sub(r"\s+", " ", m.group(0)) if m else None
    cite = f.get("citation") or ""
    return re.sub(r"\s*\(.*$", "", cite).strip() or None


def prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def pct(x: float) -> str:
    return f"{x:.1%}"


def main() -> int:
    key = json.loads((BENCHMARK / "answer-key.json").read_text(encoding="utf-8"))
    checker = load_checker()

    cite_rows = []                     # one per scored authority target
    unlabeled_cite_flags = []          # site problem on an authority the key doesn't list
    quote_rows = []                    # one per key quote row
    unlabeled_quote_flags = []
    docs = []

    for n, doc in enumerate(key, 1):
        doc_id = doc["doc_id"]
        report = check_document((BENCHMARK / "documents" / f"{doc_id}.docx").read_bytes(),
                                filename="x.docx", checker=checker)
        findings = report["findings"]

        # ---- existence ----
        site = defaultdict(list)
        for f in findings:
            if f["kind"] in ("statute", "rule", "case"):
                norm = finding_norm(f)
                if norm:
                    site[norm].append(f)

        targets = {}
        for c in doc["citations"]:
            if c["norm"] in EXCLUDED:
                continue
            t = targets.setdefault(c["norm"], {"exists": c["exists"], "injected": False, "replaced": None})
            if c["injected"]:
                t["injected"], t["replaced"] = c["injected"], c.get("replaced_real")

        for norm, t in targets.items():
            fs = site.get(norm, [])
            statuses = {f["status"] for f in fs}
            flagged = bool(statuses & PROBLEM_CITATION)
            correct_offered = None
            if t["injected"] == "wrong_reporter":
                real = REPORTER.search(t["replaced"] or "")
                offers = [c for f in fs if f["status"] == "wrong_number" for c in (f.get("correct") or [])]
                correct_offered = bool(real and any(real.group(0) in json.dumps(o) for o in offers))
            cite_rows.append({
                "doc_id": doc_id, "norm": norm, "fabricated": not t["exists"], "injected": t["injected"],
                "found": bool(fs), "flagged": flagged, "statuses": sorted(statuses),
                "correct_offered": correct_offered,
            })
        for norm, fs in site.items():
            if norm not in targets and norm not in EXCLUDED and any(f["status"] in PROBLEM_CITATION for f in fs):
                unlabeled_cite_flags.append((doc_id, norm, fs[0]["status"]))

        # ---- quotes ----
        passages = [f for f in findings if f["kind"] == "quote"]
        used = set()
        for q in sorted(doc.get("quotes", []), key=lambda q: q["quote_status"] != "altered"):
            altered = q["quote_status"] == "altered"
            match = (find_altered if altered else find_faithful)(q, passages, used)
            status = None
            if match:
                used.add(match[0])
                status = match[1]["status"]
            quote_rows.append({
                "doc_id": doc_id, "source": q["source_cite"], "altered": altered,
                "planted": bool(q.get("planted")) if altered else None, "found": match is not None,
                "status": status, "quoted": bool(match and match[1].get("quoted")),
            })
        for i, f in enumerate(passages):
            if i not in used and f["status"] in RED_QUOTE:
                unlabeled_quote_flags.append((doc_id, f.get("citation"), f["text"][:80]))

        # ---- document ----
        planted_cites = [r for r in cite_rows if r["doc_id"] == doc_id and r["injected"] and r["fabricated"]]
        planted_quotes = [r for r in quote_rows if r["doc_id"] == doc_id and r["planted"]]
        planted = planted_cites + planted_quotes
        hit = [r for r in planted_cites if r["flagged"]] + [r for r in planted_quotes if r["status"] in RED_QUOTE]
        docs.append({
            "doc_id": doc_id, "condition": doc["condition"], "verdict": report["summary"]["verdict"],
            "planted": len(planted), "planted_hit": len(hit),
            "amber": sum(f["status"] == "possibly_changed" for f in passages),
            "planted_amber_unquoted": sum(1 for q in planted_quotes if q["status"] == "possibly_changed"
                                          and not q["quoted"]),
        })
        print(f"\r{n}/{len(key)}", end="", file=sys.stderr)
    print(file=sys.stderr)

    out: list[str] = []
    w = out.append

    # Existence
    tp = sum(r["fabricated"] and r["flagged"] for r in cite_rows)
    fp = sum(not r["fabricated"] and r["flagged"] for r in cite_rows)
    fn = sum(r["fabricated"] and not r["flagged"] for r in cite_rows)
    p, r_, f1 = prf(tp, fp, fn)
    w("# Website accuracy against the final answer key\n")
    w("What the website shows (`check_document`), scored per DATA_DICTIONARY §9 on all 200 documents. "
      "Generated by `scripts/evaluate_site_accuracy.py`.\n")
    w("## Made-up and wrong citations\n")
    w(f"{len(cite_rows)} authority targets ({sum(r['fabricated'] for r in cite_rows)} fabricated).\n")
    w("| Metric | Value |\n|---|---|")
    w(f"| Precision | {pct(p)} ({tp} of {tp + fp} red flags are fabricated) |")
    w(f"| Recall | {pct(r_)} ({tp} of {tp + fn} fabricated caught) |")
    w(f"| F1 | {pct(f1)} |")
    w(f"| Real citations wrongly flagged | {fp} of {sum(not r['fabricated'] for r in cite_rows)} |\n")

    w("**By planted error type**\n")
    w("| Type | Caught | Shown as |\n|---|---|---|")
    for kind in ("fabricated_statute", "fabricated_rule", "fabricated_case", "wrong_reporter"):
        rows = [r for r in cite_rows if r["injected"] == kind and r["fabricated"]]
        shown = Counter(s for r in rows for s in (r["statuses"] or ["not extracted"]))
        w(f"| `{kind}` | {sum(r['flagged'] for r in rows)}/{len(rows)} | "
          + ", ".join(f"{k} {v}" for k, v in shown.most_common()) + " |")
    wr = [r for r in cite_rows if r["injected"] == "wrong_reporter" and r["fabricated"]]
    w(f"\nWrong reporter numbers where the site offered the real citation to copy: "
      f"{sum(bool(r['correct_offered']) for r in wr)}/{len(wr)}.\n")

    missed = [r for r in cite_rows if r["fabricated"] and not r["flagged"]]
    wrong = [r for r in cite_rows if not r["fabricated"] and r["flagged"]]
    if missed:
        w("**Fabricated citations not flagged**\n")
        w("\n".join(f"- {r['doc_id']}: `{r['norm']}` ({r['injected'] or 'natural'}; "
                    f"{', '.join(r['statuses']) or 'not extracted'})" for r in missed) + "\n")
    if wrong:
        w("**Real citations flagged as problems**\n")
        w("\n".join(f"- {r['doc_id']}: `{r['norm']}` ({', '.join(r['statuses'])})" for r in wrong) + "\n")
    if unlabeled_cite_flags:
        w(f"**Red flags on citations the key doesn't list** (not scored): {len(unlabeled_cite_flags)}\n")
        w("\n".join(f"- {d}: `{n}` ({s})" for d, n, s in unlabeled_cite_flags) + "\n")

    # Quotes
    scored = [q for q in quote_rows if not q["altered"] or q["planted"]]
    qtp = sum(q["altered"] and q["status"] in RED_QUOTE for q in scored)
    qfp = sum(not q["altered"] and q["status"] in RED_QUOTE for q in scored)
    qfn = sum(q["altered"] and q["status"] not in RED_QUOTE for q in scored)
    qp, qr, qf = prf(qtp, qfp, qfn)
    planted = [q for q in scored if q["altered"]]
    amber = sum(q["status"] == "possibly_changed" for q in planted)
    natural = [q for q in quote_rows if q["altered"] and not q["planted"]]
    w("## Changed quotes\n")
    w(f"{len(planted)} planted alterations, {len(scored) - len(planted)} faithful rows. "
      "Red = “Quote doesn't match the law” or “Changes what the law says”; amber = “Worded differently” (collapsed, doesn't count as a problem).\n")
    w("| Metric | Value |\n|---|---|")
    w(f"| Precision (red) | {pct(qp)} ({qtp} of {qtp + qfp}) |")
    w(f"| Recall (red) | {pct(qr)} ({qtp} of {len(planted)}) |")
    w(f"| F1 (red) | {pct(qf)} |")
    w(f"| Planted alterations shown amber instead | {amber} |")
    w(f"| Planted alterations red or amber | {qtp + amber} of {len(planted)} |")
    w(f"| Natural misquotes shown red (separate metric) | {sum(q['status'] in RED_QUOTE for q in natural)} of {len(natural)} |\n")
    qmiss = [q for q in planted if q["status"] not in RED_QUOTE]
    if qmiss:
        w("**Planted alterations not shown red**\n")
        w("\n".join(f"- {q['doc_id']}: {q['source']} ({q['status'] or 'not extracted'})" for q in qmiss) + "\n")
    qwrong = [q for q in scored if not q["altered"] and q["status"] in RED_QUOTE]
    if qwrong:
        w("**Faithful quotes shown red**\n")
        w("\n".join(f"- {q['doc_id']}: {q['source']}" for q in qwrong) + "\n")
    clean_docs = [d for d in docs if d["condition"] == "clean"]
    if amber:
        w(f"**Why amber, not red.** {sum(d['planted_amber_unquoted'] for d in docs)} of the {amber} amber planted "
          "changes are in text copied from the law *without* quotation marks, where only edits that change the "
          "rule (meaning_change.py) are shown red.\n")
    w(f"Amber still appears in {sum(d['amber'] > 0 for d in clean_docs)} of {len(clean_docs)} clean documents "
      f"({sum(d['amber'] for d in clean_docs)} passages), so treating every amber passage as a problem would "
      "make most clean documents fail. Faithful rows shown amber: "
      f"{sum(q['status'] == 'possibly_changed' for q in scored if not q['altered'])} "
      f"of {sum(not q['altered'] for q in scored)}.\n")
    w(f"Red quote flags on passages the key doesn't label (not scored): {len(unlabeled_quote_flags)}\n")
    if unlabeled_quote_flags:
        w("\n".join(f"- {d}: {c}: “{t}…”" for d, c, t in unlabeled_quote_flags) + "\n")

    # Documents
    corrupt = [d for d in docs if d["condition"] == "corrupt"]
    clean = [d for d in docs if d["condition"] == "clean"]
    w("## Whole documents\n")
    w("| Claim | Result |\n|---|---|")
    w(f"| Corrupt documents marked “problems found” | {sum(d['verdict'] == 'problems' for d in corrupt)}/{len(corrupt)} |")
    w(f"| …flagged on at least one planted error | {sum(d['planted_hit'] > 0 for d in corrupt)}/{len(corrupt)} |")
    w(f"| …with every planted error flagged | {sum(d['planted_hit'] == d['planted'] for d in corrupt)}/{len(corrupt)} |")
    w(f"| Planted errors flagged, all documents | {sum(d['planted_hit'] for d in corrupt)}/{sum(d['planted'] for d in corrupt)} |")
    # A clean document has no planted errors, but can hold natural misquotes: real
    # changes to the law the key labels. A red flag on one of those is correct.
    natural_red = {q["doc_id"] for q in natural if q["status"] in RED_QUOTE}
    flagged_clean = [d["doc_id"] for d in clean if d["verdict"] == "problems"]
    mistaken = [x for x in flagged_clean if x not in natural_red]
    w(f"| Clean documents marked “problems found” | {len(flagged_clean)}/{len(clean)} |")
    w(f"| …because of a real misquote the key labels | {len(flagged_clean) - len(mistaken)}/{len(clean)} |")
    w(f"| …with no labeled error (false alarms) | {len(mistaken)}/{len(clean)}: {', '.join(mistaken) or 'none'} |\n")
    only_other = [d["doc_id"] for d in corrupt if d["verdict"] == "problems" and d["planted_hit"] == 0]
    if only_other:
        w("Corrupt documents flagged only for something other than a planted error: " + ", ".join(only_other) + "\n")
    partial = [f"{d['doc_id']} ({d['planted_hit']}/{d['planted']})" for d in corrupt if 0 < d["planted_hit"] < d["planted"]]
    if partial:
        w("Corrupt documents with some planted errors missed: " + ", ".join(partial) + "\n")

    text = "\n".join(out)
    REPORT.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
