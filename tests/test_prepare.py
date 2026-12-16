"""Tests for the rule that counts types of mistake. Run with: python -m pytest"""
from backend.nlp.categories import AGREEMENT, ARTICLE, TENSE, LabelledEdit
from dataset.prepare import agreed_categories


def person(*categories):
    """Return one person's edits, one for each type. The words do not matter here."""
    return [LabelledEdit("", "", "", category) for category in categories]


def test_counts_types_that_at_least_two_people_fixed():
    """The real case "professor need them to do a project." Only one person chose tense."""
    edits_per_person = [
        person(ARTICLE, AGREEMENT),
        person(ARTICLE, AGREEMENT),
        person(ARTICLE, AGREEMENT),
        person(ARTICLE, TENSE),
    ]
    assert agreed_categories(edits_per_person) == [ARTICLE, AGREEMENT]


def test_two_people_are_enough():
    assert agreed_categories([person(ARTICLE), person(ARTICLE), [], []]) == [ARTICLE]


def test_one_person_fixing_two_articles_is_still_one_person():
    assert agreed_categories([person(ARTICLE, ARTICLE), [], [], []]) == []


def test_correct_sentence_has_no_types():
    assert agreed_categories([[], [], [], []]) == []
