# Quote fidelity: improvement plan and benchmark log

This file tracks how the quote-fidelity detector (Stage 3) improves, version by version, against the
same benchmark. Every row in the tables below is a number someone can reproduce with one command.
Add a row each time a method lands. Do not edit old rows.

Last updated: 2026-12-07. Status: **Stages 2 to 6 are uncommitted** (working tree on `carolyn/natural-misquotes`); later stages are planned.

---

## 1. What we are measuring

**Task.** For every passage a document takes from a statute or rule (inside quotation marks or
copied without them), say whether it is faithful to the corpus text or altered.

**Primary test set: the 200-document benchmark** (`data/benchmark/`, key `answer-key.json`).

| Quote rows in the key | Count | Used for |
|---|---:|---|
| Planted altered quotes (`planted: true`) | 40 | **Primary score** (precision, recall, F1) |
| Faithful quotes | 122 | Negatives for the primary score |
| Natural misquotes (`planted: false`) | 40 (28 development + 12 held-out) | **Reported separately, never merged in** |

The 12 held-out natural misquotes are fixed by `HELDOUT_SOURCES` in `scripts/evaluate_quotes.py`. The
meaning-word rules were built looking only at the 28 development rows, so **held-out is the honest
number for natural misquotes**.

**Secondary test set: v2 practice set** (`data/practice-v2/`, 10 documents: 5 planted, 11 faithful,
11 natural). It was run once as a held-out test on commit `6647d6e` plus the Stage 2 edits (see
`data/practice-v2/TEAM_README.md`). **It has now been opened and analysed, so any later v2 score is
a development score, not a held-out one.** Ten documents is a smoke test, not a measurement.

**Metrics.** ALTERED is the positive class.

- *End to end* (headline): a planted quote the extractor never found counts as a miss.
- *Checker only*: scored on the quotes that were extracted, which isolates the fidelity check.
- *Natural misquotes caught*: how many natural rows were flagged. This is a hit rate, not a precision.
- *Flagged, not in key*: passages flagged altered that match no key row. **Not scored** (the key is a
  sample, not an inventory), but a large number means more manual review and probably more false alarms.

### How to reproduce

```bash
python scripts/evaluate_quotes.py                # quoted + unquoted passages (default)
python scripts/evaluate_quotes.py --quoted-only  # quote-mark passages only
```

Benchmark runs use the repo as it is. **v2 needs the swap described in `data/practice-v2/TEAM_README.md`,
on a separate copy of the repo, never committed.** The numbers here were produced in scratchpad copies so
the repo's `data/benchmark/` was never touched.

---

## 2. The three approaches so far

### Stage 0: rapidfuzz on quoted text only (baseline)

`quote_extractor.py` finds passages inside quotation marks and attaches the closest citation before the
quote in the same paragraph. `quote_fidelity.py` then compares each one to its source, cheapest test first:

1. **exact**: the quote appears verbatim in the source, so faithful.
2. **normalized**: it appears once case, punctuation, list markers and whitespace are ignored, so faithful.
3. **fuzzy (rapidfuzz)**: otherwise find the closest stretch of source and score `fuzz.ratio`.
   A score of 100 is impossible here (exact and normalized would have caught it), so anything at the fuzzy
   tier scoring 70 or above is flagged ALTERED. Below 70 the quote is `unrelated` (testimony, a threat, a wrong
   citation) and is not judged.

Strength: very precise. Weakness: it cannot see text that is not in quotation marks, and 17 of the 40
planted alterations are not.

### Stage 1: add unquoted passages (committed, `HEAD`)

`unquoted_passages.py` aligns each paragraph with the sources cited nearby and keeps **runs of at least 8
words copied verbatim**. A run is extended past the end of a source clause by up to 4 words, which catches
appended phrases ("... of the marriage under all circumstances"). The same fidelity checker then judges the
passage. A plain verbatim run is an exact match, so it passes.

Limit: words *changed inside or next to* a run are not checked. An earlier version that did so raised about
600 false alarms, so it was removed.

### Stage 2: meaning-word rules (uncommitted, branch `carolyn/natural-misquotes`)

A changed word next to a verbatim run is checked **only if it is a meaning word**, one that limits, negates,
permits or counts (`MEANING_CLASSES`: only/solely/unless/except; not/no/never/neither/nor; may;
any/all/each/every/either). Two placements:

- **boundary**: a meaning word just before a run has no counterpart earlier in the same clause on the other side
  ("determination only if this state" becomes "determination if this state").
- **gap**: two runs of 4+ words separated by 1 to 3 words whose meaning words differ
  ("underemployed when" becomes "underemployed only when").

The passage then includes the changed words, so the fidelity checker scores it below 100. `shall`, `must`
and `will` are deliberately excluded, because swapping them keeps the same force.

`evaluate_quotes.py` was changed in the same stage to score planted quotes on their own and report natural
misquotes separately. The committed script puts natural misquotes into the "altered" class, so **its numbers
are not comparable with the table below**. All rows below use the new scoring so the detectors are compared
fairly.

