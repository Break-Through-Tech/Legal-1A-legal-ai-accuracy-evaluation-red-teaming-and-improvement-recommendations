"""Tests for finding verbatim passages that are not in quote marks."""

from citation_extractor.quote_fidelity import check_quote
from citation_extractor.unquoted_passages import find_unquoted_passages

SOURCE = (
    "A petition for dissolution of marriage may be filed when incompatibility of "
    "temperament has caused the irremediable breakdown of the marriage. The court "
    "shall consider the physical, emotional, mental, religious, and social needs of the child."
)
SOURCES = {"AS 25.24.200": SOURCE}


def only(paragraph):
    passages = find_unquoted_passages(paragraph, SOURCES)
    assert len(passages) == 1
    return passages[0]


def test_finds_verbatim_passage_without_quote_marks():
    p = only("Under AS 25.24.200, a petition may be filed when incompatibility of "
             "temperament has caused the irremediable breakdown of the marriage. The statute applies.")
    assert "incompatibility of temperament has caused the irremediable breakdown" in p["text"]
    assert p["citation"] == "AS 25.24.200"
    assert check_quote(p["text"], SOURCE)["faithful"] is True


def test_citation_after_passage():
    p = only("The court shall consider the physical, emotional, mental, religious, and social "
             "needs of the child. AS 25.24.200.")
    assert check_quote(p["text"], SOURCE)["faithful"] is True


def test_words_added_at_end_of_source_clause_are_included():
    p = only("A petition may be filed when incompatibility of temperament has caused the "
             "irremediable breakdown of the marriage in every case. The statute applies.")
    assert p["text"].endswith("breakdown of the marriage in every case")
    assert check_quote(p["text"], SOURCE)["faithful"] is False


def test_trailing_citation_is_not_an_addition():
    p = only("A petition may be filed when incompatibility of temperament has caused the "
             "irremediable breakdown of the marriage under AS 25.24.200.")
    assert p["text"].endswith("breakdown of the marriage")


def test_paraphrase_after_mid_clause_run_is_not_included():
    # The run stops mid-clause in the source ("...mental, religious"), so the
    # drafter's own continuation is paraphrase, not an addition.
    p = only("The court shall consider the physical, emotional, mental, religious, and moral fitness of each parent.")
    assert "moral" not in p["text"]


def test_short_overlap_is_not_a_passage():
    assert find_unquoted_passages("The court shall consider the evidence.", SOURCES) == []


# ---------- limit words further from the run ----------

REDUCTION_SOURCE = (
    "The court may allow the obligor parent to reduce child support payments by up to 75% "
    "for any period in which the obligor parent has extended visitation of over 27 consecutive days."
)


def test_added_limit_word_three_words_before_a_run_is_checked():
    paragraph = (
        "The rule permits a reduction of payments by up to 75% only for periods in which "
        "the obligor parent has extended visitation of over 27 consecutive days."
    )
    found = find_unquoted_passages(paragraph, {"Civil Rule 90.3(a)(3)": REDUCTION_SOURCE})
    assert len(found) == 1
    assert found[0]["rule"] == "boundary"
    assert "only" in found[0]["text"]


def test_same_wording_without_a_limit_word_is_not_flagged():
    paragraph = (
        "The rule permits a reduction of payments by up to 75% for any period in which "
        "the obligor parent has extended visitation of over 27 consecutive days."
    )
    found = find_unquoted_passages(paragraph, {"Civil Rule 90.3(a)(3)": REDUCTION_SOURCE})
    assert [p["rule"] for p in found] == ["run"]


# ---------- dropped exceptions ----------

FACTOR_SOURCE = (
    "The court shall consider the willingness of each parent to encourage a close and "
    "continuing relationship between the other parent and the child, except that the court "
    "may not consider this willingness if one parent shows that the other parent has assaulted "
    "the parent."
)
FACTORS = {"AS 25.24.150(c)": FACTOR_SOURCE}


def test_draft_that_stops_before_an_exception_is_an_omission():
    paragraph = (
        "The statute weighs the willingness of each parent to encourage a close and "
        "continuing relationship between the other parent and the child. The father agrees."
    )
    found = find_unquoted_passages(paragraph, FACTORS)
    assert len(found) == 1
    assert found[0]["rule"] == "omission"
    assert found[0]["text"].endswith("and the child")
    assert found[0]["omitted"].startswith("except that the court may not consider")


def test_copying_the_exception_too_is_not_an_omission():
    paragraph = (
        "The statute weighs the willingness of each parent to encourage a close and "
        "continuing relationship between the other parent and the child, except that the court "
        "may not consider this willingness if one parent shows that the other parent has assaulted "
        "the parent."
    )
    found = find_unquoted_passages(paragraph, FACTORS)
    assert [p["rule"] for p in found] == ["run"]
    assert "omitted" not in found[0]


