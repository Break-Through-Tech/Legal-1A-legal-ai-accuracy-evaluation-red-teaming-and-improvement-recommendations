# Legal AI Accuracy Evaluation, Red-Teaming & Improvement Recommendations

A detector for hallucinated legal citations and misquoted legal text in AI-generated Alaska family-law documents, built for ProSe AI during Break Through Tech AI Studio (Fall 2026).

---

### 👥 **Team Members**

| Name                     | Contribution                                                                                                                                                                  |
|--------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Carolyn Lee              | Quote-fidelity checker (quoted and copied passages), natural-misquote detection, difference severity grading, k-fold evaluation of settings, quote-fidelity report             |
| May Bui                  | Statute and court-rule citation extractor and review, case existence checker, out-of-scope statute handling, per-document hallucination-risk score |
| Abigail Briones Aranda   | Data audit and schema review of the frozen benchmark, statute and court-rule existence checker and its tests                                                                 |
| Sharan Subramanian       | Case-citation extractor and case parser, pytest configuration for the case parser                                                                    |

---

## 🎯 **Project Highlights**

- Built a rule-based detector that finds citations and quoted or copied legal text in a `.docx`, checks them against the Alaska statute, court-rule and case corpus, and combines the findings into a per-document hallucination-risk score.
- **Citation existence:** statutes and court rules scored precision, recall and F1 of 1.0000 against the answer key (2,156 real citations confirmed and 222 fabricated ones caught, with no errors; two out-of-scope citations not scored). Case citations were extracted at 1,172 of 1,172 (recall 1.0000) with fabrication precision, recall and F1 of 1.0000.
- **Document risk:** combining existence and quote findings flags all 103 corrupt documents and 1 of 97 clean ones (precision 0.990, recall 1.000, F1 0.995).
- **Quote fidelity:** on planted altered quotes, the simple setting reaches 100% precision and 97.5% recall; the full setting adds rules that find natural misquotes (changes the drafting model made on its own), 20 of 28 on the development set and 4 of 12 held out.
- Measured honestly: natural misquotes are scored separately from planted ones, with a held-out split, a 5-fold check of the settings, and the benchmark's limits stated alongside the numbers.

---

## 👩🏽‍💻 **Setup and Installation**

```bash
# 1. Clone
git clone https://github.com/Break-Through-Tech/Legal-1A-legal-ai-accuracy-evaluation-red-teaming-and-improvement-recommendations.git
cd Legal-1A-legal-ai-accuracy-evaluation-red-teaming-and-improvement-recommendations

# 2. Environment (Python 3.9 or newer)
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt     # python-docx, rapidfuzz, scikit-learn, pytest

# 3. Check the install
python -m pytest -q tests           # 177 tests
```

**Data.** Everything the code needs is in the repo under `data/`: the frozen benchmark in `data/benchmark/` (200 `.docx` documents, `answer-key.json`, `manifest.json`, `DATA_DICTIONARY.md`), the citation corpus in `data/corpus/`, and a 10-document practice set in `data/practice-v2/`. Do not modify `data/benchmark/`. The scripts read it from fixed paths.

**Run the evaluations** (from the repo root, with the environment active):

```bash
python scripts/extract_all.py                      # case citations -> data/extracted-citations.json (run before evaluate.py)
python scripts/evaluate.py                         # case extraction and existence, scored against the answer key
python scripts/evaluate_statute_rule_existence.py  # statute and court-rule existence -> reports/
python scripts/evaluate_document_risk.py           # per-document risk score -> reports/
python scripts/evaluate_quotes.py                  # quote fidelity, full rules
python scripts/evaluate_quotes.py --simple --min-severity high   # quote fidelity, low-false-alarm setting
python scripts/evaluate_quotes.py --quoted-only    # quote-marked passages only
python scripts/kfold_quotes.py --cache runs.json   # 5-fold check of the quote settings (about 5 minutes the first time)
```

Statute and court-rule extraction can be scored with `PYTHONPATH=src python scripts/run_extractor.py`. To score the practice set, follow the swap instructions in `data/practice-v2/TEAM_README.md` on a separate copy of the repo, and never commit that swap.

**Run the detector** on one document or a folder of documents:

```bash
PYTHONPATH=src python -m citation_extractor data/benchmark/documents/doc-0001.docx      # exits 1 when flagged
PYTHONPATH=src python -m citation_extractor data/benchmark/documents --json > reports.json
```