### Stage 3: attribution candidates and corpus-wide source search (uncommitted)

Built from the miss table in section 4.1: 3 of the 4 planted misses were attribution problems, not
comparison problems. Two independent pieces, each behind a flag so they can be measured alone:

- **E, candidate citations** (`quote_extractor.candidate_citations`). Each quote now carries a ranked list of
  citations it might belong to: the closest one before it, then ones after it (`"..." AS 25.20.060(b).`), then
  other earlier ones, then ones in the previous paragraph. `source_search.check_quote_candidates` tries them in
  order: an exact or normalized match settles it, otherwise the closest fuzzy match wins. Flag to turn off:
  `--single-citation`.
- **F, corpus-wide source search** (`source_search.CorpusIndex`, a word-trigram index over every statute and
  rule). Used in two places, and only when the cited source cannot judge the text:
  1. a quote with no usable source (the cited statute is fabricated, or no citation was attached) is traced to
     the source containing at least 70% of its trigrams, and the fidelity checker then judges it against that source;
  2. a paragraph that cites an authority with no corpus text (looking back past blank spacer paragraphs) is aligned
     against the corpus sources it shares a verbatim-length stretch with, so copied text under a fabricated
     citation is still checked.
  Flag to turn off: `--no-corpus-search`.

Trigram search only proposes a source. The fidelity checker still decides whether the text is faithful to it, and
a quote that matches no source at all (testimony, a threat) is still left unjudged.

New files: `src/citation_extractor/source_search.py`, `tests/test_source_search.py` (the suite is 177 passing).

### Stage 4: scoring pairing and a wider window for limit words (uncommitted)

Two changes, again behind separate switches.

- **B, overlap pairing** (`scripts/evaluate_quotes.py`, off with `--exact-pairing`). A key row that the old
  containment test could not pair is paired with the extracted passage in the same document sharing the longest
  run of words, if that run is at least 6 words and at least half of the key's altered text. Rows that already
  paired are untouched. This changes the measurement, not the detector: it showed that some natural rows were
  already being flagged.
- **G, limit-word window** (`unquoted_passages.LIMIT_WINDOW = 3`). The boundary rule looks 2 words back from a
  run for changed meaning words. It now looks 3 words back for limit words only (only, unless, except, solely).
  The passage also starts early enough to include the changed word, so the checker sees it.

Also fixed: corpus-search ties were broken by set order, so results differed between runs (252 or 253 flagged
for identical code). Ties now break by citation, and 3 hash seeds give the same count.

How G's setting was chosen, with the numbers (benchmark, Stage 4 pairing, planted score unchanged throughout):

| Setting | Natural dev | Natural held-out | Flagged, not in key |
|---|---:|---:|---:|
| `WINDOW` 2 for every class (before) | 19 / 28 | 4 / 12 | 253 |
| `WINDOW` 3 for every class | 20 / 28 | 4 / 12 | 305 |
| `WINDOW` 4 for every class | 20 / 28 | 4 / 12 | 374 |
| `WINDOW` 5 for every class | 20 / 28 | 6 / 12 | 427 |
| `LIMIT_WINDOW` 3 (chosen) | 20 / 28 | 4 / 12 | 256 |
| `LIMIT_WINDOW` 5 | 20 / 28 | 6 / 12 | 269 |

A blanket wider window flags a lot of ordinary paraphrase (+52 to +174 passages for one to two more rows).
Widening it for limit words only is a far better trade. **I chose 3, not 5, on purpose.** 3 is the smallest value
that catches the development row that motivated it (doc-0020, "only" three words before the run). 5 would add
2 held-out rows, but I had already seen those rows' text in the miss table, so choosing 5 because held-out
improves would be tuning on the held-out set. Treat 5 as a candidate to confirm on new data, not a result.

### Stage 5: dropped exceptions (method D, uncommitted)

Every earlier rule asks "did a word change?". A copied run that is word for word from the source always scores
100, so a draft that **stops before the statute's exception** was invisible. D asks what the source says right
after the run.

A passage is an **omission** when all of these hold (`unquoted_passages._dropped_exception`):

1. a copied run ends, and within `OMISSION_GAP` (2) source words an exception word follows
   (`EXCEPTION_WORDS`: except, unless, provided), in the same source sentence;
2. the draft's own clause ends there: at most `MAX_TAIL` (4) more words, no citation;
3. the draft does not bring the exception back in its own words later in the same sentence.

The passage then carries the dropped text as evidence (`omitted`, up to 30 words). Because the passage text is
verbatim, `check_quote` cannot judge it, so `quote_fidelity.omission_result` returns a flagged verdict
(`tier: "omission"`) directly. Off with `--no-omissions`.

D follows the v2 labeling rule (`TEAM_README.md`): copied text without quote marks is a misquote when it "drops a
condition or exception that the statute attaches to that sentence". **The benchmark key predates that rule**, so
it cannot confirm D's flags. This matters for how to read the numbers below.

