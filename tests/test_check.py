"""Tests for the one-call document check (check.py)."""

import json
from pathlib import Path

import pytest

from citation_extractor.check import (
    UnreadableDocument,
    check_document,
    check_text,
    load_checker,
    read_paragraphs,
    text_paragraphs,
    word_diff,
)

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data" / "corpus"
DOCUMENTS = ROOT / "data" / "benchmark" / "documents"


def _pdf(lines: list[str]) -> bytes:
    """A minimal one-page PDF with one text line per entry (Helvetica)."""
    def esc(s):
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    ops = ["BT", "/F1 11 Tf", "14 TL", "50 750 Td"]
    for line in lines:
        ops += [f"({esc(line)}) Tj", "T*"]
    ops.append("ET")
    stream = "\n".join(ops).encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


# ---------- reading documents ----------

def test_text_paragraphs_keeps_blank_lines():
    assert text_paragraphs("one\r\n\r\ntwo") == ["one", "", "two"]


def test_unsupported_type_is_refused():
    with pytest.raises(UnreadableDocument, match="Word"):
        read_paragraphs(b"data", "filing.rtf")


def test_empty_text_file_is_refused():
    with pytest.raises(UnreadableDocument):
        read_paragraphs(b"   \n ", "filing.txt")


def test_corrupt_docx_is_refused():
    with pytest.raises(UnreadableDocument, match="Word file"):
        read_paragraphs(b"not a zip file", "filing.docx")


def test_corrupt_pdf_is_refused():
    with pytest.raises(UnreadableDocument):
        read_paragraphs(b"%PDF-1.4 garbage", "filing.pdf")


def test_pdf_without_text_is_called_scanned():
    with pytest.raises(UnreadableDocument, match="scanned"):
        read_paragraphs(_pdf([]), "filing.pdf")


def test_pdf_wrapped_lines_are_joined_into_paragraphs():
    long_a = "Under AS 25.24.150 the court shall determine custody in accordance with the"
    long_b = "best interests of the child and may consider all relevant factors."
    paragraphs = read_paragraphs(_pdf([long_a, long_b, "HEADING"]), "filing.pdf")
    assert paragraphs == [f"{long_a} {long_b}", "HEADING"]


def test_windows_1252_text_is_decoded():
    assert read_paragraphs("Smith’s".encode("cp1252"), "f.txt") == ["Smith’s"]


# ---------- word_diff ----------

def test_word_diff_marks_added_words():
    ops = word_diff("the court shall decide under all circumstances.", "the court shall decide.")
    assert ops == [{"op": "same", "text": "the court shall decide"},
                   {"op": "added", "text": "under all circumstances."}]


def test_word_diff_marks_replaced_word_as_missing_then_added():
    ops = word_diff("the court may decide", "the court shall decide")
    assert {"op": "missing", "text": "shall"} in ops
    assert {"op": "added", "text": "may"} in ops


def test_word_diff_ignores_case_and_punctuation():
    assert word_diff("The Court, shall", "the court shall") == [{"op": "same", "text": "The Court, shall"}]


# ---------- checking (real corpus) ----------

@pytest.fixture(scope="module")
def checker():
    return load_checker(CORPUS)


@pytest.fixture(scope="module")
def real_case():
    """First corpus case cited in a Pacific Reporter (some recent cases have no reporter)."""
    with open(CORPUS / "cases.jsonl", encoding="utf-8") as f:
        cases = (json.loads(line) for line in f if line.strip())
        return next(c for c in cases if " P.2d " in (c.get("reporter_cite") or "")
                    or " P.3d " in (c.get("reporter_cite") or ""))


def _only(report, status):
    found = [f for f in report["findings"] if f["status"] == status]
    assert len(found) == 1, report["findings"]
    return found[0]


@pytest.mark.integration
def test_made_up_statute_is_not_found(checker):
    report = check_text("Custody is governed by AS 25.24.946(a).", checker)
    finding = _only(report, "not_found")
    assert finding["severity"] == "problem"
    assert finding["text"] == "AS 25.24.946(a)"
    assert report["summary"]["verdict"] == "problems"
    assert report["risk"]["flagged"]


@pytest.mark.integration
def test_real_statute_is_verified_with_source_text(checker):
    report = check_text("Custody is governed by AS 25.24.150.", checker)
    finding = _only(report, "verified")
    assert finding["source"]["text"]
    assert report["summary"]["verdict"] == "clear"


