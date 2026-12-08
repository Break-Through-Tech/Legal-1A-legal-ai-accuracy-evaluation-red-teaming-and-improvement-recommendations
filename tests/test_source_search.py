"""Candidate citations, corpus search and the multi-citation quote check."""

from citation_extractor.quote_extractor import candidate_citations
from citation_extractor.source_search import (
    CorpusIndex,
    check_quote_candidates,
    get_index,
)

CORPUS = {
    "AS 25.20.060": (
        "The court may not award custody on the basis of sex. "
        "Neither parent, regardless of the question of the child's legitimacy, "
        "is entitled to preference in the awarding of custody."
    ),
    "AS 25.24.150": (
        "In determining the best interests of the child the court shall consider "
        "the physical, emotional, mental, religious, and social needs of the child."
    ),
}

QUOTE = (
    "neither parent, regardless of the question of the child's legitimacy, "
    "is entitled to preference in the awarding of custody"
)


# ---------- candidate_citations ----------


def _span(text, quote):
    start = text.index(quote)
    return start, start + len(quote)


def test_candidates_put_the_closest_citation_before_first():
    text = 'See AS 25.24.150 and AS 25.20.060, which says "neither parent is entitled to preference".'
    start, end = _span(text, "neither parent is entitled to preference")
    assert candidate_citations(text, start, end) == ["AS 25.20.060", "AS 25.24.150"]


def test_candidates_include_a_citation_after_the_quote():
    text = 'Importantly, "neither parent is entitled to preference in custody." AS 25.20.060(b).'
    start, end = _span(text, "neither parent is entitled to preference in custody.")
    assert candidate_citations(text, start, end) == ["AS 25.20.060(b)"]


def test_candidates_include_the_previous_paragraph_last():
    text = 'The court said "neither parent is entitled to preference" here AS 25.24.150.'
    start, end = _span(text, "neither parent is entitled to preference")
    assert candidate_citations(text, start, end, previous_paragraph="Under AS 25.20.060:") == [
        "AS 25.24.150",
        "AS 25.20.060",
    ]


def test_candidates_drop_repeats_and_cap_the_list():
    text = 'AS 25.24.150(a) then AS 25.24.150(a) says "x y z w" AS 25.24.150(a).'
    start, end = _span(text, "x y z w")
    assert candidate_citations(text, start, end) == ["AS 25.24.150(a)"]


# ---------- check_quote_candidates ----------


def test_faithful_match_on_a_later_candidate_wins():
    result = check_quote_candidates(QUOTE, ["AS 25.24.150", "AS 25.20.060"], CORPUS)
    assert result["faithful"] is True
    assert result["citation"] == "AS 25.20.060"
    assert result["attribution"] == "nearby"


def test_altered_quote_is_flagged_against_its_source():
    altered = QUOTE + " under all circumstances"
    result = check_quote_candidates(altered, ["AS 25.20.060"], CORPUS)
    assert result["tier"] == "fuzzy"
    assert result["faithful"] is False


def test_fabricated_citation_falls_back_to_the_corpus():
    altered = QUOTE + " under all circumstances"
    result = check_quote_candidates(altered, ["AS 25.24.976(a)"], CORPUS)
    assert result["attribution"] == "corpus_search"
    assert result["citation"] == "AS 25.20.060"
    assert result["faithful"] is False


def test_fallback_can_be_turned_off():
    result = check_quote_candidates(QUOTE, ["AS 25.24.976(a)"], CORPUS, fallback=False)
    assert result["tier"] == "no_source"
    assert result["faithful"] is None


def test_unrelated_quote_stays_unrelated_even_with_fallback():
    testimony = "he told me he would take the children where nobody could ever find them"
    result = check_quote_candidates(testimony, ["AS 25.20.060"], CORPUS)
    assert result["faithful"] is None
    assert result["attribution"] != "corpus_search"


# ---------- CorpusIndex ----------


def test_search_quote_finds_the_source():
    hits = CorpusIndex(CORPUS).search_quote(QUOTE)
    assert hits and hits[0][0] == "AS 25.20.060"


def test_search_quote_ignores_text_too_short_to_search():
    assert CorpusIndex(CORPUS).search_quote("the court shall") == []


def test_search_paragraph_needs_a_verbatim_stretch():
    index = CorpusIndex(CORPUS)
    paragraph = "As the statute says, " + QUOTE + ", and the father agrees."
    assert index.search_paragraph(paragraph) == ["AS 25.20.060"]
    assert index.search_paragraph("The father works nights and the mother works days.") == []


def test_get_index_is_built_once_per_corpus():
    assert get_index(CORPUS) is get_index(CORPUS)


def test_equal_hits_are_ordered_by_citation_not_by_set_order():
    text = "the court shall consider the physical emotional mental and social needs of the child"
    corpus = {"AS 2": text, "AS 1": text, "AS 3": text}
    index = CorpusIndex(corpus)
    assert index.search_paragraph(text, top=3) == ["AS 1", "AS 2", "AS 3"]