Also fixed: the report crashed on flags that have no similarity score (omissions), which left a stale results file.

### Stage 6: severity of each difference (method C, uncommitted)

A flag used to be a similarity score. `quote_diff.py` now aligns a flagged passage with the stretch of source it
was compared to and lists every difference (`added`, `omitted`, `changed`), each with a severity:

| Severity | Meaning | Example |
|---|---|---|
| high | touches a limit word, negation, "may", quantifier, number, exception word or custody qualifier (`sole`, `primary`, `joint`, `shared`, `exclusive`) | "under all circumstances" added; "shall" to "may"; a dropped "except that ..." |
| medium | other content words added, left out or changed ("and" and "or" too) | a dropped "mental" |
| low | function words only | "the child" to "a child" |
| immaterial | wording only | shall/must/will, is/are, singular or plural, "ten" for "10" |

A passage takes its worst difference. `--min-severity {low,medium,high}` flags only passages at or above that
level (default `any` keeps every flag, so older numbers stay comparable). The evaluation report also prints a
**BY SEVERITY** table, which scores every threshold from one run, and lists flagged passages worst first with the
reason. Every flag in the results JSON carries its `diffs`.

Two supporting changes: `check_quote` now also returns `window`, the compared stretch widened to whole words (the
character window could cut a word in half, which produced fake differences like "childr"); the scores use the
old window and did not change. The custody qualifier words were added by hand from family-law usage **after I saw
two planted rows ("primary" changed to "sole") grade only medium**, so the high-only result below is in-sample.

### Fix found while reviewing flags: a clause-end bug, and a real rule it was hiding (uncommitted)

Reading entry #2 of the review sample (doc-0046, flagged for "...of the child. Under AS 25.24.996") found a bug
that is **also in the committed code**: `_ends_clause` was meant to treat a period as a clause end only before a
space, so that the periods in "AS 25.20.060" do not count. It tested the lone character `.` instead of the text
around it, so every period counted. A run that stopped inside a citation number was then treated as ending a
clause, and the `append` rule took the draft's own words as appended text. 10 flags came from this.

The fix removed one catch that looked like a regression: the natural misquote in doc-0004 (the key says the draft
writes "under AS 25.24.150(c)" where the source says "under AS 25.20.060 - 25.20.130") had only been caught
because of the bug. So the fix is paired with a deliberate **`reference` rule** (`--no-references` turns it off):
a copied run that stops inside a citation is a changed cross-reference when the draft cites something else there,
unless the draft started a new sentence before it. doc-0046's "Under AS 25.24.996" opens a new sentence, so it is
not flagged. The rule adds 8 flags on the benchmark, including the same pattern in doc-0052, doc-0094 and
doc-0114. They are unreviewed. The review sample was drawn before this fix, so its entry #2 is no longer flagged.

### Simple mode (uncommitted)

Our rules had grown to flag far more than the planted benchmark needs. `--simple` strips back to the essentials:
quoted passages checked against the best source, plus unquoted passages flagged **only for words appended where a
source clause ends** (our `append` rule). It turns off the boundary, gap, omission and reference rules. Run it with
`python scripts/evaluate_quotes.py --simple --min-severity high`.

### Other code that uses these rules: the document risk score

`document_risk.py` and `scripts/evaluate_document_risk.py` call `extract_passages`. With every new rule on, the
document risk score got worse: combined F1 0.995 fell to 0.949 and false alarms on clean documents went from 1 to
11, because the boundary, gap, omission and reference rules flag changes the risk score never needed. So
`extract_passages` now leaves those rules **off by default** (`meaning_rules`, `omissions`, `references` all
`False`); `scripts/evaluate_quotes.py` turns them on explicitly, so its numbers are unchanged. With the defaults
off and corpus search on, the document risk results are identical to the committed code (F1 0.995, 1 false alarm).
A test pins the defaults.

---

## 3. Results

### 3.1 The 200-document benchmark (primary)

Planted quotes, end to end (40 altered, 122 faithful):

| Method | TP | FP | FN | Precision | Recall | F1 | Altered found / 40 | Faithful found / 122 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Stage 0: rapidfuzz, quoted only | 21 | 0 | 19 | 100.0% | 52.5% | 68.9% | 23 | 86 |
| Stage 1: + unquoted runs (committed) | 36 | 2 | 4 | 94.7% | 90.0% | 92.3% | 38 | 119 |
| Stage 2: + meaning-word rules (uncommitted) | 36 | 3 | 4 | 92.3% | 90.0% | 91.1% | 38 | 120 |
| Stage 3a: Stage 2 + E (candidate citations) | 37 | 3 | 3 | 92.5% | 92.5% | 92.5% | 38 | 120 |
| Stage 3b: Stage 2 + F (corpus search) | 39 | 2 | 1 | 95.1% | 97.5% | 96.3% | 39 | 120 |
| Stage 3: Stage 2 + E + F | 39 | 2 | 1 | 95.1% | 97.5% | 96.3% | 39 | 120 |
| Stage 4a: Stage 3 + B (overlap pairing) | 39 | 2 | 1 | 95.1% | 97.5% | 96.3% | 40 | 120 |
| Stage 4: Stage 4a + G (limit-word window) | 39 | 2 | 1 | 95.1% | 97.5% | 96.3% | 40 | 120 |
| Stage 5: Stage 4 + D (dropped exceptions) | 39 | 3 | 1 | 92.9% | 97.5% | 95.1% | 40 | 120 |
| **Stage 6: Stage 5 + C, `--min-severity high`** | **39** | **2** | **1** | **95.1%** | **97.5%** | **96.3%** | **40** | **120** |