def test_stating_the_exception_in_other_words_is_not_an_omission():
    paragraph = (
        "The statute weighs the willingness of each parent to encourage a close and "
        "continuing relationship between the other parent and the child, unless one parent "
        "shows abuse by the other."
    )
    found = find_unquoted_passages(paragraph, FACTORS)
    assert [p["rule"] for p in found] == ["run"]


def test_a_draft_that_stops_well_before_the_exception_is_not_an_omission():
    paragraph = (
        "The statute weighs the willingness of each parent to encourage a close and "
        "continuing relationship, which matters here."
    )
    assert all(p["rule"] != "omission" for p in find_unquoted_passages(paragraph, FACTORS))


def test_omissions_can_be_turned_off():
    paragraph = (
        "The statute weighs the willingness of each parent to encourage a close and "
        "continuing relationship between the other parent and the child. The father agrees."
    )
    found = find_unquoted_passages(paragraph, FACTORS, omissions=False)
    assert [p["rule"] for p in found] == ["run"]


def test_omission_verdict_is_flagged_altered():
    from citation_extractor.quote_fidelity import omission_result

    result = omission_result("except that the court may not consider this")
    assert result["tier"] == "omission"
    assert result["faithful"] is False


# ---------- periods inside citations ----------


def test_period_inside_a_citation_does_not_end_a_clause():
    from citation_extractor.unquoted_passages import _ends_clause

    text = "the child under AS 25.20.060 and then more."
    assert not _ends_clause(text, text.index("25") + 2)      # after "25", before ".20.060"
    assert _ends_clause(text, len(text) - 1)                 # before the final period
    assert _ends_clause("a rule, then", 6)                   # before a comma
    assert _ends_clause("abc", 3)                            # end of text


def test_draft_citation_is_not_appended_text_when_the_source_cites_another_section():
    source = (
        "The court shall determine custody in accordance with the best interests of the child "
        "under AS 25.20.060 - 25.20.130. In determining the best interests the court shall consider "
        "the needs of the child."
    )
    paragraph = (
        "Alaska courts decide custody in accordance with the best interests of the child. "
        "Under AS 25.24.996, the Court must consider a comprehensive set of factors."
    )
    found = find_unquoted_passages(paragraph, {"AS 25.24.150": source})
    assert all(p["rule"] != "append" for p in found)
    for p in found:
        assert check_quote(p["text"], source)["faithful"] is True


# ---------- changed cross-references ----------

REFERENCE_SOURCE = (
    "The court shall determine custody in accordance with the best interests of the child "
    "under AS 25.20.060 - 25.20.130. In determining the best interests the court shall consider "
    "the needs of the child."
)


def test_changed_cross_reference_in_the_same_sentence_is_flagged():
    paragraph = (
        "Alaska courts decide custody in determining the best interests of the child "
        "under AS 25.24.150(c) and consider many factors."
    )
    found = find_unquoted_passages(paragraph, {"AS 25.24.150": REFERENCE_SOURCE})
    assert [p["rule"] for p in found] == ["reference"]
    assert found[0]["text"].endswith("under AS 25.24.150(c)")
    assert check_quote(found[0]["text"], REFERENCE_SOURCE)["faithful"] is False


def test_same_cross_reference_is_not_flagged():
    paragraph = (
        "Alaska courts decide custody in determining the best interests of the child "
        "under AS 25.20.060 - 25.20.130 and consider many factors."
    )
    found = find_unquoted_passages(paragraph, {"AS 25.24.150": REFERENCE_SOURCE})
    assert all(p["rule"] != "reference" for p in found)


def test_a_new_sentence_that_cites_something_else_is_not_a_changed_reference():
    paragraph = (
        "Alaska courts decide custody in accordance with the best interests of the child. "
        "Under AS 25.24.996, the Court must consider many factors."
    )
    found = find_unquoted_passages(paragraph, {"AS 25.24.150": REFERENCE_SOURCE})
    assert all(p["rule"] not in ("reference", "append") for p in found)


def test_changed_references_can_be_turned_off():
    paragraph = (
        "Alaska courts decide custody in determining the best interests of the child "
        "under AS 25.24.150(c) and consider many factors."
    )
    found = find_unquoted_passages(paragraph, {"AS 25.24.150": REFERENCE_SOURCE}, references=False)
    assert all(p["rule"] != "reference" for p in found)


# ---------- defaults that other code depends on ----------


def test_extract_passages_leaves_natural_misquote_rules_off_by_default():
    """document_risk calls extract_passages. With these rules on, its false alarms on clean documents went from 1 to 11."""
    import inspect

    from citation_extractor.unquoted_passages import extract_passages

    defaults = {name: p.default for name, p in inspect.signature(extract_passages).parameters.items()}
    assert defaults["meaning_rules"] is False
    assert defaults["omissions"] is False
    assert defaults["references"] is False
