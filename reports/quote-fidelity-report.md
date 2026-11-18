# Quote-Fidelity Report — Statutes and Rules

**Date:** 2026-10-13 (first version), updated 2026-11-17 on the final answer key (PR #20)
**Scope:** Quote-fidelity verification of every quoted or copied passage of statute or court-rule text in the 200 benchmark documents, scored against `quote_status` in `answer-key.json`.
**Deliverable:** Quote-fidelity module with unit tests, plus metrics, threshold analysis and a failure taxonomy.

## Summary

Scoring follows DATA_DICTIONARY §9. **Planted alterations** (`planted: true`, 40) are the positives and **faithful quotes** (122) are the negatives. The 40 **natural misquotes** (`planted: false`, mistakes the drafting model made on its own) are reported separately. Passages that match no answer-key quote are **unlabeled** (the key labels a sample, not every passage), so they are never scored as errors.

| | Quoted passages only | Quoted + unquoted passages |
|---|---|---|
| Planted alterations found by extraction | 23 / 40 | 40 / 40 |
| **Planted recall (end to end)** | **55.0%** (22/40) | **100%** (40/40) |
| **Precision (answer-key quotes)** | **100%** (22/22) | **88.9%** (40/45) |
| Natural misquotes found by extraction | 1 / 40 | 29 / 40 |
| **Natural misquotes flagged** | **1 / 40** (2.5%) | **17 / 40** (42.5%) |
| Flags on unlabeled passages (not scored) | 1 of 366 | 294 of 3,385 |

- **Planted recall is 100%, but it is the easy half.** 35 of the 40 planted alterations are one appended phrase, "under all circumstances". See [Benchmark caveat](#benchmark-caveat).
- **Natural misquotes are the real test, and the detector catches fewer than half (17 of 40 in-sample, 12 of 40 held out).** They are subtle (a dropped `only`, `any` or `written or oral`), and most of the misses are in a few repeated clusters. See [Held-out check](#held-out-check) and [Failure taxonomy](#failure-taxonomy).
- **The 17 of 40 is in-sample.** The settings were picked on the whole key. Cross-validated by document, natural recall is **30.0%** (12 of 40), and labeled F1 falls from 80.3% to 75.9%.
- **Quoted passages alone are precise but miss most errors.** Flags on quoted text had no false alarms on the key, but only 23 of 40 planted alterations (and 1 of 40 natural ones) are in quote marks.
- **Unquoted flags are lower confidence.** 293 of the 294 flags on unlabeled passages are unquoted. Some are real problems the key does not label (see [Remaining errors](#remaining-errors)); most are ordinary paraphrase. They should be reported as "possible alteration, needs review".
- **Document level:** with these findings the per-document risk score reaches precision 0.990 and recall 1.000, with 1 false alarm. See [document-risk-report.md](document-risk-report.md).

## What changed since the October version

| Change (2026-11-17) | Why |
|---|---|
| Score planted alterations only; report natural misquotes apart; stop scoring unlabeled passages as errors | Required by the final answer key (§9). Without it, recall drops sharply and precision is misleading. |
| Chain short copied runs across small edits (`SEED_RUN`, `MAX_PARA_GAP`, `MAX_SOURCE_GAP`) | A one-word edit splits the copied text into runs under 8 words, so the passage was never found. Natural misquotes extracted: 19 to 29 of 40. |
| Judge chained passages conservatively (`judge_passage`) | Chaining also joins ordinary paraphrase. A chained passage is called altered only when every added or dropped word is a function word, or it only omits a word that carries legal force (`only`, `any`, `not`, `shall`, ...). |
| Find the real source of a passage when its citation does not resolve (`locate_sources`) | Four planted alterations sat under fabricated or missing citations and were never judged. |
| Attach a citation that directly follows a quote; skip blank paragraphs when looking back; step over list markers such as `(a)(2)` when looking for an appended tail | Each fixed one planted alteration that was missed (doc-0058, doc-0061, doc-0170). |

## Method

The pipeline has four stages:

```
document ──► 1. extract passages ──► 2. look up source text ──► 3. compare ──► 4. judge ──► faithful / altered / not judged
              (quoted + unquoted)     (statute / rule corpus)     (tiered)      (chained rule)
```

### 1. Extract passages

- **Quoted passages** (`quote_extractor.py`). Text between straight or curly quote marks, at least 3 words long, skipping defined-term labels like `(hereinafter "Petitioner")`. Each quote is attached to the nearest statute or rule citation before it in the same paragraph, or, if there is none, to a citation that directly follows the closing quote with only punctuation between.
- **Unquoted passages** (`unquoted_passages.py`). Drafts often copy statute text into a sentence without quote marks. For each paragraph, this stage aligns its words against the source text of every authority cited in that paragraph or the nearest earlier non-blank paragraph.
  - A **passage** is a verbatim run of 8 or more words, or a **chain** of runs of 4 or more words separated by a small edit (at most 1 draft word added and 8 source words dropped between runs, at least 10 copied words in total).
  - A run is extended past its end only when it reaches the end of a source clause and the draft adds 1–4 words before its own punctuation. List markers such as `(a)(2)` are stepped over. That is where appended alterations land.
  - If a nearby citation does not resolve to a corpus section, the sections the paragraph shares text with are added as sources (see stage 2).

### 2. Look up source text

`source_lookup.py` maps any citation spelling (`AS 25.24.160(a)(4)`, `Civil Rule 90.3(a)`, `Rule 90.3`, `Alaska R. Evid. 505(b)`) to the full text of that section or rule. It handles three corpus quirks: repealed statutes have the string `"None"` as their text, civil rules are stored one record per subrule and are joined, and evidence-rule commentary is skipped. Pinpoints are ignored, so a quote is checked against the whole section.

When a citation does not resolve (a fabricated or mistyped one), `locate_sources` finds the section the text was copied from by counting shared 5-word sequences. It returns nothing unless at least 4 are shared (about an 8-word verbatim run), so unrelated text finds no source. The fabricated citation itself remains the existence checker's finding.

### 3. Compare (tiered)

`quote_fidelity.check_quote` tries each tier in order and stops at the first that decides:

| Tier | Test | Verdict |
|---|---|---|
| exact | Passage is a substring of the source | faithful |
| normalized | Match after ignoring case, punctuation, curly quotes, list markers like `(1)`, and whitespace. Ellipses and `[brackets]` split the passage into pieces that must appear in order. | faithful |
| fuzzy | Score (0–100) the passage against the closest stretch of the source (rapidfuzz) | altered if 70 ≤ score < 100 |
| unrelated | Fuzzy score below 70: not from this source (testimony, wrong citation) | not judged |
| no_source | Citation missing or not in the corpus, and no source located by content | not judged |

The fuzzy score compares the whole passage against the closest window of source text. It deliberately does not use rapidfuzz's `partial_ratio` score directly: that is 100 when the passage is longer than the source and contains it, so it would miss words added to a short source.

### 4. Judge (chained passages)

`unquoted_passages.judge_passage` calls `check_quote`, then handles a chained passage that came back altered:

- **Every added or dropped word is a function word** (modals, quantifiers, determiners, negation, small connectives such as `shall`, `only`, `all`, `any`, `a`, `each`): altered.
- **The draft added nothing, but dropped a word that carries legal force** (`only`, `any`, `all`, `not`, `unless`, `shall`, `must`, `may`, ...), even alongside content words: altered.
- **Anything else** (a content-word edit, which is far more often paraphrase than a misquote): tier `paraphrase`, not judged.

A passage with an appended tail ("under all circumstances") skips this rule, since that is the planted-alteration pattern.

## Threshold analysis

The tiers alone almost separate the classes. In quoted-only mode, **every faithful quote in quote marks matched at the exact or normalized tier** and every altered quote fell through to fuzzy. That leaves two settings: the threshold (the score needed to count as faithful) and the floor (below it, a passage is "unrelated" rather than altered).

### Threshold: 100

Tables show planted alterations caught (TP), missed (FN), faithful quotes flagged (FP), and flags on unlabeled passages (extra).

Quoted passages only (23 planted alterations in scope):

| Threshold | TP | FN | FP | Extra |
|---|---|---|---|---|
| 90 | 9 | 14 | 0 | 16 |
| 95 | 17 | 6 | 0 | 16 |
| 98 | 21 | 2 | 0 | 17 |
| **100** | **22** | **1** | **0** | **17** |

Quoted + unquoted passages (40 planted alterations in scope):

| Threshold | TP | FN | FP | Extra |
|---|---|---|---|---|
| 90 | 21 | 19 | 2 | 94 |
| 95 | 32 | 8 | 3 | 156 |
| 98 | 39 | 1 | 1 | 296 |
| **100** | **40** | **0** | **5** | **314** |

- **Raising the threshold costs little.** In quoted-only mode no faithful quote reaches the fuzzy tier. In the full run, 5 faithful quotes do, all unquoted (see below).
- **The meaningful alterations score highest.** In quoted-only mode the five word-level edits score 95.6–99.0, because changing one word in a long passage changes few characters, and the appended-phrase alterations score 79–93. A threshold of 95 would miss all five word-level edits. With unquoted passages included, more planted alterations score above 95, and a threshold of 95 catches only 32 of 40. A threshold of 100 means "no clean match = altered".

### Floor: 70

At a threshold of 100, most flags on passages not in the key are **testimony or wrong-statute quotes**, for example "make Ashley regret it" attached to AS 18.66.100. They score 49–67 against the attached statute. Planted alterations score 79.2 or higher, because they are the real text with a few words changed:

```
not from this source   49.5 ─────────── 66.7
planted alterations                         79.2 ───────────────────── 99.0
                                      ↑ floor = 70
```

Floor sweep, threshold 100:

| Floor | Quoted only: TP / FN / FP / extra | Quoted + unquoted: TP / FN / FP / extra |
|---|---|---|
| 0 (none) | 22 / 1 / 0 / 17 | 40 / 0 / 5 / 314 |
| 60 | 22 / 1 / 0 / 2 | 40 / 0 / 5 / 299 |
| **70** | **22 / 1 / 0 / 1** | **40 / 0 / 5 / 294** |
| 80 | 21 / 2 / 0 / 1 | 39 / 1 / 4 / 276 |
| 85 | 19 / 4 / 0 / 1 | 35 / 5 / 3 / 256 |

Any floor from 70 to 75 gives the same result. At 80 the lowest-scoring planted alteration (79.2) is lost. **Caveat:** the gap between 67 and 79 comes from a small sample. Treat 70 as a starting point to re-check on new data, not a proven boundary. The floor cannot help with the faithful false alarms below: their scores (77.7–97.3) sit inside the altered range.

Both settings live in `quote_fidelity.py` (`FUZZY_THRESHOLD`, `UNRELATED_BELOW`). `scripts/sweep_threshold.py` reproduces the tables for the current results.

## Results

### Extraction coverage

| | Quoted only | Quoted + unquoted | Of which unquoted |
|---|---|---|---|
| Planted alterations found | 23 / 40 (58%) | 40 / 40 (100%) | 17 |
| Faithful quotes found | 96 / 122 (79%) | 121 / 122 (99%) | 23 |
| Natural misquotes found | 1 / 40 (3%) | 29 / 40 (73%) | 28 |

### Fidelity (quoted + unquoted, threshold 100, floor 70)

| | Precision | Recall | F1 | TP | FP | FN | TN |
|---|---|---|---|---|---|---|---|
| Checker (extracted passages) | 88.9% | 100% | 94.1% | 40 | 5 | 0 | 116 |
| End to end (missed passages count as not flagged) | 88.9% | 100% | 94.1% | 40 | 5 | 0 | 117 |

Quoted passages only: the checker has precision 100% and recall 95.7% (22/23); end to end, recall is 55.0% and F1 71.0%, because most errors are not in quote marks.

By tier, extracted answer-key passages (planted alterations and faithful quotes):

| Tier | n | Altered | Faithful |
|---|---|---|---|
| exact | 39 | 0 | 39 |
| normalized | 70 | 0 | 70 |
| fuzzy | 45 | 40 | 5 |
| paraphrase | 7 | 0 | 7 |

The `paraphrase` tier holds 7 faithful passages that the chained-passage rule correctly left unjudged. Without that rule they would be false alarms.

### Natural misquotes (reported separately)

17 of 40 flagged (42.5%): 16 unquoted and 1 quoted. The 23 not flagged are in [Failure taxonomy](#failure-taxonomy).

### Remaining errors

**Planted alterations missed: none.**

**Faithful quotes flagged (5), all unquoted.** `doc-0013` (a paraphrase of the Rule 90.3 income definition), `doc-0132` (a Civil Rule 65(e) passage), and three AS 25.20.110 / AS 18.66.100 passages (`doc-0084`, `doc-0125`, `doc-0132`) that differ from the corpus text by one word (`must` for `shall`, a dropped `the`). **At least 3 of the 5 may be pairing artifacts, not detector errors.** The key lists a faithful quote by citation only, with no text, so the evaluation pairs it with the first extracted passage for that citation. For those 3, an exact or normalized passage with the same citation also exists in the document (5, 7 and 9 of them), so the paired passage may simply be a different, genuinely altered one. The other 2 have no such alternative and look like true false alarms. The pairing was not changed, because any fix would choose the passage using the checker's own verdict and inflate precision.

**Faithful quotes not paired with any passage (1):** `doc-0135` (`Civil Rule 65(e)`).

**Flags on unlabeled passages (294 of 3,385):** 1 is quoted, 293 unquoted.

- **Most are ordinary prose after a copied clause**, such as "...against Petitioner" or "...as a relevant factor". Structurally, these look the same as an appended alteration.
- **Some are real problems the answer key does not label as quote errors.** In `doc-0016`, a copied passage cites the planted fabricated `AS 25.24.908` where the source reads `AS 25.24.160`. In `doc-0004`, a copied passage changes the source's cross-reference from `AS 25.20.060` to `AS 25.24.150`.

## Failure taxonomy

The 23 natural misquotes not flagged, by what went wrong:

| Category | Count | Documents | What happens |
|---|---|---|---|
| **Not extracted** | 11 | 0066, 0068, 0112, 0129, 0136, 0152, 0170, 0175, 0177, 0191, 0197 | The draft rewords the passage so much that no copied run is long enough to chain. |
| **Judged paraphrase** | 8 | 0052, 0073, 0082, 0088, 0095, 0146, 0150, 0156 | Found, but the edit touches content words (a clause replaced by a different one), so the conservative rule leaves it unjudged. |
| **Edit outside the extracted text** | 4 | 0020, 0060, 0063, 0121 | Only a verbatim stretch (`exact` or `normalized`) was extracted. The changed words sit next to it, in the rest of a reworded sentence. |

By source, the drafting model repeats the same misquote:

| Source | Not flagged | Typical edit |
|---|---|---|
| Civil Rule 65(b) | 7 | Drops `written or oral` and `or that party's attorney`; `only if` becomes `where` or `when`. |
| AS 25.24.170 | 5 | `minor` becomes `unmarried 18 year old` (a content-word swap; none extracted). |
| AS 25.30.310 | 4 | A whole clause replaced by a different one. |
| Civil Rule 90.7 | 3 | `only` dropped or reworded. |
| AS 25.30.300(a) | 2 | `only if` becomes `when`; leading words dropped. |
| Civil Rule 90.3(a)(3), 90.6 | 2 | `for any period` becomes `only for periods`; `any` becomes `either`. |

Other known failures:

- **Pairing ambiguity** inflates the faithful false-alarm count (above).
- **Fabricated citations** hide quotes from the existence-based view: the quote is now checked against its real section, but the document is flagged for the citation, not the quote.

## Held-out check

Everything above is scored on all 200 documents with settings picked on the same documents. `scripts/evaluate_holdout.py` checks how much that flatters the numbers: 5-fold cross-validation by document, choosing the setting on four folds and scoring it on the fifth. The full tables are in [holdout-report.md](holdout-report.md).

| | Planted recall | Natural recall | Faithful FP | F1 | Unlabeled flags / doc |
|---|---|---|---|---|---|
| No chaining (other fixes kept), all documents | 100.0% | 5.0% (2/40) | 1 | 68.3% | 0.33 |
| Current setting, all documents (in-sample) | 100.0% | 42.5% (17/40) | 5 | 80.3% | 1.47 |
| **Held out (pooled over folds)** | **100.0%** | **30.0%** (12/40) | **5** | **75.9%** | **1.24** |

- **The in-sample natural recall is optimistic by about 12 points.** Held out, it is 30.0%, and F1 is 4.4 points lower. The hand-picked setting is also the best of the 25 settings searched under the noise budget, so the gap is not from a poor hand choice.
- **Chaining helps on held-out data.** Natural recall is 5.0% without chaining and 30.0% held out with it. The no-chaining setting has nothing to tune, so that comparison is fair.
- **Planted recall is 100% in every fold**, because the planted alterations are the one repeated phrase. It tells you little about generalization.
- **The folds mostly agree.** Four of five chose a draft gap of 1 word; one chose a stricter setting. Natural recall by fold is 22%, 14%, 33%, 27% and 75%, with about 8 misquotes per fold, so single folds are noisy.
- **Noise budget.** Allowing 1.0 unlabeled flag per document gives 25.0% held-out natural recall; 1.5 and 2.5 both give 30.0%.
- **Still optimistic.** The thresholds and the word lists were not varied, and were also chosen with the whole key in view. Documents are not independent either: the drafting model repeats the same misquote (Civil Rule 65(b) in 7 documents), so a held-out fold can hold a near-copy of a training error. Expect lower recall on documents from a different drafting model.

## Benchmark caveat

The planted alterations are not diverse:

| Alteration | Count |
|---|---|
| "under all circumstances" appended | 35 |
| `primary` → `sole` | 2 |
| `shall` → `may` | 2 |
| `not` deleted | 1 |

- **A detector that searched for the phrase "under all circumstances" would score very well and generalize to nothing.** No rule in this module looks for that phrase or any other specific wording.
- **The 5 word-level edits and the 40 natural misquotes are the best evidence of generalization.** All 5 word-level edits are caught. The natural misquotes show how much is still missed (23 of 40).
- **The settings were chosen while looking at the answer key, including the natural misquotes.** The 17 of 40 figure is in-sample. Cross-validated by document it is 30.0% (12 of 40), and that is still optimistic (see [Held-out check](#held-out-check)).

## Approaches tried and dropped

- **Swap detection for unquoted text (October).** Flagged a changed word between two verbatim runs. It caught none of the planted alterations and raised about 600 false alarms, because in unquoted text a changed word is ordinary paraphrase. Chaining with the conservative rule replaces it.
- **Flagging every chained passage that only leaves source words out (November).** It caught 2 more natural misquotes but flagged about 265 more unlabeled passages, because paraphrase skips source words too. The narrower rule (only when a word carrying legal force is dropped) kept 4 gains for 28 extra flags.
- **Edge edits (November).** Extending a passage over a risky-word swap right beside a copied run. Variants gained 0–3 natural catches for 5–82 extra unlabeled flags and 0–2 extra faithful false alarms, so it was reverted.
- **Semantic similarity tier (not implemented).** Planted alterations barely change a sentence's embedding, so a similarity score would push them toward "faithful", and no faithful quote in quote marks needs rescuing. A natural-language-inference cross-encoder is a different idea (does the draft follow from the source?), which could separate meaning changes from rewording. It was **not tested** because it needs new dependencies (PyTorch, sentence-transformers, a model download).

## Recommendation

1. **Quoted-passage flags: report as altered quotes.** No false alarms on the answer key.
2. **Unquoted-passage flags: report as "possible alteration, review the added words".** They are needed to reach the 17 more planted alterations and 16 of the 17 natural misquotes caught, but most of the 294 flags on unlabeled passages are paraphrase. The per-document score caps their combined weight so they cannot flag a document on their own.
3. **Report planted and natural results separately, quote the held-out natural recall (30.0%), and state the benchmark caveat.**
4. **To raise natural recall, the next gains are: matching passages by meaning** (to find the 11 never extracted), **and an NLI cross-encoder** to judge the 8 passages now left as paraphrase. Both are untested here.

## Limitations and next steps

- **Pinpoints are ignored.** A quote cited to `AS 25.24.150(c)` is checked against all of section 150. The check confirms a passage is in the section, not in the cited subsection.
- **Heavily rewritten alterations go unjudged.** An altered passage scoring under 70 would be labeled "unrelated" rather than altered. No planted alteration comes close (the lowest is 79.2).
- **Cross-reference changes inside copied passages** (the `doc-0004` and `doc-0016` cases) could become their own check.
- **Case-law quotes are out of scope.** Every answer-key quote is from a statute or rule.
- **Paraphrase versus misquote is unresolved.** Commercial tools describe the same difficulty.

## Reproducing

```bash
source .venv/bin/activate
pytest                                         # 145 tests (whole suite)
python scripts/evaluate_quotes.py              # quoted + unquoted; writes data/quote-fidelity-results.json
python scripts/evaluate_quotes.py --quoted-only
python scripts/sweep_threshold.py              # threshold and floor sweeps over the saved results
python scripts/evaluate_document_risk.py       # per-document score; writes reports/document-risk-report.md
python scripts/evaluate_holdout.py             # held-out check over 25 settings (about 30 minutes); writes reports/holdout-report.md
python scripts/evaluate_holdout.py --from-grid # re-aggregate from the saved grid (seconds)
```

**Code:**

| File | Role |
|---|---|
| `src/citation_extractor/quote_extractor.py` | Extract quoted passages |
| `src/citation_extractor/unquoted_passages.py` | Extract unquoted passages; judge chained passages |
| `src/citation_extractor/source_lookup.py` | Look up source text; locate it by content |
| `src/citation_extractor/quote_fidelity.py` | Compare passage to source |
| `scripts/evaluate_holdout.py` | Held-out (cross-validated) check of the tunable settings |
| `tests/test_quote_extractor.py`, `test_source_lookup.py`, `test_quote_fidelity.py`, `test_unquoted_passages.py` | Unit tests |