Checker only (extracted quotes), for isolating the fidelity check from extraction:

| Method | Quotes | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Stage 0 | 109 | 100.0% | 91.3% | 95.5% |
| Stage 1 | 157 | 94.7% | 94.7% | 94.7% |
| Stage 2 | 158 | 92.3% | 94.7% | 93.5% |
| Stage 3 (E + F) | 161 | 95.1% | 100.0% | 97.5% |
| Stage 4 (+ B, G) | 160 | 95.1% | 97.5% | 96.3% |

Natural misquotes (separate metric) and review load:

| Method | Natural, development | Natural, held-out | Flagged, not in key |
|---|---:|---:|---:|
| Stage 0 | 0 / 28 | 0 / 12 | 1 (of 376 extracted) |
| Stage 1 | 1 / 28 (4%) | 0 / 12 (0%) | 63 (of 3,590) |
| Stage 2 | 17 / 28 (61%) | 4 / 12 (33%) | 244 (of 3,589) |
| Stage 3a (+E) | 18 / 28 (64%) | 4 / 12 (33%) | 244 |
| Stage 3 (E + F) | 18 / 28 (64%) | 4 / 12 (33%) | 253 (of 3,716) |
| Stage 4a (+ B) | 19 / 28 (68%) | 4 / 12 (33%) | 252 |
| Stage 4 (+ G) | 20 / 28 (71%) | 4 / 12 (33%) | 257 (of 3,709) |
| Stage 5 (+ D) | 20 / 28 (71%) | 4 / 12 (33%) | 416 (162 are omissions) |
| Stage 6 (+ C, high only) | 20 / 28 (71%) | 4 / 12 (33%) | 365 |
| **Stage 6 + clause-end fix and `reference` rule (high only)** | **20 / 28 (71%)** | **4 / 12 (33%)** | **363** (414 with every flag) |

How to read it:

- Adding unquoted passages is where the planted score comes from: recall goes from 52.5% to 90.0%.
- The meaning-word rules do not help the planted score (it drops slightly, one more false positive). Their
  value is **natural misquotes**: held-out goes from 0% to 33%.
- That gain costs review load: flagged-not-in-key goes from 63 to 244. We do not know how many of those are real
  misquotes the key does not list, and how many are false alarms.
- **Stage 3 is where the planted score improves**: recall 90.0% to 97.5% and precision 92.3% to 95.1%. Three
  rows changed: doc-0058 (E, citation after the quote) and doc-0179 (F, fabricated citation) became true
  positives, and doc-0061 (F, the fabricated citation sits above a blank paragraph) was recovered by the
  paragraph search. One false positive (doc-0057) also went away, because the paragraph search found a longer
  verbatim match. doc-0170 is the one planted miss left.
- **F does the work on this benchmark; E alone is subsumed.** E alone catches doc-0058 and the natural doc-0083
  (37 / 3 / 3), but F alone reaches 39 / 2 / 1, because a quote with no citation attached is searched in the corpus
  anyway. E still matters for attribution correctness (the right source is named, not just found) and for pairing
  faithful quotes, but this benchmark cannot show a gain from it on its own.
- Natural misquotes barely move (17 to 18 of 28 development, 4 of 12 held-out unchanged). Stage 3 fixed
  attribution; the natural misses are about word-level rules (section 4.1), which is method G.
- **Stage 4 changes natural misquotes by one row each.** B moves doc-0156 from "unpaired" to caught, and G moves
  doc-0020. Neither changes the planted score. B raised altered "found" to 40 of 40, which also shows that the
  last planted miss (doc-0170) is now a checker miss, not an extraction miss: its extracted passage stops before
  the appended phrase. In checker-only terms recall is 97.5% (39 of 40), where Stage 3 showed 100% of 39.
- **Held-out natural misquotes did not move (4 / 12).** The rules built from development rows do not generalize to
  the held-out patterns (a replaced qualifier, a dropped "only" far from the run). Do not read the development
  gain (17 to 20 of 28) as a general gain. It is partly what the rules were built to catch.
- **Stage 5 (D) is the first change to move v2's natural misquotes: 0 to 3 of 11** (v2-0003 twice and v2-0005, all
  dropped domestic-violence exceptions). v2 is a development set, so this is a development result. It still misses
  v2-0004 and v2-0006, where the draft reordered words ("the child and the other parent"), so the run stops before
  the exception is reached.
