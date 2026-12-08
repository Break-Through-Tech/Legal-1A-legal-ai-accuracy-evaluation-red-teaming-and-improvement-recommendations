"""K-fold cross-validation of the quote-fidelity detector's settings.

The detector is rules, not a trained model, so there is nothing to fit. What
can overfit is the choice of SETTINGS (window sizes, minimum run, severity
filter), which were first picked by hand while looking at the whole benchmark.
This script picks them honestly:

  1. run the detector once per setting combination over every document
  2. split documents into K folds (planted rows and natural rows are split
     separately, see below)
  3. for each fold: pick the best setting on the other K-1 folds, then score
     it on the held-out fold. Also score the hand-picked setting on that fold
  4. report the per-fold spread, the mean, and how often each setting won

Splits:
  - documents are stratified so every fold gets planted alterations; planted
    and faithful quotes follow their document
  - natural misquotes are grouped by source citation, so rows that repeat the
    same edit never straddle train and test
  - passages not in the key are counted by document

What this cannot do: the rules themselves were written after seeing all of
these documents, so a fold's test data is not unseen by the rule author. It
measures how sensitive the numbers are to the documents and to the settings,
not how the detector will do on a new document set.

    python scripts/kfold_quotes.py                 # 5 folds, default grid
    python scripts/kfold_quotes.py --folds 10 --seed 3
    python scripts/kfold_quotes.py --cache runs.json   # reuse earlier detector runs
"""

import argparse
import contextlib
import io
import itertools
import json
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import evaluate_quotes as ev  # noqa: E402
from citation_extractor import unquoted_passages as up  # noqa: E402
from citation_extractor.quote_diff import SEVERITIES  # noqa: E402

GRID = {
    "LIMIT_WINDOW": [2, 3, 5],
    "MIN_RUN": [7, 8, 10],
}
THRESHOLDS = ["any", "high"]
# The setting chosen by hand before this script existed.
DEFAULT = {"LIMIT_WINDOW": 3, "MIN_RUN": 8, "threshold": "high"}


def setting_name(setting):
    return f'LIMIT_WINDOW={setting["LIMIT_WINDOW"]} MIN_RUN={setting["MIN_RUN"]} flags={setting["threshold"]}'


def run_detector(params):
    """Run evaluate_quotes once with the given module constants; return its results JSON."""
    saved = {name: getattr(up, name) for name in params}
    for name, value in params.items():
        setattr(up, name, value)
    argv, sys.argv = sys.argv, ["evaluate_quotes.py"]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            ev.main()
    finally:
        sys.argv = argv
        for name, value in saved.items():
            setattr(up, name, value)
    return json.loads(ev.RESULTS_PATH.read_text(encoding="utf-8"))


def at_least(item, threshold):
    if not item.get("flagged_any"):
        return False
    return threshold == "any" or SEVERITIES.index(item["severity"]) >= SEVERITIES.index(threshold)


def split_folds(answer_key, natural_sources, k, seed):
    """{doc_id: fold} stratified by whether the document has a planted alteration; {source: fold}."""
    rnd = random.Random(seed)
    has_planted = {d["doc_id"]: any(q.get("planted") for q in d.get("quotes", [])) for d in answer_key}
    doc_fold = {}
    for stratum in (True, False):
        docs = sorted(d for d, flag in has_planted.items() if flag == stratum)
        rnd.shuffle(docs)
        for i, doc in enumerate(docs):
            doc_fold[doc] = i % k
    sources = sorted(natural_sources)
    rnd.shuffle(sources)
    return doc_fold, {s: i % k for i, s in enumerate(sources)}


def score(result, threshold, docs, sources):
    """Metrics for the rows whose document (or natural source) is in `docs` (`sources`)."""
    rows = [r for r in result["quotes"] if r["doc_id"] in docs]
    tp = sum(r["true"] == 1 and at_least(r, threshold) for r in rows)
    fp = sum(r["true"] == 0 and at_least(r, threshold) for r in rows)
    fn = sum(r["true"] == 1 and not at_least(r, threshold) for r in rows)
    precision, recall = ev.safe_divide(tp, tp + fp), ev.safe_divide(tp, tp + fn)
    nat = [r for r in result["natural"] if r["source_cite"] in sources]
    return {
        "tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall,
        "f1": ev.safe_divide(2 * precision * recall, precision + recall),
        "natural_caught": sum(at_least(r, threshold) for r in nat), "natural_total": len(nat),
        "extras": sum(at_least(e, threshold) for e in result["extras"] if e["doc_id"] in docs),
    }


def objective(m):
    """What a setting is picked on: planted F1 and natural recall, equally weighted."""
    natural = ev.safe_divide(m["natural_caught"], m["natural_total"])
    return (m["f1"] + natural) / 2 if m["natural_total"] else m["f1"]


