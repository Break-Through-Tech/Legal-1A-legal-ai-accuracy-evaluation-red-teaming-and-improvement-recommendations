"""Held-out evaluation of the quote detector's tunable settings.

ADDED (2026-11-17): checks how much picking the settings on the whole key flatters the
reported numbers.

Method (cross-validation by document):
  1. Run the detector once for every setting in GRID over all 200 documents and keep the
     per-document results.
  2. Split the documents into K_FOLDS folds (by document number). For each fold, choose the
     setting using only the OTHER folds, then score that setting on the held-out fold.
  3. Pool the held-out folds: every document is scored by a setting that never saw it.

Choosing a setting (the same rule on every training set, fixed before looking at results):
  maximize F1 on labeled quotes (positives: planted + natural alterations; negatives:
  faithful quotes), among settings that raise at most UNLABELED_BUDGET flags per document on
  unlabeled passages. The budget is needed because unlabeled passages cannot be scored as
  errors (DATA_DICTIONARY §9), so without it the loosest setting would always win.

The thresholds (FUZZY_THRESHOLD, UNRELATED_BELOW) and the word lists are NOT varied here:
only the settings in GRID are chosen on training documents.

    python scripts/evaluate_holdout.py               # runs the grid (about 15 minutes)
    python scripts/evaluate_holdout.py --from-grid   # reuse data/holdout-grid.json (seconds)

Writes data/holdout-grid.json (generated) and reports/holdout-report.md.
"""

import argparse
import ast
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import citation_extractor.unquoted_passages as up
import evaluate_quotes as eq
from citation_extractor.source_lookup import load_corpus

GRID_PATH = ROOT / "data" / "holdout-grid.json"
REPORT_PATH = ROOT / "reports" / "holdout-report.md"

K_FOLDS = 5
UNLABELED_BUDGET = 1.5          # most flags per document on unlabeled passages
SENSITIVITY_BUDGETS = (1.0, 1.5, 2.5)

# A setting is (seed_run, max_para_gap, max_source_gap, risk_omissions).
# max_para_gap = -1 means no chaining: single 8-word runs only (other fixes stay on).
NO_CHAINING = (4, -1, 0, False)
CURRENT = (4, 1, 8, True)       # the hand-picked setting in the code
GRID = [NO_CHAINING] + [
    (seed, para, src, risk)
    for seed, para, src, risk in itertools.product((4, 5), (0, 1, 2), (4, 8), (False, True))
]


def label(setting):
    seed, para, src, risk = setting
    if para < 0:
        return "no chaining (other fixes kept)"
    return f"seed {seed}, draft gap {para}, source gap {src}, risky omissions {'on' if risk else 'off'}"


def per_document(rows, extras):
    """Per-document counts from one run, so any subset of documents can be summed later."""
    docs = {}

    def doc(doc_id):
        return docs.setdefault(doc_id, dict(planted_tp=0, planted_n=0, natural_tp=0, natural_n=0,
                                            faithful_fp=0, faithful_n=0, unlabeled_flags=0))
    for r in rows:
        d = doc(r["doc_id"])
        if r["true"] == 0:
            d["faithful_n"] += 1
            d["faithful_fp"] += r["pred"]
        elif r["planted"]:
            d["planted_n"] += 1
            d["planted_tp"] += r["pred"]
        else:
            d["natural_n"] += 1
            d["natural_tp"] += r["pred"]
    for e in extras:
        doc(e["doc_id"])["unlabeled_flags"] += int(e["flagged"])
    return docs