- **D costs one benchmark false positive and 159 more unscored flags**: doc-0112's `AS 25.24.150(c)(5)` quote is
  labeled faithful, but it drops the same domestic-violence exception, so it would be a misquote under the v2
  rule. I read that as a labeling mismatch, not a detector error, but it lowers planted precision from 95.1% to
  92.9% as scored. Of the 162 omission flags on the benchmark, a spot check of 18 found 14 on the same
  `(c)(6)`-style factor ("...between the other parent and the child" with the exception dropped). The rest are
  other statutes whose next words really are an exception (for example Alaska R. Evid. 404(a)). **Not yet
  reviewed by a person.** No planted or held-out natural result changed, since those rows were already caught.
- **Stage 6 (C) removes the one false positive D added and 51 of the 416 flags, with no loss anywhere else**: at
  "high only" the planted score is back to 95.1% precision and 97.5% recall, natural misquotes are unchanged
  (20 of 28 development, 4 of 12 held-out) and v2 keeps its 3 of 11. What it removes is mostly the 47 `append`
  flags where the added words are ordinary case-specific wording ("...stay away from the residence of the
  petitioner"), a paraphrase false alarm.
- The clause-end fix and `reference` rule change nothing in the planted or natural scores on the benchmark or v2
  (planted 95.1% / 97.5% at high only; natural 20 of 28 and 4 of 12; v2 3 of 11). Flags not in the key go from 365
  to 363: 10 false `append` flags removed, 8 `reference` flags added. Stage 1's committed numbers still include the bug.
- **Severity does not rank the rest.** 346 of the 365 remaining flags are high, because the rules only fire on
  meaning words in the first place: 162 omissions, 141 boundary, 43 gap, 19 append. So C narrows the list a
  little and explains each flag, but it cannot say which of the 346 are real. That still needs a person, or a
  different signal (method H).
- Nothing in the benchmark flags a passage whose only differences are wording-only. That is by design, since
  the rules only fire on meaning words. C's low and immaterial levels matter for the quoted path and for new rules.
- **Quoted-only improved too**: recall 52.5% to 57.5% (23 to 27 of 40 altered found), precision still 100%, from E.
- Review load rose by 9 (244 to 253) in Stage 3. They are all in paragraphs that were previously skipped because their
  citation was fabricated. They are unreviewed, like the other 244.

### 3.2 The v2 practice set (10 documents, smoke test)

| Method | TP | FP | FN | Precision | Recall | F1 | Natural caught | Flagged, not in key |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Stage 0 | 1 | 0 | 4 | 100.0% | 20.0% | 33.3% | 0 / 11 | 0 |
| Stage 1 | 1 | 0 | 4 | 100.0% | 20.0% | 33.3% | 0 / 11 | 2 |
| Stage 2 | 2 | 1 | 3 | 66.7% | 40.0% | 50.0% | 0 / 11 | 16 |
| Stage 3 (E + F) | 2 | 1 | 3 | 66.7% | 40.0% | 50.0% | 0 / 11 | 17 |
| Stage 4 (+ B, G) | 2 | 1 | 3 | 66.7% | 40.0% | 50.0% | 0 / 11 | 17 |
| Stage 5 (+ D) | 2 | 1 | 3 | 66.7% | 40.0% | 50.0% | 3 / 11 | 18 |
| **Stage 6 (+ C, high only)** | 2 | 1 | 3 | 66.7% | 40.0% | 50.0% | 3 / 11 | 16 |

Five planted quotes means one quote moves recall by 20 points. Treat this as a direction, not a result.
Stages 3 and 4 do not change v2's detection (planted recall stays 40%, natural 0 of 11), though B shows all 5
planted quotes were extracted (5 of 5, was 4 of 5) and 7 of the 11 natural rows (was 4). It does find 11 of 11 faithful quotes (up from 10), which is E at work.
These v2 numbers are development scores, since v2 was opened before Stage 3 was built.

### 3.3 K-fold cross-validation of the settings (`scripts/kfold_quotes.py`)

The detector is rules, so there is nothing to train. What can overfit is the choice of settings, picked by hand
while looking at the whole benchmark. The script runs the detector for every combination of `LIMIT_WINDOW`
(2, 3, 5), `MIN_RUN` (7, 8, 10) and flag filter (all, high only), splits the 200 documents into 5 folds (planted
quotes spread evenly, 8 per fold; natural misquotes grouped by source so repeated edits stay together), picks the
best setting on 4 folds and scores it on the fifth. Seed 7.

| Test folds, mean ± sd over 5 folds | Precision | Recall | F1 | Natural caught | Flags not in key, per fold |
|---|---:|---:|---:|---:|---:|
| Setting picked on the training folds | 93.8% ± 9.1% | 97.5% ± 5.6% | 95.3% ± 4.8% | 24 / 40 | 93 ± 4 |
| Hand-picked setting (window 3, run 8, high only) | 95.6% ± 6.1% | 97.5% ± 5.6% | 96.3% ± 3.4% | 24 / 40 | 73 ± 9 |

What it says:

- **The hand-picked setting is not overfit.** Choosing by cross-validation does no better on the held-out folds,
  and produces about 20 more flags per fold. 4 of 5 folds chose window 5, run 7, all flags, which catches 2 more
  natural rows overall (26 of 40 against 24) for about 110 more flags in the whole benchmark. The selection
  rule ignores review load, so it is naturally drawn to the setting that flags the most.
- **The planted score hardly depends on these settings.** Across all 18 settings it ranges only from 95.0% to
  96.3% F1. Natural catches range from 22 to 26 of 40, and flags not in the key from 284 to 477. The settings trade
  review volume for a few natural rows. They are not what limits the planted score.
- **The error bars are wide.** With 8 planted quotes per fold, one quote moves a fold's recall by 12.5 points.
  Across folds, F1 ranges from 88.9% to 100%. On the whole benchmark, 39 of 40 caught has a 95% interval of
  roughly 87% to 99.6%, and 39 of 41 precision roughly 84% to 98.6%. Differences of a point or two between stages
  are inside that noise.
- **Only 16 natural-misquote sources exist**, so the natural folds hold 3 to 13 rows each. Pooled, the test folds
  catch 24 of 40 (60%).

What k-fold does not do: **it does not give the held-out guarantee it appears to.** The rules were written after
seeing all 200 documents, so each test fold was visible to the rule author. This measures how sensitive the numbers
are to which documents are used and to the settings. It does not estimate performance on a new document set.

### 3.4 Two operating points, with every flag counted

This scoring counts every flagged passage that is not a planted alteration as a false positive, natural
misquotes included. Under that definition, on the 200-document benchmark:

| | Flagged | Planted caught | False positives | Precision | Recall | F1 | Natural dev / held-out | v2 natural |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Ours, `--simple`, high only** | **45** | **39 / 40** | **6** | **86.7%** | **97.5%** | **91.8%** | 1 / 28, 0 / 12 | 0 / 11 |
| Ours, simple, every flag | 99 | 39 / 40 | 60 | 39.4% | 97.5% | 56.1% | 1 / 28, 0 / 12 | 0 / 11 |
| Ours, full minus omission and reference | 259 | 39 / 40 | 220 | 15.1% | 97.5% | 26.1% | 19 / 28, 4 / 12 | |
| Ours, full (all rules), high only | 428 | 39 / 40 | 389 | 9.1% | 97.5% | 16.7% | 20 / 28, 4 / 12 | 3 / 11 |

The simple mode's 6 false positives: 5 `append` flags on passages not in the key and 1 natural misquote (doc-0083,
caught by attribution), with no faithful quote flagged. The flags it drops were the 47 medium `append` flags of
ordinary case-specific wording that the severity filter removes.

