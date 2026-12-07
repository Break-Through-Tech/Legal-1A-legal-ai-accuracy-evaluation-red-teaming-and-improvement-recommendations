"""Word-level differences and severity for flagged passages."""

from citation_extractor.quote_diff import diff_quote, flagged, grade, same_meaning, worst
from citation_extractor.quote_fidelity import check_quote, normalize_text, omission_result

SOURCE = (
    "In determining the best interests of the child the court shall consider "
    "the physical, emotional, mental, religious, and social needs of the child."
)
CLOSEST = "the court shall consider the physical emotional mental religious and social needs of the child"


def severities(quote):
    return [d["severity"] for d in diff_quote(quote, CLOSEST)]


def test_appended_quantifier_phrase_is_high():
    diffs = diff_quote(CLOSEST + " under all circumstances", CLOSEST)
    assert [(d["kind"], d["quote"], d["severity"]) for d in diffs] == [("added", "under all circumstances", "high")]


def test_shall_to_may_is_high():
    assert severities(CLOSEST.replace("shall", "may")) == ["high"]


def test_shall_to_must_is_wording_only():
    diffs = diff_quote(CLOSEST.replace("shall", "must"), CLOSEST)
    assert worst(diffs) == "immaterial"


def test_singular_and_plural_are_wording_only():
    assert worst(diff_quote(CLOSEST.replace("needs", "need"), CLOSEST)) == "immaterial"
    assert same_meaning("children", "child")


def test_digits_and_number_words_agree():
    assert same_meaning("ten", "10")
    assert not same_meaning("ten", "12")


def test_a_changed_number_is_high():
    assert worst(diff_quote("up to 75 percent", "up to 50 percent")) == "high"


def test_dropped_content_word_is_medium():
    assert worst(diff_quote(CLOSEST.replace("mental ", ""), CLOSEST)) == "medium"


def test_only_function_words_is_low():
    assert worst(diff_quote(CLOSEST.replace("the child", "a child"), CLOSEST)) == "low"


def test_sole_for_primary_is_high():
    assert worst(diff_quote("the sole physical custody", "the primary physical custody")) == "high"


def test_source_words_before_or_after_the_passage_are_not_omissions():
    assert diff_quote("the court shall consider", "in determining the court shall consider the physical") == []


def test_words_skipped_by_an_ellipsis_are_not_omissions():
    assert diff_quote("the court shall . . . social needs of the child", CLOSEST) == []


def test_no_differences_means_wording_only():
    assert worst([]) == "immaterial"


def test_grade_adds_severity_to_a_flagged_result():
    result = check_quote("the court may consider the physical, emotional, mental", SOURCE)
    graded = grade("the court may consider the physical, emotional, mental", result)
    assert graded["faithful"] is False and graded["severity"] == "high"


def test_grade_leaves_a_faithful_result_alone():
    result = check_quote("the court shall consider the physical, emotional, mental", SOURCE)
    assert grade("x", result) == result


def test_an_omission_is_high():
    graded = grade("anything", omission_result("except that the court may not"))
    assert graded["severity"] == "high"


def test_flagged_respects_the_minimum_severity():
    medium = {"faithful": False, "severity": "medium"}
    assert flagged(medium, "any") and flagged(medium, "medium")
    assert not flagged(medium, "high")
    assert not flagged({"faithful": True}, "any")


def test_window_holds_whole_words_only():
    result = check_quote("the court shall consider the physical, emotional, mental under all", SOURCE)
    source_words = set(normalize_text(SOURCE).split())
    assert result["window"].split() and all(w in source_words for w in result["window"].split())