def run_grid():
    """Run the detector once per setting over every document."""
    answer_key = json.loads(eq.ANSWER_KEY_PATH.read_text(encoding="utf-8"))
    corpus = load_corpus()
    real_extract = up.extract_passages
    cache = {}
    results = {}

    def cached_extract(path, corpus_, doc_id=None):
        key = (up.SEED_RUN, up.MAX_PARA_GAP, up.MAX_SOURCE_GAP, path)
        if key not in cache:
            cache[key] = real_extract(path, corpus_, doc_id)
        return cache[key]

    eq.extract_passages = cached_extract        # extraction does not depend on the risk setting
    saved = (up.SEED_RUN, up.MAX_PARA_GAP, up.MAX_SOURCE_GAP, up.RISK_OMISSIONS)
    try:
        for n, setting in enumerate(GRID, 1):
            up.SEED_RUN, up.MAX_PARA_GAP, up.MAX_SOURCE_GAP, up.RISK_OMISSIONS = setting
            rows, extras = eq.evaluate_documents(answer_key, corpus)
            results[str(setting)] = per_document(rows, extras)
            print(f"[{n}/{len(GRID)}] {label(setting)}", flush=True)
            # Free memory: keep only the extraction the next settings may still reuse.
            for key in [k for k in cache if k[:3] != setting[:3]]:
                del cache[key]
    finally:
        eq.extract_passages = real_extract
        up.SEED_RUN, up.MAX_PARA_GAP, up.MAX_SOURCE_GAP, up.RISK_OMISSIONS = saved
    return results


def totals(per_doc, doc_ids):
    t = dict(planted_tp=0, planted_n=0, natural_tp=0, natural_n=0, faithful_fp=0, faithful_n=0,
             unlabeled_flags=0, docs=len(doc_ids))
    for doc_id in doc_ids:
        for k, v in per_doc.get(doc_id, {}).items():
            t[k] += v
    return t


def safe(a, b):
    return a / b if b else 0.0


def metrics(t):
    tp = t["planted_tp"] + t["natural_tp"]
    n_altered = t["planted_n"] + t["natural_n"]
    precision = safe(tp, tp + t["faithful_fp"])
    recall = safe(tp, n_altered)
    return {
        "planted_recall": safe(t["planted_tp"], t["planted_n"]),
        "natural_recall": safe(t["natural_tp"], t["natural_n"]),
        "faithful_fp": t["faithful_fp"],
        "precision": precision,
        "recall": recall,
        "f1": safe(2 * precision * recall, precision + recall),
        "unlabeled_per_doc": safe(t["unlabeled_flags"], t["docs"]),
    }


def choose(grid, doc_ids, budget):
    """The setting with the best labeled F1 on `doc_ids` within the unlabeled-flag budget."""
    scored = [(setting, metrics(totals(per_doc, doc_ids))) for setting, per_doc in grid.items()]
    feasible = [(s, m) for s, m in scored if m["unlabeled_per_doc"] <= budget]
    if not feasible:                                    # nothing fits: take the quietest setting
        return min(scored, key=lambda sm: sm[1]["unlabeled_per_doc"])[0]
    # Best F1; ties go to the quieter setting.
    return max(feasible, key=lambda sm: (round(sm[1]["f1"], 6), -sm[1]["unlabeled_per_doc"]))[0]


def cross_validate(grid, doc_ids, budget):
    """Pooled held-out totals, plus per-fold choices and metrics."""
    folds = [[d for d in doc_ids if int(d.split("-")[1]) % K_FOLDS == k] for k in range(K_FOLDS)]
    pooled = dict(planted_tp=0, planted_n=0, natural_tp=0, natural_n=0, faithful_fp=0, faithful_n=0,
                  unlabeled_flags=0, docs=0)
    per_fold = []
    for test in folds:
        train = [d for d in doc_ids if d not in set(test)]
        setting = choose(grid, train, budget)
        t = totals(grid[setting], test)
        for k in pooled:
            pooled[k] += t[k]
        per_fold.append((setting, metrics(t), len(test)))
    return pooled, per_fold


def pct(x):
    return f"{x:.1%}"