How to read it:

- **Under this definition simple mode reaches 86.7% precision at 97.5% recall.** Two caveats weaken this. The "high" severity cut uses custody-qualifier words I added by hand after seeing
  two planted rows, and 35 of the 40 planted quotes are the same appended phrase, which an appended-words rule
  finds almost by construction. This benchmark rewards what simple mode does.
- **Simple mode gives up natural misquotes**: 1 of 28 development, 0 of 12 held-out, 0 of 11 on v2. The extra rules
  are what catch them (20 of 28, 4 of 12, 3 of 11), and my read of a 30-flag sample put about 40% of the rules'
  unscored high flags as real, 83% for omissions.
- So the two settings answer different questions: **simple** is the low-false-alarm detector for the planted
  benchmark; **full** is the broader detector for unplanted misquotes, with a review burden of several hundred flags.

---

## 4. Where we are lacking

From tracing the 11 natural rows on v2 (and reading Stage 2's code), not yet from the benchmark's own misses:

1. **The verbatim run stops where the edit starts.** The extracted text is an exact substring of the source,
   so there is nothing to compare. This was the case for the 4 v2 natural rows that were extracted.
2. **Dropped trailing exceptions.** The paragraph stops before the statute's ", except that the court may not
   consider ...". Nothing in the paragraph corresponds to it. 5 of the 11 v2 rows are this pattern.
3. **Meaning words are a short hand-picked list.** A swap such as "child and other parent" for "other parent
   and child", a dropped "if any", and number or cross-reference changes are not covered.
4. **Attribution is one guess.** `attach_citation` takes the closest citation *before* the quote. The key may
   cite `(c)` while the extractor cites `(c)(6)`, and a quote can belong to a citation later in the sentence.
5. **Scoring pairing is lossy.** Duplicate key rows for one passage cannot both pair, and a pinpoint mismatch
   stops a pair. This understates extraction and is a measurement problem, not a detector problem.
6. **No explanation or ranking.** A flag is a similarity score. The 244 unreviewed flags cannot be sorted by
   how likely they are to be real.
7. **The benchmark's own misses are now diagnosed**, see section 4.1.

### 4.1 Miss table (method A), 200-document benchmark, Stage 2

Every planted miss and every natural miss, by cause. "Pairing loss" means the passage *was* extracted but the
scoring script could not pair it with the key row (method B, below).

**Planted quotes (4 misses out of 40)**

| Doc | Key cite | Cause | Fixed by |
|---|---|---|---|
| doc-0058 | AS 25.20.060(b) | Quote is followed by its citation (`"..." AS 25.20.060(b).`). `attach_citation` only looks *before* the quote, so the quote gets no source and is never judged (`no_source`). | E (look after the quote) |
| doc-0179 | AS 25.24.170 | The quote is cited to a **fabricated** statute (`AS 25.24.976(a)`), so there is no source text (`no_source`). The real text is in AS 25.24.170. | F (corpus-wide fallback) |
| doc-0061 | AS 25.24.150(c) | The copied factor list has no citation in its paragraph. The nearest citation is in the previous paragraph and is fabricated (`AS 25.24.916`). Nothing is extracted. | E (previous cited paragraph) and F |
| doc-0170 | Civil Rule 90.3(a) | Extracted, but the run stops at "...specified in subparagraph" and never reaches "(a)(2) under all circumstances". The list marker `(a)(2)` is blanked before alignment, which probably hides the clause end that the tail extension needs. | New: check how list markers affect tail extension (unverified) |

Three of the four planted misses involve a fabricated citation hiding the real source. That is a Stage 2 to
Stage 3 interaction worth designing for: a detector that trusts the cited authority cannot judge a quote
whose authority does not exist.

**Natural misquotes (19 misses: 8 held-out, 11 development)**

| Cause | Rows | Detail | Fixed by |
|---|---:|---|---|
| Replaced qualifier, run too short | 5 (all held-out) | AS 25.24.170(a) "of **unmarried 18-year-old** children" written as "of **minor** children". The surrounding run is "the care, nurture, and education of" = 7 words, under `MIN_RUN` of 8, so nothing is extracted. | G (shorter anchors plus a substituted-qualifier rule) |
| Dropped "only" not next to a run | 3 held-out + 1 dev | Civil Rule 90.7(a) "**only** when the court finds" and Civil Rule 90.3(a)(3) "**only** for periods". The dropped or added word is more than `WINDOW` (2) tokens from the run. | G (wider window or clause-level check) |
| Dropped "only if (1)" | 4 dev | Civil Rule 65(b), "may be granted without notice ... **where** specific facts" for "**only if** (1) it clearly appears from specific facts". | G |
| Clause rewritten | 4 dev | AS 25.30.310(a) "and that substantial evidence is no longer available" becomes "or until neither ...". This is closer to a paraphrase than a changed word. | Probably out of scope |
| Citation after quote | 1 dev | doc-0083, same cause as doc-0058 above. | E |
| Same-class substitution | 1 dev | Civil Rule 90.6 "either party" becomes "any party". Both are in the `quantifier` class, which is treated as interchangeable **by design**. | Decision: is this a misquote? |

**Pairing loss (method B diagnostic).** For each natural or planted row that scored `not_extracted`, I looked
for an extracted passage in the same document sharing a long word run with the key's altered text. Five rows
were extracted but not paired:

| Doc | Cite | Words shared with extracted passage |
|---|---|---|
| doc-0170 (planted) | Civil Rule 90.3(a) | 20 of 25 |
| doc-0052 | Civil Rule 90.7(a) | 9 of 16 |
| doc-0068 | Civil Rule 90.7(a) | 9 of 18 |
| doc-0112 | AS 25.30.310(a) | 17 of 17 |
| doc-0156 | Civil Rule 65(b) | 14 of 27 |

doc-0112's whole altered text sits inside an extracted passage and still did not pair. The pairing test is
plain string containment after whitespace cleanup, so list markers, case and punctuation break it. Five more
rows share 7 words, one short of `MIN_RUN`, and are ambiguous. The other 7 rows (doc-0061, doc-0066 and the five
AS 25.24.170(a) rows) are genuinely not extracted.

What this changes:
- Fixing pairing would raise "found" counts but would **not** raise detection. doc-0170's extracted passage does
  not contain the appended phrase, so it would pair and still be a false negative.
- The biggest single lever on the planted score is **attribution (E) plus the corpus-wide fallback (F)**: they
  cover 3 of the 4 planted misses.
- The biggest lever on natural misquotes is **G** (dropped "only", wider window, shorter anchors): 14 of the
  19 misses.

---

### 4.2 Known defects in the full rules (found by reading a 30-flag sample, not fixed)

I read 30 random high-severity flags that are not in the key and judged each against the v2 labeling rule. My
labels, not an independent reviewer's: about 40% of the sample was a real misquote (omission 10 of 12, boundary 2 of
8, gap 0 of 5, append 0 of 5). 10 of the 12 real omissions were one factor, the "close and continuing relationship"
factor losing its domestic-violence exception. Four general defects came out of it:

