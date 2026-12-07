"""Tests for meaning_change: which edits to copied law change what it says."""

from citation_extractor.check import word_diff
from citation_extractor.meaning_change import meaning_change


def change(draft, law, before="", after=""):
    return meaning_change(word_diff(draft, law), before, after)


def test_dropped_not_changes_meaning():
    assert change("a court of this state may modify a child custody determination",
                  "a court of this state may not modify a child custody determination") == "leaves out “not”"


def test_added_not_changes_meaning():
    assert change("the court shall not consider the preference of the child",
                  "the court shall consider the preference of the child") == "adds “not”"


def test_negation_moved_just_outside_is_not_a_change():
    law = "determination of potential income may not be made for a parent who is physically incapacitated"
    draft = "a determination of potential income for a parent who is physically incapacitated"
    assert change(draft, law, before="Civil Rule 90.3(a)(4)(E) expressly prohibits ") is None


def test_shall_to_may_changes_meaning():
    assert change("the court may consider the best interests of the child",
                  "the court shall consider the best interests of the child") == "changes “shall” to “may”"


def test_shall_to_must_is_only_wording():
    assert change("the court must consider the best interests of the child",
                  "the court shall consider the best interests of the child") is None


def test_appended_absolute_term_changes_meaning():
    assert change("the physical, emotional, mental, religious, and social needs of the child under all circumstances",
                  "the physical, emotional, mental, religious, and social needs of the child") == "adds “all”"


def test_dropped_only_changes_meaning():
    assert change("a parent may be awarded custody if the court finds",
                  "a parent may be awarded custody only if the court finds") == "leaves out “only”"


def test_changed_number_changes_meaning():
    assert change("within 10 days after service", "within 30 days after service") == "changes a number"


def test_list_markers_and_articles_are_only_wording():
    assert change("the child and the parent", "(1) a child; (2) the parent") is None
    assert change("as described in AS 25.24.150 the needs of a child", "the needs of the child") is None


def test_list_nor_is_only_grammar():
    assert change("neither the child, a parent, nor a person acting as a parent resides here",
                  "neither the child, nor a parent, nor a person acting as a parent resides here") is None
