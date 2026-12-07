# Legal 1A: Citation & Quote Hallucination Detector

Break Through Tech AI Studio, Fall 2026 · Host company: ProSeAI

An end-to-end detector for AI-drafted Alaska family-law documents. It flags **fabricated citations**, **wrong-reporter citations**, **altered quotes**, and **possible unquoted alterations**, and measures how well it does so against a frozen, labeled benchmark. The goal is a reusable quality gate that ProSeAI can re-run on new drafts, and an honest account of what the detector misses.

---

### 👥 **Team Members**

| Name | GitHub Handle | Contribution |
|---|---|---|
| May Bui | @mayxbui | Extractor review; case existence checker; shared existence labels; out-of-scope statute handling; per-document risk score; planted-only quote scoring (§9); natural-misquote extraction and held-out evaluation (PR #28, in review) |
| Abigail Briones | @abigailbrionesa | Benchmark and corpus data audit; statute and rule extractor and existence checker; end-to-end pipeline and `cite-check` CLI; §9 evaluation, failure taxonomy and recommendations (PR #21, in review) |
| Carolyn Lee | @carolynl950 | Quote extractor, source-text lookup, tiered quote-fidelity checker, unquoted-passage detection, quote-fidelity evaluation |
| Sharan Subramanian | @ssubramanian18 | Case citation extractor (full recall on the benchmark); testing of the end-to-end pipeline |
| Fataiya Salifu | @Tiya-web | Review and testing of the end-to-end pipeline (PR #21) |

---

## 🎯 **Project Highlights**

- Built a detector that checks every citation against a frozen corpus and every quoted or copied passage against its source text, using regex extraction, corpus lookup, and tiered string matching (exact, normalized, fuzzy).
- Caught **every planted fabricated citation** (273 of 273) with no false alarms on real citations. Document-level flagging reaches **0.990 precision and 1.000 recall**.
- Showed that the hard problem is the drafting model's own misquotes: only **1 of 40** are caught by the baseline detector. Reported planted and natural errors separately, as the benchmark requires.
- Packaged as a `cite-check` command-line tool and a Python library, with a one-command check that the committed evaluation is current.

---

## 👩🏽‍💻 **Setup and Installation**

```bash
git clone https://github.com/Break-Through-Tech/Legal-1A-legal-ai-accuracy-evaluation-red-teaming-and-improvement-recommendations.git
cd Legal-1A-legal-ai-accuracy-evaluation-red-teaming-and-improvement-recommendations
python -m venv .venv
.venv/bin/pip install -e ".[eval,dev]"      # Windows: .venv\Scripts\pip
make verify                                  # tests + check the committed report is current
```

The corpus (`data/corpus`) and benchmark (`data/benchmark`) are in the repository. `scikit-learn` is only needed for evaluation.

```bash
cite-check data/benchmark/documents/doc-0001.docx     # one document; exit code 1 when flagged
cite-check data/benchmark/documents --json > reports.json
```

```python
from citation_extractor import analyze_document, load_indexes

report = analyze_document("draft.docx", indexes=load_indexes())
report["risk"]["flagged"], report["risk"]["review_required"]
```

---

## 🏗️ **Project Overview**

ProSeAI builds legal tools that help self-represented litigants in Alaska family court. AI-generated documents can contain citations to laws or cases that do not exist, or quotes that no longer match their source, and that can harm a litigant. This project builds and measures a detector for those errors on 200 benchmark documents.

The project is judged on the quality of its measurement, not on how well the drafting model scores. A detector that reports a high hallucination rate is a successful result.

---

## 📊 **Data Exploration**

- **Benchmark:** 200 AI-drafted documents (97 clean, 103 corrupt) with fictional parties.
- **Corpus:** Alaska statutes and court rules (Title 25, and Title 18 chapters 65–66) and real Alaska family-law case citations.
- **Answer key:** 3,584 citation entries (1,600 statutes, 780 rules, 1,204 cases) and 202 quote rows: 122 faithful, 40 deliberately altered ("planted"), and 40 natural misquotes the drafting model made on its own.
- **Scoring (DATA_DICTIONARY §9):** one target per authority per document (2,491 targets). `AS 11.56.807` and `AS 11.56.810` are real law outside the corpus and are excluded. Planted and natural quote errors are scored separately, and unlabeled passages are never counted as errors.

Two caveats shape the results: 35 of the 40 planted alterations are the same appended phrase, and the key labels only a sample of passages.

---

## 🧠 **Model Development**

No model is trained. The detector is rule-based, using only the document and the frozen corpus (never the answer key):

1. **Extraction:** regex for statutes and rules; a reporter parser for cases.
2. **Existence:** normalized lookup in the corpus; real law outside the corpus scope returns `out_of_scope`, not `fabricated`.
3. **Fidelity:** each quoted or copied passage is compared with its source in tiers (exact, normalized, then `rapidfuzz` similarity). Unquoted passages are found by aligning draft text with the cited source.
4. **Risk:** per-document score from the weighted findings. The strict flag is a fabricated or wrong-reporter citation, or an altered quote in quote marks.

---

## 📈 **Results & Key Findings**

Scored on the 200 documents against the 2026-11-01 answer key. Full tables and the failure taxonomy are in [`reports/pipeline-evaluation.md`](reports/pipeline-evaluation.md).

| Task | n | Precision | Recall | F1 |
|---|---|---|---|---|
| Citation existence (end-to-end) | 2,491 | 1.000 | 1.000 | 1.000 |
| Quote fidelity, planted | 162 | 0.947 | 0.900 | 0.923 |
| Quote fidelity, natural (reported separately) | 40 | n/a | 0.025 (1 of 40) | n/a |
| Document risk (strict flag) | 200 | 0.990 | 1.000 | 0.995 |

- **Citation checking is solved on this benchmark.** All 273 planted fabrications are caught, including 30 wrong-reporter citations. One clean document is flagged (`doc-0012`), for a misquote the key does not label.
- **Quote fidelity is the open problem.** Of 39 missed natural misquotes, 21 were never extracted and 17 were extracted but scored as faithful. They are mostly unquoted edits (a dropped `only`, a changed qualifier) that a string comparison treats as paraphrase.
- **In review (PR #28):** chaining short copied runs across a small edit raises planted recall to 40 of 40 and natural catches from 1 to about a third (roughly 30% in a 5-fold cross-validation by document), at the cost of more review flags on unquoted text.

---

## 🚀 **Next Steps**

- **Limitations:** the planted alterations are not diverse; unquoted flags are lower precision and should be read as "needs review"; the benchmark is synthetic, so results show these error types are detectable, not that the detector is generally accurate.
- **With more time:** match passages by meaning (a cross-encoder or entailment model) to judge content-word edits, set a minimum count for the review flag, and re-run on new and varied misquotes (a second practice set of 10 documents is in `data/practice-v2`).
- Ranked, evidence-based recommendations are in [`reports/improvement-recommendations.md`](reports/improvement-recommendations.md).

---

## 📝 **License**

Not yet specified. To be agreed with the Challenge Advisor.

---

## 📄 **References**

- [*Hallucination-Free? Assessing the Reliability of Leading AI Legal Research Tools*](https://dho.stanford.edu/wp-content/uploads/Legal_RAG_Hallucinations.pdf), Stanford, Journal of Empirical Legal Studies, 2025.
- `data/benchmark/DATA_DICTIONARY.md` for the benchmark schema and scoring rules.

---

## 🙏 **Acknowledgements**

Thank you to our Challenge Advisor, Benjamin Booker (ProSeAI), our AI Studio Coach, Nagalakshmi Pulivarthi, and Break Through Tech for their guidance and feedback.
