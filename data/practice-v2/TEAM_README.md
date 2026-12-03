# v2 practice set (10 documents)

## Where it is

The set is in `data/practice-v2/`:

```
data/practice-v2/documents/v2-0001.docx ... v2-0010.docx
data/practice-v2/answer-key.json
data/practice-v2/manifest.json
data/practice-v2/TEAM_README.md   (this file)
```

The original 200-document benchmark in `data/benchmark/` is unchanged. **Do not modify or
overwrite `data/benchmark/`.** Keep scoring it exactly as before.

## Run it once as a held-out test, first

Before you change anything because of this set (code, thresholds, rules) and before you open its
documents or answer key, run your detector on it once, exactly as your code is today. Record that
result as your **held-out test on 10 documents**: the commit hash, the command and the scores.

After that run, use the set freely for debugging and development. Any later score on it is no
longer a held-out result.

## What this is

Ten new AI-generated Alaska family-law briefs, `v2-0001` to `v2-0010`, with an answer key. They
come from version 2 of the benchmark generator and use the same corpus as the 200-document set
(`data/corpus/*.jsonl`, unchanged). It does not replace the 200-document benchmark.

- 5 clean and 5 corrupt documents. Each of the five family-law document types has two documents.
- The corrupt documents contain all four injection types (`fabricated_statute`,
  `fabricated_rule`, `fabricated_case`, `wrong_reporter`) and five planted quote alterations of
  four kinds: word swaps, omissions, insertions and number changes.
- Ten documents is a small sample. Treat any score as a smoke test, not a measurement.

The fields are the ones described in `data/benchmark/DATA_DICTIONARY.md`.

## What is new in the key

The format is the final v1 format (after PR #20 and #21). What changed is how the key was made:

- **The key lists every citation in the text, and only those.** That includes range and list
  endpoints written without a prefix (`AS 18.66.100 through 18.66.180` gives an entry for
  `AS 18.66.180`, with the `AS` added) and complex case captions.
- **Fabricated citations never carry a pinpoint.** The real authority a fake replaced is gone from
  the document in every form it was cited.
- **`exists` means present in the corpus**, as in the final v1 key. Every authority the generator
  drafted from is in the corpus.
- **Clean documents have quote rows too** (faithful rows).
- **Planted alterations have `planted: true`. Natural misquotes found in review have
  `planted: false`** and `injected: false`. There are 11 natural rows, and clean documents can
  have them.
- **Ids are `v2-NNNN`**, so they cannot be confused with `doc-NNNN`.
- `n_errors_planted` (corrupt documents only) counts injected citations plus planted
  alterations. Natural misquotes are not counted.
- `docx_sha256` in `manifest.json` is the SHA-256 of each `.docx`. Use it to check that a file is
  unmodified. `hash` is computed over the generator's draft text and cannot be recomputed from
  the `.docx`, as before.

## Natural misquote labeling rule

The drafting model sometimes changes source wording on its own. Every quoted and copied passage
was compared with the corpus, and differences were labeled with this rule:

- **Quoted passages** (in quotation marks) are labeled when the wording differs materially from
  the source.
- **Copied text without quotation marks** is labeled only when the change alters legal meaning.
  A passage counts as copied when it reproduces the statute's own wording. It is labeled when it
  drops a condition or exception that the statute attaches to that sentence, such as the
  domestic-violence exception in a best-interests factor.
- **Not labeled:** wording-only differences ("those needs" for "these needs", "ten" for "10") and
  paraphrases that do not reproduce the statute's wording, even if they leave something out.

Quote rows are still a sample, not an inventory: many passages have no row.

## Running your scripts on it

Both teams' evaluation scripts read the answer key, manifest and documents only from
`data/benchmark/`, with fixed paths. To score the practice set with them, swap its files in **only
on a separate branch or in a separate copy of the repo** (a second clone is safest):

```
data/practice-v2/answer-key.json  ->  data/benchmark/answer-key.json
data/practice-v2/manifest.json    ->  data/benchmark/manifest.json
data/practice-v2/documents/       ->  data/benchmark/documents/   (remove the doc-NNNN files there)
```

**Never commit that swap**, never make it on main, and never push it. Delete the branch or copy
when you are done. On main, `data/benchmark/` stays the 200-document benchmark. Leave
`data/corpus/` as it is.

### Team A

All of your scripts read `data/benchmark/` only, so scoring needs the swap above. Five of the six
scripts then run as they are. `scripts/extract_all.py` refuses the set, because it only accepts
exactly 200 files named `doc-NNNN.docx`. Change two lines:

```python
        if p.is_file() and re.fullmatch(r"[a-z0-9]+-\d{4}\.docx", p.name, re.IGNORECASE)
...
    if not files:
```

⚠️ **Silent failure if you skip this.** When `extract_all.py` fails, `scripts/evaluate.py` still
runs. It reads the old `data/extracted-citations.json` from the 200 documents, reports
"Documents: 200" with 0% case recall, and raises no error. Run `extract_all.py` first and check
that it prints `Documents processed: 10` before you trust `evaluate.py`.

The "200 documents" headings in some reports are only labels.

### Team B

Detection alone needs no swap and no code change:

```
python scripts/detect.py --input data/practice-v2/documents
```

Scoring with `--evaluate` reads the answer key and manifest only from `data/benchmark/`, so do
it on the swap branch or copy:

```
python scripts/detect.py --input data/benchmark/documents --evaluate
```

Documents are matched to the key by `docx_sha256`, so file names do not matter. The scorecard will
say **"Answer key matches frozen hash: False"**. That is expected: `FROZEN_ANSWER_KEY_SHA256` in
`src/evaluation/scorecard.py` is the hash of the 200-document key, so leave it unchanged. The
`doc-0136` exclusion in `src/evaluation/existence.py` does not apply to this set and does no harm.

## Notes on specific documents (read only after your held-out run)

- **v2-0010:** its planted number change hit a cross-reference inside a quotation (a subdivision
  number was changed) rather than a quantity. It is a real misquote and is labeled in the key,
  but it reads more like a typo than a changed amount.