1. "provided" is an exception word, but "as **provided in** AS 18.66.100" is a cross-reference, not a proviso.
   It should count only in "provided that" or "provided, however".
2. "authorizes", "permits", "allows" and "empowers ... to" mean "may", but the boundary and gap rules see "may"
   dropped. They should stand in for "may" in `MEANING_CLASSES`.
3. "each" for "the" (and the reverse), as in "each child" for "the child", is flagged as a changed quantifier. It is
   wording only.
4. A changed citation to a section that does not exist (a fabricated citation) is flagged as a changed reference,
   but the fabricated-citation stage already reports it.

All four affect only the full rules, not `--simple`. They were found by reading the sample, so a fix needs a fresh
draw to check, not the same 30.

---

## 5. Planned methods

Each method is measured on the benchmark's development and held-out split. v2 is spent as a held-out set.
**A method counts only if it improves the target metric without lowering the planted score by more than a
point of precision or recall.** Add the result as a new row in section 3 when it lands.

| # | Method | Idea | Targets |
|---|---|---|---|
| A | **Miss table** (no code change) | Classify every miss and flag as extraction, pairing, run truncation, dropped exception or word class | Decides the order of everything below |
| B | **Fix scoring pairing** | Pair by cite prefix and word overlap; treat duplicate key rows as one | Honest extraction numbers |
| C | **Word-level diff with severity** (done in Stage 6; the diff is aligned to the checker's source window, not the full sentence) | Align the passage to its source window and label each difference immaterial (punctuation, `is`/`are`, `shall`/`must`, singular/plural) or material; material differences touching a modal, negation, quantifier or number are **high** severity | Fewer false alarms; flags ranked and explained; flagged-not-in-key |
| D | **Check what follows a run in the source** (done in Stage 5: exception words only; "only if" mid-sentence not done) | If a run ends mid-sentence in the source and the paragraph sentence stops, flag it when the missing tail holds a limit word ("except", "unless", "if any") | Dropped exceptions (item 2) |
| E | **Ranked attribution** (done in Stage 3; subrule narrowing not done) | Try each nearby citation (same sentence, right after, paragraph, previous cited paragraph) and keep the best match; narrow `90.3(b)` to that subrule's text | Item 4; fewer wrong-source flags |
| F | **Corpus-wide fallback** (done in Stage 3; the `misattributed` / `found_elsewhere` statuses are not added) | If a quote scores below 70 against its cited source, search all statutes and rules; a hit elsewhere is `misattributed`, no hit is testimony | Wrong-citation quotes; clearer statuses |
| G | **Data-derived meaning words** (partly done in Stage 4: limit-word window only; shorter anchors, replaced qualifiers and numbers not done) | Rank the words that differ between `original_text` and `altered_text` across the development rows and extend `MEANING_CLASSES`; add number and cross-reference comparison | Item 3 |
| H | **LLM second stage on candidates only** | Judge only the flagged passages and the runs that stop mid-sentence, to cut false alarms and catch exceptions | Precision; cost and reproducibility need a decision first |

Status: **A is done** (section 4.1). **E and F are done** (Stage 3). **B is done** (Stage 4), with
`--exact-pairing` to turn it off. **G is partly done** (Stage 4).

Decision pending: which setting is the headline. `--simple` wins when every flag that is not a planted alteration counts against us; the full rules
are the only ones that find natural misquotes. Remaining order: **human review of a sample of the 346 high flags next**, starting with the 162 omissions: it is
the cheapest way to learn the real precision, and severity cannot supply it. Then H if the review shows many
false alarms. The remaining natural misses are replaced qualifiers and rewritten clauses, which wider windows cannot
reach without a flood of paraphrase flags (see the G sweep). H only if the rest plateaus. The last
planted miss (doc-0170) needs a look at how list markers affect tail extension.

### Targets

These are goals to aim at, not promises. They are set against the held-out and cross-validated numbers where we
have them, not the in-sample ones.

| Metric | Now (Stage 3) | Target |
|---|---:|---:|
| Planted end-to-end recall | 97.5% (Stage 3) | at least 95%: **met** |
| Planted end-to-end precision | 95.1% (Stage 3) | at least 92%: **met** |
| Natural misquotes, held-out | 33% (unchanged) | at least 50% |
| Flagged, not in key | 365 (high only; every flag now has a reason and severity) | lower; real precision still unknown until a sample is read |

---

## 6. Rules for keeping this honest

- **Do not tune on the held-out set.** The 12 held-out natural rows (`HELDOUT_SOURCES`) stay out of rule building.
- **v2 is spent.** Use it for debugging only. New held-out data needs a new document set.
- **Report natural misquotes separately** from the planted score, always.
- **Do not special-case the benchmark.** Nothing in the code may look for a planted phrase such as
  "under all circumstances".
- **No commits from the tooling.** Changes stay in the working tree until a person commits them.