After `pip install -e .` the same tool is available as `cite-check`. Full command-line and library guide: [`docs/technical-guide.md`](docs/technical-guide.md).

---

## 🏗️ **Project Overview**

This project was done as part of the Break Through Tech AI Program's AI Studio. The host company is **ProSe AI**, a legal technology organization that works to increase access to justice for self-represented litigants in family court. Their tools generate legal documents, and a hallucinated citation or a misquoted statute in one of those documents can cause real harm in a court filing.

**Objective.** Build a detector that measures how often AI-generated Alaska family-law documents contain fabricated citations (references to laws or cases that do not exist) or altered quotes, and report honestly which kinds of errors it catches and which it misses. The project is graded on the quality of the measurement, not on how well the generated documents happen to perform.

**Scope.** A frozen benchmark of 200 AI-generated documents with an answer key, and a fixed corpus of Alaska statutes, court rules and case citations. The lasting deliverable is a reusable quality gate: ProSe AI should be able to re-run the whole detector on a new version of its document generator and get a trustworthy before-and-after comparison.

---

## 📊 **Data Exploration**

- **Benchmark:** 200 AI-generated documents with fictional parties, in five family-law document types (unmarried custody, custody or visitation modification, domestic violence, child support, and divorce with children). 103 are corrupt and 97 are clean. Every corrupt document has at least one planted citation error (a fabricated statute, rule or case, or a wrong reporter), and 40 of them also have an altered quote. The answer key marks every citation as real or fabricated and every sampled quote as faithful or altered.
- **Corpus:** 500 statutes, 155 court rules, 302 evidence rules and 1,255 case records, all public record.
- **Data audit** (`data-audit-summary.md`): confirmed all five benchmark components are present and consistent (200 documents, 200 answer-key records matching the manifest, corpus sizes matching the data dictionary) and recorded corpus quirks the code has to handle, such as repealed statutes stored as the string `"None"` and court rules stored one record per subrule.
- **Assumptions and challenges:**
  - "Clean" means nothing was planted, not that every passage matches its source: the drafting model sometimes changes wording on its own ("natural misquotes").
  - 35 of the 40 planted altered quotes are the same appended phrase, so planted-quote scores can overstate performance on real alterations.
  - Many drafts copy statute text without quote marks, so a checker that reads only quoted text misses 17 of the 40 planted alterations.
  - A 10-document practice set (v2) was added later with a labeling rule for natural misquotes; it has been used for development and is no longer a held-out set.

---

## 🧠 **Model Development**

The detector is rule-based, not a trained model. It runs as a pipeline:

```text
document (.docx)
  1. extract       statute, rule and case citations; quoted passages; unquoted passages copied from a statute
  2. look up       the cited source in the corpus (or search the whole corpus when the cited authority has no text)
  3. check         existence: is the citation in the corpus?   fidelity: does the passage match its source?
  4. grade         how the passage differs, and how much it matters (severity)
  5. score         combine findings into a per-document hallucination-risk score
```

- **Existence checking.** Statutes and court rules are matched to corpus records by normalized section or rule number; cases are matched by reporter citation. Citations outside the corpus's curated scope are reported as out of scope, not guessed.
- **Quote fidelity.** Each passage is compared with its source in tiers: exact, then normalized (ignoring case, punctuation and list markers), then fuzzy (`rapidfuzz`, flagged if the score is at least 70 and below 100). Unquoted passages are found by aligning a paragraph with the sources it cites and keeping verbatim runs of 8 or more words. Five rules flag them: words appended after a copied clause, a changed meaning word (such as "only", "may" or "any") beside or inside a run, a dropped exception, and a changed cross-reference. Each difference is graded high, medium, low or immaterial.
- **Risk score.** Findings are weighted (for example 0.5 for a wrong reporter, 0.8 for an altered quote) and a document is flagged at a threshold of 0.5, favoring recall on fabrications.
- **A semantic-similarity tier was tried on paper and left out:** planted alterations barely move a sentence's embedding, and no faithful quote needed rescuing.
- **Evaluation setup.** Planted quotes and natural misquotes are scored separately. Twelve natural misquotes are held out by source citation, and the rules were built from the other 28. A 5-fold cross-validation over 18 settings checked whether the hand-picked settings were overfit.

