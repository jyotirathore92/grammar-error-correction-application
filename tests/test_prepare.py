"""Tests for counting types of mistake and choosing practice sentences."""
import json

import pandas as pd

from backend.nlp.categories import (
    AGREEMENT, ARTICLE, CATEGORIES, TENSE, LabelledEdit,
)
from dataset.prepare import agreed_categories, build_tuning_set, clean, keep_unseen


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


def test_leaves_out_sentences_that_t5_was_trained_on():
    raw = pd.DataFrame(
        [["He go .", "He goes .", "train_updated.csv"],
         ["She go .", "She goes .", "eval_updated.csv"],
         # Found in both files, so T5 may have seen it.
         ["They goes .", "They go .", "eval_updated.csv"],
         ["They goes .", "They go .", "train_updated.csv"],
         # clean() shows 10 random sentences, so it needs at least 10.
         *[[f"Fine {letter} .", f"Fine {letter} .", "train_updated.csv"]
           for letter in "abcdefgh"]],
        columns=["input", "target", "file"])
    cleaned, _ = clean(raw)
    unseen, _ = keep_unseen(cleaned)
    assert list(unseen.source) == ["She go."]


def make_labelled():
    """Return invented data: 5 sentences for each type, and 3 that are correct."""
    rows = []
    for name in dict.fromkeys(CATEGORIES.values()):
        for number in range(5):
            source, fixed = f"bad {name} {number}", f"good {name} {number}"
            rows.append([source, fixed, [fixed, fixed, "other", source], [name], False])
    for number in range(3):
        source = f"fine {number}"
        rows.append([source, source, [source] * 4, [], True])
    return pd.DataFrame(
        rows, columns=["source", "target", "targets", "categories", "is_correct"])


def test_tuning_set_is_balanced_and_has_no_repeats():
    table = build_tuning_set(make_labelled(), mistake_count=14, correct_count=10)
    mistakes = table[~table.is_correct]
    assert set(mistakes.categories.value_counts()) == {2}  # 14 over 7 types.
    assert table.is_correct.sum() == 10
    assert table.from_correction.sum() == 7  # Only 3 were correct to begin with.
    assert table.source.is_unique
    # No sentence appears both with its mistake and as its own correction.
    assert not set(mistakes.target) & set(table[table.is_correct].source)


def test_tuning_set_never_accepts_an_unfixed_mistake():
    table = build_tuning_set(make_labelled(), mistake_count=14, correct_count=10)
    for row in table[~table.is_correct].itertuples():
        assert row.source not in json.loads(row.targets)
