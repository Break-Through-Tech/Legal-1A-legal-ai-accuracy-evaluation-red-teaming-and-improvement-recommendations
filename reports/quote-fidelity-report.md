# Quote-Fidelity Report — Statutes and Rules

**Date:** 2026-10-13 (October milestone). **Updated 2026-12-07** for the natural-misquote work on `carolyn/natural-misquotes`.
**Scope:** Quote-fidelity verification of every passage of statute or court-rule text in the 200 benchmark documents, scored against `quote_status` in `answer-key.json`.
**Deliverable:** Quote-fidelity module with unit tests, plus metrics and threshold analysis. The step-by-step build log, with every intermediate result, is in `improvement.md`.

## Summary

The detector now has three settings. All numbers below are on the 200-document benchmark (40 planted altered quotes, 122 faithful quotes in the key).

| | Quoted passages only (`--quoted-only`) | Quoted + unquoted, simple (`--simple --min-severity high`) | Quoted + unquoted, full rules (`--min-severity high`) |
|---|---|---|---|
| Altered quotes found by extraction | 27 / 40 | 40 / 40 | 40 / 40 |
| **Altered recall (end to end)** | **57.5%** (23/40) | **97.5%** (39/40) | **97.5%** (39/40) |
| **Altered precision (answer-key quotes)** | **100%** (23/23) | **100%** (39/39) | **95.1%** (39/41) |
| Flags on passages not in the answer key | 1 | 5 | 363 |
| Precision counting every flag that is not a planted alteration as a false alarm | 92.0% | 86.7% | 9.1% |
| Natural misquotes caught (development / held-out) | 1 / 28, 0 / 12 | 1 / 28, 0 / 12 | 20 / 28, 4 / 12 |

For comparison, the October milestone (this report as first written): quoted-only 52.5% recall at 100% precision; quoted + unquoted 90.0% recall at 94.7% precision with 65 flags on passages not in the key.