def mean_sd(values):
    return statistics.mean(values), (statistics.stdev(values) if len(values) > 1 else 0.0)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--cache", type=Path, help="JSON file of earlier detector runs, read and updated")
    args = parser.parse_args()

    answer_key = json.loads(ev.ANSWER_KEY_PATH.read_text(encoding="utf-8"))
    cache = json.loads(args.cache.read_text()) if args.cache and args.cache.exists() else {}

    runs = {}
    for values in itertools.product(*GRID.values()):
        params = dict(zip(GRID, values))
        key = json.dumps(params, sort_keys=True)
        if key not in cache:
            print(f"running detector: {params}", file=sys.stderr, flush=True)
            cache[key] = run_detector(params)
            if args.cache:
                args.cache.write_text(json.dumps(cache))
        runs[values] = cache[key]

    any_run = next(iter(runs.values()))
    doc_fold, source_fold = split_folds(answer_key, {r["source_cite"] for r in any_run["natural"]},
                                        args.folds, args.seed)
    settings = [dict(zip(GRID, v), threshold=t) for v in runs for t in THRESHOLDS]

    def run_of(setting):
        return runs[tuple(setting[name] for name in GRID)]

    def members(fold_set, test):
        docs = {d for d, f in doc_fold.items() if (f in fold_set) == test}
        sources = {s for s, f in source_fold.items() if (f in fold_set) == test}
        return docs, sources

    print(f"{len(settings)} settings, {args.folds} folds, seed {args.seed}; "
          f"{len(doc_fold)} documents, {len(source_fold)} natural-misquote sources\n")
    print(f"{'fold':<5}{'test docs':>10}{'planted':>9}{'natural':>9}   {'picked on the other folds':<44}"
          f"{'P':>7}{'R':>7}{'F1':>7}{'nat':>7}{'extras':>7}   | {'hand-picked':>11}{'P':>7}{'R':>7}{'F1':>7}{'nat':>7}{'extras':>7}")
    chosen_counts, picked, fixed = Counter(), [], []
    for fold in range(args.folds):
        train_docs, train_sources = members({fold}, test=False)
        test_docs, test_sources = members({fold}, test=True)
        best = max(settings, key=lambda s: objective(score(run_of(s), s["threshold"], train_docs, train_sources)))
        chosen_counts[setting_name(best)] += 1
        a = score(run_of(best), best["threshold"], test_docs, test_sources)
        b = score(run_of(DEFAULT), DEFAULT["threshold"], test_docs, test_sources)
        picked.append(a), fixed.append(b)
        n_planted = a["tp"] + a["fn"]
        print(f"{fold:<5}{len(test_docs):>10}{n_planted:>9}{a['natural_total']:>9}   {setting_name(best):<44}"
              f"{a['precision']:>7.1%}{a['recall']:>7.1%}{a['f1']:>7.1%}{a['natural_caught']:>4}/{a['natural_total']:<2}{a['extras']:>7}"
              f"   | {'':>11}{b['precision']:>7.1%}{b['recall']:>7.1%}{b['f1']:>7.1%}{b['natural_caught']:>4}/{b['natural_total']:<2}{b['extras']:>7}")

    def summary(label, folds):
        out = [f"{label:<26}"]
        for name in ("precision", "recall", "f1"):
            m, sd = mean_sd([f[name] for f in folds])
            out.append(f"{name} {m:.1%} ± {sd:.1%}")
        caught = sum(f["natural_caught"] for f in folds)
        total = sum(f["natural_total"] for f in folds)
        out.append(f"natural {caught}/{total} ({ev.safe_divide(caught, total):.0%})")
        m, sd = mean_sd([f["extras"] for f in folds])
        out.append(f"extras/fold {m:.0f} ± {sd:.0f}")
        return "   ".join(out)

    print("\nMean ± standard deviation across folds (test folds only):")
    print(summary("picked on training folds", picked))
    print(summary("hand-picked setting", fixed))

    print("\nSetting picked, by fold:")
    for name, count in chosen_counts.most_common():
        print(f"  {count} of {args.folds}  {name}")

    print("\nAll settings on the whole benchmark (not held out; shows how sensitive the numbers are):")
    everyone = ({d for d in doc_fold}, set(source_fold))
    for s in sorted(settings, key=lambda s: -objective(score(run_of(s), s["threshold"], *everyone))):
        m = score(run_of(s), s["threshold"], *everyone)
        mark = "  <- hand-picked" if s == DEFAULT else ""
        print(f"  {setting_name(s):<46} P {m['precision']:.1%}  R {m['recall']:.1%}  F1 {m['f1']:.1%}  "
              f"natural {m['natural_caught']}/{m['natural_total']}  extras {m['extras']}{mark}")


if __name__ == "__main__":
    main()