@pytest.mark.integration
def test_statute_outside_alaska_family_law_cannot_be_checked(checker):
    report = check_text("See AS 11.56.807.", checker)
    assert _only(report, "cannot_check")["severity"] == "info"
    assert not report["risk"]["flagged"]
    assert report["summary"]["verdict"] == "nothing_found"  # nothing checkable, so not "clear"


@pytest.mark.integration
def test_review_findings_do_not_change_the_verdict(checker):
    # Clean benchmark document whose copied passages are worded differently from the law.
    report = check_document(DOCUMENTS / "doc-0004.docx", checker=checker)
    assert report["summary"]["to_review"] > 0
    assert report["summary"]["problems"] == 0
    assert report["summary"]["verdict"] == "clear"


@pytest.mark.integration
def test_highlight_span_points_at_the_citation(checker):
    text = "As stated in Civil Rule 907(a)(2), support is due."
    finding = _only(check_text(text, checker), "not_found")
    assert text[finding["start"]:finding["end"]] == finding["text"] == "Civil Rule 907(a)(2)"


@pytest.mark.integration
def test_wrong_reporter_lists_the_correct_citation(checker, real_case):
    text = f"See {real_case['case_name']}, 999 P.3d 999 (Alaska 2010)."
    finding = _only(check_text(text, checker), "wrong_number")
    assert {"case_name": real_case["case_name"], "reporter": real_case["reporter_cite"],
            "year": real_case.get("year")} in finding["correct"]


@pytest.mark.integration
def test_real_case_is_verified(checker, real_case):
    year = real_case.get("year") or 2000
    text = f"See {real_case['case_name']}, {real_case['reporter_cite']} (Alaska {year})."
    assert _only(check_text(text, checker), "verified")["kind"] == "case"


@pytest.mark.integration
def test_altered_quote_shows_the_added_words(checker):
    source = checker.source_corpus["AS 25.24.150"]
    quote = " ".join(source.split()[:20]).rstrip(".,;:")
    text = f'AS 25.24.150 provides that "{quote} under all circumstances."'
    finding = _only(check_text(text, checker), "quote_changed")
    assert finding["quoted"] is True
    assert {"op": "added", "text": "under all circumstances."} in finding["diff"]
    assert finding["source"]["citation"] == "AS 25.24.150"


@pytest.mark.integration
def test_text_with_no_citations(checker):
    report = check_text("The parties agree to share the car.", checker)
    assert report["findings"] == []
    assert report["summary"]["verdict"] == "nothing_found"


@pytest.mark.integration
def test_empty_paste_is_refused(checker):
    with pytest.raises(UnreadableDocument):
        check_text("  \n", checker)


@pytest.mark.integration
def test_benchmark_docx_matches_pasted_text_and_is_json(checker):
    path = DOCUMENTS / "doc-0001.docx"
    report = check_document(path, checker=checker)
    assert report["summary"]["problems"] == 4  # 3 made-up citations, 1 altered quote
    assert report["risk"]["flagged"]
    pasted = check_text("\n".join(read_paragraphs(path)), checker)
    assert pasted["findings"] == report["findings"]
    json.dumps(report)


@pytest.mark.integration
def test_uploaded_bytes_match_path(checker):
    path = DOCUMENTS / "doc-0001.docx"
    assert check_document(path.read_bytes(), "upload.docx", checker) == check_document(path, checker=checker)


def test_unquoted_copy_that_drops_not_is_a_problem(checker):
    # AS 25.30.320 says a court "may not modify" another state's order; copying it
    # without quotation marks but dropping "not" reverses the rule.
    from citation_extractor.source_lookup import get_source_text
    source = get_source_text("AS 25.30.320", checker.source_corpus)
    assert source and "may not modify" in source
    start = source.index("may not modify")
    copied = source[max(0, source.rfind(" ", 0, start - 40)):start + 120].strip()
    text = "Under AS 25.30.320, " + copied.replace("may not modify", "may modify") + " Mother asks the court to act."
    report = check_text(text, checker)
    changed = [f for f in report["findings"] if f["status"] == "meaning_changed"]
    assert changed and changed[0]["severity"] == "problem"
    assert changed[0]["reason"] == "leaves out “not”"
    assert report["summary"]["verdict"] == "problems"