def write_report(grid, doc_ids):
    settings = list(grid)
    all_docs = doc_ids
    current = grid[str(CURRENT)]
    baseline = grid[str(NO_CHAINING)]

    best_all = choose(grid, all_docs, UNLABELED_BUDGET)
    in_sample = metrics(totals(grid[best_all], all_docs))
    pooled, per_fold = cross_validate(grid, all_docs, UNLABELED_BUDGET)
    held_out = metrics(pooled)
    cur = metrics(totals(current, all_docs))
    base = metrics(totals(baseline, all_docs))

    def row(name, m, note=""):
        return (f"| {name} | {pct(m['planted_recall'])} | {pct(m['natural_recall'])} | {m['faithful_fp']} "
                f"| {pct(m['precision'])} | {pct(m['f1'])} | {m['unlabeled_per_doc']:.2f} | {note} |")

    lines = [
        "# Held-Out Evaluation — Quote Detector Settings",
        "",
        "Generated by `scripts/evaluate_holdout.py`",
        "",
        "The quote-fidelity numbers elsewhere are **in-sample**: the chain gaps and the risky-omission "
        "rule were picked while looking at the whole answer key. This report checks how much that "
        f"flatters them, using {K_FOLDS}-fold cross-validation by document (document number mod {K_FOLDS}). "
        "For each fold, the setting is chosen using only the other four folds and then scored on the "
        "held-out fold. The pooled held-out result scores every document with a setting that never saw it.",
        "",
        "## Method",
        "",
        f"- **Settings searched ({len(GRID)}):** seed run length (4 or 5 words), maximum draft gap "
        "(0, 1 or 2 words), maximum source gap (4 or 8 words), and the risky-omission rule (on or off), "
        "plus one setting with no chaining (the other fixes from this round stay on, so planted recall is unaffected).",
        "- **Selection rule (same on every training set):** the best F1 on labeled quotes "
        "(positives: planted and natural alterations; negatives: faithful quotes), among settings that raise "
        f"at most **{UNLABELED_BUDGET} flags per document** on unlabeled passages. The budget is needed because unlabeled "
        "passages cannot be scored as errors (§9), so without it the loosest setting would always win. "
        "It was fixed before the results were looked at, near the current setting's noise level.",
        "- **Not varied:** the fuzzy threshold, the unrelated floor and the word lists "
        "(`FUNCTION_WORDS`, `RISK_WORDS`). Those were also chosen with the whole key in view, so "
        "the held-out numbers below are still somewhat optimistic.",
        "",
        "## Result",
        "",
        "| | Planted recall | Natural recall | Faithful FP | Precision | F1 | Unlabeled flags / doc | Note |",
        "|---|---|---|---|---|---|---|---|",
        row("No chaining (other fixes kept), all documents", base, "baseline"),
        row("Current setting, all documents", cur, "in-sample, hand-picked"),
        row("Best setting in the grid, all documents", in_sample, f"in-sample, {label(ast.literal_eval(best_all))}"),
        row("**Held out (pooled over folds)**", held_out, "each document scored by a setting chosen without it"),
        "",
        f"Labeled F1 and precision treat planted and natural alterations as positives (80) and faithful quotes "
        f"as negatives ({sum(grid[str(CURRENT)][d]['faithful_n'] for d in all_docs)}). "
        "Natural recall is out of 40; planted recall is out of 40.",
        "",
        "### Setting chosen in each fold",
        "",
        "| Fold (documents held out) | Setting chosen | Planted recall | Natural recall | Faithful FP | Unlabeled / doc |",
        "|---|---|---|---|---|---|",
    ]
    for k, (setting, m, n_docs) in enumerate(per_fold):
        lines.append(f"| {k + 1} ({n_docs}) | {label(ast.literal_eval(setting))} | {pct(m['planted_recall'])} "
                     f"| {pct(m['natural_recall'])} | {m['faithful_fp']} | {m['unlabeled_per_doc']:.2f} |")
    same = len({s for s, _, _ in per_fold})
    lines += [
        "",
        f"The folds chose {same} different setting{'s' if same != 1 else ''}. "
        "With only about 8 natural misquotes per fold, the per-fold numbers are noisy; read the pooled row.",
        "",
        "### Sensitivity to the noise budget",
        "",
        "| Unlabeled flags per document allowed | Held-out planted recall | Held-out natural recall | Faithful FP | F1 | Unlabeled / doc |",
        "|---|---|---|---|---|---|",
    ]
    for budget in SENSITIVITY_BUDGETS:
        pooled_b, _ = cross_validate(grid, all_docs, budget)
        m = metrics(pooled_b)
        lines.append(f"| {budget} | {pct(m['planted_recall'])} | {pct(m['natural_recall'])} "
                     f"| {m['faithful_fp']} | {pct(m['f1'])} | {m['unlabeled_per_doc']:.2f} |")

    lines += [
        "",
        "## All settings, all documents (in-sample)",
        "",
        "| Setting | Planted recall | Natural recall | Faithful FP | F1 | Unlabeled flags / doc |",
        "|---|---|---|---|---|---|",
    ]
    for s in settings:
        m = metrics(totals(grid[s], all_docs))
        mark = " **(current)**" if s == str(CURRENT) else ""
        lines.append(f"| {label(ast.literal_eval(s))}{mark} | {pct(m['planted_recall'])} | {pct(m['natural_recall'])} "
                     f"| {m['faithful_fp']} | {pct(m['f1'])} | {m['unlabeled_per_doc']:.2f} |")

    gap_natural = in_sample["natural_recall"] - held_out["natural_recall"]
    gap_f1 = in_sample["f1"] - held_out["f1"]
    lines += [
        "",
        "## Reading the result",
        "",
        f"- **Optimism of the in-sample numbers:** choosing the best setting on all documents gives natural "
        f"recall {pct(in_sample['natural_recall'])} and F1 {pct(in_sample['f1'])}; held out, they are "
        f"{pct(held_out['natural_recall'])} and {pct(held_out['f1'])} "
        f"(a gap of {gap_natural * 100:+.1f} and {gap_f1 * 100:+.1f} points).",
        f"- **Chaining versus no chaining, held out:** natural recall {pct(base['natural_recall'])} without chaining "
        f"(all documents) against {pct(held_out['natural_recall'])} held out with it. This comparison is the "
        "one that matters, because the no-chaining setting has nothing to tune.",
        "- **Limits:** the folds share the same drafting model's repeated mistakes (the same Civil Rule 65(b) "
        "misquote appears in several documents), so documents are not independent. A held-out fold can contain "
        "a near-copy of a training document's error. This makes the held-out numbers optimistic about new "
        "documents from a different drafting model, not pessimistic.",
        "",
        "## Reproducing",
        "",
        "```bash",
        "python scripts/evaluate_holdout.py               # runs the grid, about 15 minutes",
        "python scripts/evaluate_holdout.py --from-grid   # re-aggregate from data/holdout-grid.json",
        "```",
    ]
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"in-sample best ({label(ast.literal_eval(best_all))}): natural {pct(in_sample['natural_recall'])}, "
          f"planted {pct(in_sample['planted_recall'])}, F1 {pct(in_sample['f1'])}, "
          f"unlabeled/doc {in_sample['unlabeled_per_doc']:.2f}")
    print(f"current setting (all docs):    natural {pct(cur['natural_recall'])}, planted {pct(cur['planted_recall'])}, "
          f"F1 {pct(cur['f1'])}, unlabeled/doc {cur['unlabeled_per_doc']:.2f}")
    print(f"no chaining (all docs):        natural {pct(base['natural_recall'])}, planted {pct(base['planted_recall'])}, "
          f"F1 {pct(base['f1'])}, unlabeled/doc {base['unlabeled_per_doc']:.2f}")
    print(f"HELD OUT (pooled):             natural {pct(held_out['natural_recall'])}, planted {pct(held_out['planted_recall'])}, "
          f"F1 {pct(held_out['f1'])}, FP {held_out['faithful_fp']}, unlabeled/doc {held_out['unlabeled_per_doc']:.2f}")
    print(f"report: {REPORT_PATH}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-grid", action="store_true", help=f"reuse {GRID_PATH.name} instead of re-running")
    args = parser.parse_args()

    if args.from_grid:
        grid = json.loads(GRID_PATH.read_text(encoding="utf-8"))
    else:
        grid = run_grid()
        GRID_PATH.write_text(json.dumps(grid), encoding="utf-8")
    doc_ids = sorted({d for per_doc in grid.values() for d in per_doc})
    write_report(grid, doc_ids)


if __name__ == "__main__":
    main()