- **The simple setting is the low-false-alarm detector.** It finds every altered quote but one and flags almost nothing else, because unquoted passages are flagged only for words appended where a source clause ends. It is the setting to use when reporting planted-quote performance.
- **The full setting finds natural misquotes, at a review cost.** It adds rules for changed meaning words, dropped exceptions and changed cross-references. They catch misquotes the drafting model made on its own, which the benchmark does not count as planted. They also flag 363 passages that are not in the key. A 30-flag sample read against the v2 labeling rule judged about 40% real, mostly one pattern (see [Natural misquotes](#natural-misquotes)). That estimate is mine, not an independent reviewer's.
- **The checker itself is accurate.** Every faithful quote in quote marks matches at the exact or normalized tier, and every altered quote in quote marks falls through to the fuzzy tier.
- **Benchmark caveat:** 35 of the 40 planted alterations are the same appended phrase, "under all circumstances". These numbers will likely overstate performance on real alterations. See [Benchmark caveat](#benchmark-caveat).

## Method

The pipeline has five stages:

```
document ──► 1. extract passages ──► 2. look up source text ──► 3. compare ──► 4. grade differences ──► flag or not
              (quoted + unquoted)     (cited source, then          (tiered)       (severity)
                                       whole-corpus search)
```

### 1. Extract passages

- **Quoted passages** (`quote_extractor.py`). This stage takes text between straight or curly quote marks, at least 3 words long, and skips defined-term labels like `(hereinafter "Petitioner")`. Each quote gets a ranked list of candidate citations (`candidate_citations`, at most 6): the closest one before it in the paragraph, then citations after the quote (`"..." AS 25.20.060(b).`), then other earlier ones, then ones in the previous paragraph. The checker tries them in order.
- **Unquoted passages** (`unquoted_passages.py`). Drafts often copy statute text straight into a sentence without quote marks. For each paragraph, this stage aligns the paragraph's words against the source text of every authority cited in that paragraph or the one before it. Any run of 8 or more words that appears verbatim, in order, in the source is a passage. A passage can be flagged by five rules:
  - **append:** the run reaches the end of a source clause and the draft adds 1–4 words before its own punctuation. A trailing citation does not count as added words, and a period inside a citation (`25.20.060`) does not end a clause.
  - **boundary:** a meaning word (a limit such as "only", a negation, "may", or a quantifier such as "any" or "each") just before the run has no counterpart on the other side. Limit words are looked for 3 words back, other meaning words 2.
  - **gap:** two runs of 4 or more words separated by 1–3 words whose meaning words differ.
  - **omission:** the run ends where the source goes on with an exception word ("except", "unless", "provided") and the draft stops there. The passage carries the dropped text as evidence.
  - **reference:** the run stops inside a citation and the draft cites a different one, unless the draft started a new sentence first.

  `--simple` keeps only append. `scripts/evaluate_quotes.py` turns all five on by default; `extract_passages` itself leaves boundary, gap, omission and reference **off** by default, because the document-risk score calls it and its false alarms on clean documents went from 1 to 11 with them on.
- **Paragraphs under a fabricated citation.** When a paragraph (or the nearest non-blank paragraph above it) cites an authority with no corpus text, the real source is unknown, so the corpus is searched for the sources the paragraph shares a verbatim-length stretch with.

### 2. Look up source text

`source_lookup.py` maps any citation spelling (`AS 25.24.160(a)(4)`, `Civil Rule 90.3(a)`, `Rule 90.3`, `Alaska R. Evid. 505(b)`) to the full text of that section or rule. It handles three corpus quirks:

- repealed statutes have the string `"None"` as their text
- civil rules are stored one record per subrule and are joined into one text
- evidence-rule commentary records are skipped

PDF line breaks are collapsed. If no candidate citation gives usable text (the cited authority is fabricated, or no citation was attached), `source_search.py` searches a word-trigram index of every statute and rule for the one that contains at least 70% of the quote's trigrams, and the checker judges the quote against that source. Trigram search only proposes a source; the checker still decides.

### 3. Compare (tiered)

`quote_fidelity.check_quote` tries each tier in order and stops at the first that decides:

| Tier | Test | Verdict |
|---|---|---|
| exact | Quote is a substring of the source | faithful |
| normalized | Match after ignoring case, punctuation, curly quotes, list markers like `(1)`, and whitespace. Ellipses and `[brackets]` split the quote into pieces that must appear in order. | faithful |
| fuzzy | Score (0–100) the quote against the closest stretch of the source (rapidfuzz) | altered if 70 ≤ score < 100 |
| unrelated | Fuzzy score below 70: the quote is not from this source (testimony, wrong citation) | not judged |
| no_source | Citation missing or not in the corpus, and the corpus search found nothing | not judged |

The fuzzy score compares the whole quote against the closest window of source text. It deliberately does not use rapidfuzz's `partial_ratio` score directly. That score is 100 when the quote is longer than the source and contains it, so it would miss words added to a short source. An omission passage is word for word from the source, so it would pass these tiers; it is flagged directly (`omission_result`).

### 4. Grade the differences

`quote_diff.py` aligns a flagged passage with the stretch of source it was compared to and lists each difference (`added`, `omitted`, `changed`) with a severity. A passage takes the severity of its worst difference.

| Severity | Meaning | Example |
|---|---|---|
| high | touches a limit word, negation, "may", quantifier, number, exception word or custody qualifier (`sole`, `primary`, `joint`, `shared`, `exclusive`) | "under all circumstances" added; a dropped "except that ..." |
| medium | other content words added, left out or changed | a dropped "mental" |
| low | function words only | "the child" to "a child" |
| immaterial | wording only | shall/must/will, is/are, singular or plural, "ten" for "10" |

`--min-severity high` flags only passages whose worst difference is high. On the benchmark it removes 51 flags and 1 false positive with no loss in planted recall, natural misquotes or the v2 set. The custody qualifier words were added by hand after two planted rows ("primary" changed to "sole") graded only medium, so that result is in-sample.

## Threshold analysis

The tiers alone almost separate the classes. In both modes, **every faithful quote in quote marks matched at the exact or normalized tier**, and every altered quote in quote marks fell through to fuzzy. That leaves two settings to choose: the threshold (the score needed to count as faithful) and the floor (below it, a quote is "unrelated" rather than altered). These sweeps are on quoted passages only (`--quoted-only`), re-run on the current code.

### Threshold: 100

| Threshold | Altered caught (of 27) | False alarms (key) | False alarms (not in key) |
|---|---|---|---|
| 90 | 9 | 0 | 19 |
| 95 | 17 | 0 | 19 |
| 98 | 22 | 0 | 20 |
| **100** | **23** | **0** | **20** |

- **Raising the threshold costs almost nothing.** No faithful quote reaches the fuzzy tier, so there is no faithful quote to protect by setting it lower.
- **The meaningful alterations score highest.** The October analysis found the five word-level edits at 95.6–99.0, because changing one word in a long quote changes few characters. A threshold of 95 misses 6 of the 23 caught at 100; since the five word-level edits score above 95, they are among them. The appended-phrase alterations score 79–93.
- A threshold of 100 means "no clean match = altered".

### Floor: 70

At a threshold of 100, most false alarms on passages not in the answer key are **testimony or wrong-statute quotes**, for example "make Ashley regret it" attached to AS 18.66.100. They score 49–67 against the attached statute and would be flagged at any threshold. Altered quotes score 79 or higher, because they are the real text with a few words changed:

```
not from this source   49.5 ─────────── 66.7
altered quotes                              79.2 ───────────────────── 99.0
                                      ↑ floor = 70
```

Floor sweep, quoted passages only, threshold 100:

| Floor | Altered caught (of 27) | False alarms (not in key) |
|---|---|---|
| 0 (none) | 23 | 20 |
| 60 | 23 | 3 |
| **70** | **23** | **1** |
| 80 | 22 | 1 |
| 85 | 20 | 1 |

Any floor from 70 to 75 gives the same result. At 80 the lowest-scoring altered quote (79.2) starts to be lost. **Caveat:** the gap between 67 and 79 comes from a sample of altered quotes. Treat 70 as a starting point to re-check on new data, not a proven boundary.

Both settings live in `quote_fidelity.py` (`FUZZY_THRESHOLD`, `UNRELATED_BELOW`). `scripts/sweep_threshold.py` reproduces the full tables for the current results. `scripts/kfold_quotes.py` runs a cross-validation of the other settings (see [Limitations](#limitations-and-next-steps)).

## Results

### Extraction coverage

| | Quoted only | Quoted + unquoted (simple) | Quoted + unquoted (full) |
|---|---|---|---|
| Altered quotes found | 27 / 40 (68%) | 40 / 40 (100%) | 40 / 40 (100%) |
| Faithful quotes found | 100 / 122 (82%) | 119 / 122 (98%) | 120 / 122 (98%) |
| Of which unquoted (altered / faithful) | 0 / 0 | 17 / 19 | 17 / 20 |

Quoted-only extraction rose from 23 of 40 altered quotes in October to 27. Three changes contribute: looking after the quote for its citation, searching the corpus when the cited authority has no text, and the scoring script now pairing key rows with extracted passages by word overlap when exact containment fails. I have not separated how much each added. Adding unquoted passages recovers the rest.

### Fidelity (threshold 100, floor 70)

| | Precision | Recall | F1 | TP | FP | FN | TN |
|---|---|---|---|---|---|---|---|
| Quoted only, checker (127 extracted) | 100.0% | 85.2% | 92.0% | 23 | 0 | 4 | 100 |
| Quoted only, end to end (162) | 100.0% | 57.5% | 73.0% | 23 | 0 | 17 | 122 |
| Simple, checker (159 extracted) | 100.0% | 97.5% | 98.7% | 39 | 0 | 1 | 119 |
| **Simple, end to end (162)** | **100.0%** | **97.5%** | **98.7%** | 39 | 0 | 1 | 122 |
| Full, high only, checker (160) | 95.1% | 97.5% | 96.3% | 39 | 2 | 1 | 118 |
| **Full, high only, end to end (162)** | **95.1%** | **97.5%** | **96.3%** | 39 | 2 | 1 | 120 |
| Full, every flag, end to end (162) | 92.9% | 97.5% | 95.1% | 39 | 3 | 1 | 119 |

By tier, extracted answer-key passages in the full setting:

| Tier | n | Altered | Faithful |
|---|---|---|---|
| exact | 45 | 1 | 44 |
| normalized | 73 | 0 | 73 |
| fuzzy | 40 | 38 | 2 |

### Remaining errors

**Altered quotes missed (1, in the simple and full settings):** `doc-0170` (`Civil Rule 90.3(a)`). The passage is extracted, but the verbatim run stops before the appended phrase, so the passage matches the source exactly. Why it stops there is not yet established.

**Altered quotes extracted but not flagged, quoted-only (4):** `doc-0034`, `doc-0047`, `doc-0067` and `doc-0099`. Each was paired with a quoted passage that matches its source at the exact or normalized tier, so nothing is flagged. I have not investigated why.

**Faithful quotes flagged in the full setting (2 at high severity, 3 at any severity):**

- `doc-0112` (`AS 25.24.150(c)(5)`), by the omission rule. The quote drops the domestic-violence exception from the "close and continuing relationship" factor. The benchmark key predates the v2 labeling rule that counts that as a misquote, so I read this as a labeling mismatch, not a detector error.
- `doc-0132` (`Civil Rule 65(e)`), by the gap rule: "to issue" against the source's "may issue".
- `doc-0013` (`Civil Rule 90.3(a)(1)`), at medium severity only, by the append rule: "certain enumerated" for "mandatory".

**Faithful quotes not paired with any passage (2):** `doc-0049` (`Alaska R. Evid. 706(a)`, where the document cites the planted fabricated `Alaska R. Evid. 930(a)` instead) and `doc-0135` (`Civil Rule 65(e)`). The simple setting also misses `doc-0132`.

**Flags on passages not in the answer key:** quoted-only 1, simple 5, full 363 at high severity (414 at any severity).

- **Simple (5):** all `append`, ordinary prose after a copied clause or a list item rewritten in the draft's own words.
- **Full, by rule at high severity:** omission 162, boundary 141, gap 43, append 9, reference 8. These are not scored: the key is a sample, not an inventory.

## Natural misquotes

The drafting model sometimes changes source wording on its own. The key labels 40 such rows (`planted: false`) in the benchmark: 28 development rows, which the meaning-word rules were built from, and 12 held out by source citation. They are reported separately from the planted score.

| | Development | Held-out | v2 practice set (11 rows) |
|---|---|---|---|
| Quoted only | 1 / 28 | 0 / 12 | 0 / 11 |
| Simple | 1 / 28 | 0 / 12 | 0 / 11 |
| **Full** | **20 / 28 (71%)** | **4 / 12 (33%)** | **3 / 11** |

- **The held-out figure is the honest one,** and it is low. The development gain is partly what the rules were built to catch. The v2 set was opened before most rules were built, so that column is a development result.
- **What the 16 natural-misquote sources look like.** Most misses are a replaced qualifier ("unmarried 18-year-old" written as "minor") or a dropped "only" far from a copied run. Rewritten clauses read more like paraphrase than a changed word.
- **A review of 30 random high-severity flags not in the key**, judged against the v2 labeling rule (copied text is a misquote when it drops a condition or exception the statute attaches to that sentence; wording and paraphrase are not): about 40% real. Omission 10 of 12, boundary 2 of 8, gap 0 of 5, append 0 of 5. Ten of the twelve real omissions were one factor, "close and continuing relationship", losing its domestic-violence exception. These were my labels, not an independent reviewer's. Four defects the review found in the full rules are listed in `improvement.md` section 4.2 and are not yet fixed.

## Benchmark caveat

The planted alterations are not diverse:

| Alteration | Count |
|---|---|
| "under all circumstances" appended | 35 |
| `primary` → `sole` | 2 |
| `shall` → `may` | 2 |
| `not` deleted | 1 |

- **A detector that searched for the phrase "under all circumstances" would score very well and generalize to nothing.** No rule in this module looks for that phrase or any other specific wording. The appended phrase is caught because "all" is a meaning word.
- **The simple setting's 100% precision and 97.5% recall mostly reflect that the append rule suits this benchmark,** since appended words are 35 of the 40 planted alterations.
- **The 5 word-level edits are the best evidence of generalization.** All 5 are caught, but all 5 are in quote marks.
- **Tuning is in-sample.** Settings were chosen while looking at the whole benchmark. A 5-fold cross-validation over 18 settings (`scripts/kfold_quotes.py`) found the hand-picked setting does as well as one chosen on training folds (F1 96.3% against 95.3%), and that the planted score barely depends on these settings (95.0%–96.3% F1). With 8 planted quotes per fold, a single quote moves a fold's recall by 12.5 points. The rules were written after seeing all 200 documents, so cross-validation measures sensitivity, not performance on a new document set.

## Semantic tier: not implemented

The plan included a sentence-transformers similarity tier after fuzzy. It was left out:

- **Planted alterations barely change a sentence's embedding.** Appending "under all circumstances" or swapping `shall` for `may` leaves an altered quote almost identical to its source in embedding space. That near-identity is what makes these alterations dangerous, and it would push a semantic score toward "faithful".
- **No faithful quote needs rescuing.** Every faithful quote in quote marks already matches at the exact or normalized tier, so a looser semantic test has nothing to recover.

A semantic model could help with the unquoted-passage false alarms, by telling a drafter's own continuation apart from an inserted qualifier. That would be a classifier over the added words, not a similarity tier.

## Recommendation

1. **Quoted-passage flags: report as altered quotes.** 100% precision on the answer key.
2. **For comparing planted-quote performance, use the simple setting at high severity.** 100% precision and 97.5% recall on the key, 5 flags outside it.
3. **For finding unplanted misquotes, use the full setting as a review queue, not a verdict.** Report its flags as "possible alteration, review the difference shown", highest severity first, and expect roughly 40% of them to be real by the v2 rule.
4. **Reports of fidelity results should state the benchmark caveat** and say which setting produced the numbers.

## Limitations and next steps

- **Pinpoints are ignored.** A quote cited to `AS 25.24.150(c)` is checked against all of section 150. The check confirms a quote is in the section, not that it is in the cited subsection.
- **Heavily rewritten alterations go unjudged.** An altered quote scoring under 70 would be labeled "unrelated" rather than altered. No planted alteration comes close (the lowest is 79.2).
- **Known defects in the full rules, not fixed:** "provided in" is read as an exception; "authorizes/permits ... to" is not read as "may"; "each" for "the" is flagged; a changed citation to a section that does not exist is flagged although the fabricated-citation stage already reports it. Details in `improvement.md` section 4.2.
- **Review precision is estimated, not measured,** from one 30-flag sample labeled by the author of the rules. An independent reviewer should replace it.
- **No clean test data.** The benchmark and the v2 set have both been used for development. A new document set, kept unopened until the rules are frozen, is the only way to get a held-out result.
- **Case-law quotes are out of scope.** Every answer-key quote is from a statute or rule.

## Reproducing

```bash
source .venv/bin/activate
pytest                                         # 177 tests (whole suite)
python scripts/evaluate_quotes.py              # quoted + unquoted, full rules; writes data/quote-fidelity-results.json
python scripts/evaluate_quotes.py --simple --min-severity high   # the low-false-alarm setting
python scripts/evaluate_quotes.py --quoted-only
python scripts/sweep_threshold.py              # threshold and floor sweeps over the saved results
python scripts/kfold_quotes.py --cache runs.json   # 5-fold check of the settings (about 5 minutes the first time)
```

`evaluate_quotes.py` also takes `--min-severity {low,medium,high}`, `--single-citation`, `--no-corpus-search`, `--exact-pairing`, `--no-omissions` and `--no-references` to turn individual pieces off.

**Code:**

| File | Role |
|---|---|
| `src/citation_extractor/quote_extractor.py` | Extract quoted passages and their candidate citations |
| `src/citation_extractor/unquoted_passages.py` | Extract unquoted passages (append, boundary, gap, omission, reference rules) |
| `src/citation_extractor/source_lookup.py` | Look up source text |
| `src/citation_extractor/source_search.py` | Try several citations; corpus-wide trigram search |
| `src/citation_extractor/quote_fidelity.py` | Compare quote to source |
| `src/citation_extractor/quote_diff.py` | List the differences and grade their severity |
| `scripts/evaluate_quotes.py`, `scripts/sweep_threshold.py`, `scripts/kfold_quotes.py` | Scoring, threshold sweeps, cross-validation |
| `tests/test_quote_extractor.py`, `test_source_lookup.py`, `test_source_search.py`, `test_quote_fidelity.py`, `test_quote_diff.py`, `test_unquoted_passages.py` | Unit tests |