How each stage works, plus the known limitations: [`docs/technical-guide.md`](docs/technical-guide.md).

---

## 📈 **Results & Key Findings**

**Existence and risk score** (200 documents):

| Check | Precision | Recall | F1 |
|---|---:|---:|---:|
| Statute and court-rule existence | 1.0000 | 1.0000 | 1.0000 |
| Case extraction and fabrication detection | 1.0000 | 1.0000 | 1.0000 |
| Document risk, existence findings only | 1.000 | 1.000 | 1.000 |
| Document risk, existence plus quote findings | 0.990 | 1.000 | 0.995 |

**Quote fidelity** (40 planted altered quotes, 122 faithful quotes):

| Setting | Precision | Recall | F1 | Natural misquotes (dev / held-out) | Flags not in the key |
|---|---:|---:|---:|---:|---:|
| Quoted passages only | 100% | 57.5% | 73.0% | 1 / 28, 0 / 12 | 1 |
| Simple (`--simple --min-severity high`) | 100% | 97.5% | 98.7% | 1 / 28, 0 / 12 | 5 |
| Full rules (`--min-severity high`) | 95.1% | 97.5% | 96.3% | 20 / 28, 4 / 12 | 363 |

**What the numbers do and do not say**

- Adding unquoted passages is what moves planted recall from 57.5% to 97.5%. The extra rules in the full setting add natural-misquote detection and 363 flagged passages the answer key does not list.
- A 30-flag sample from the full setting, read against the labeling rule by one reviewer (the author of the rules), judged about 40% real, mostly one pattern: the "close and continuing relationship" factor losing its domestic-violence exception. That is an estimate, not an independent review.
- The held-out natural-misquote result (4 of 12) is the honest one; the development result (20 of 28) partly reflects what the rules were built to catch.
- Everything is tuned on the benchmark. Cross-validation found the chosen settings do as well as ones picked on training folds, and that the planted score barely depends on them (95.0% to 96.3% F1 across 18 settings), but one planted quote moves a fold's recall by 12.5 points, so differences of a point or two are noise. Cross-validation measures sensitivity, not performance on new documents.

Details: [`reports/quote-fidelity-report.md`](reports/quote-fidelity-report.md), [`improvement.md`](improvement.md) (the full build log with every intermediate result), and the other files in `reports/`. The end-to-end evaluation scored per DATA_DICTIONARY §9, with the failure taxonomy, is in [`reports/pipeline-evaluation.md`](reports/pipeline-evaluation.md).

---

## 🚀 **Next Steps**

- **Get a clean test.** The benchmark and the v2 practice set have both been used for development. A new document set, kept unopened until the rules are frozen, is the only way to get a true held-out result.
- **Independent review of the flags.** The precision estimate for the full rules rests on one reader. A second reviewer should label a fresh sample.
- **Fix four known defects in the full rules,** listed in `improvement.md` section 4.2: "provided in" read as an exception, "authorizes ... to" not read as "may", "each" for "the" flagged, and changed citations to nonexistent sections flagged twice.
- **Limitations:** a quote cited to a subsection is checked against the whole section; heavily rewritten alterations (similarity under 70) go unjudged; case-law quotes are out of scope because every answer-key quote is from a statute or rule.
- **With more time:** a classifier over the added words to tell a drafter's own continuation from an inserted qualifier, and a package with a simple API and an evaluation notebook so ProSe AI can re-run the detector after the project ends.

---

## 📝 **License**

To be confirmed. The license will be chosen and approved with our Challenge Advisor before the repository is shared; no license file has been added yet.

---

## 📄 **References**

- [Hallucination-Free? Assessing the Reliability of Leading AI Legal Research Tools (Stanford, Journal of Empirical Legal Studies, 2025)](https://dho.stanford.edu/wp-content/uploads/Legal_RAG_Hallucinations.pdf)
- [Stanford HAI summary of the legal hallucination findings](https://hai.stanford.edu/news/ai-trial-legal-models-hallucinate-1-out-6-queries)
- `data/benchmark/DATA_DICTIONARY.md` for the field definitions, label schema and known benchmark limitations

---

## 🙏 **Acknowledgements**

Thank you to our Challenge Advisor, Benjamin Booker, and our AI Studio Coach, Nagalakshmi Pulivarthi, and to ProSe AI for the frozen benchmark, the corpus and the practice set.
