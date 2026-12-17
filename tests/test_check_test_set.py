"""Tests for the test set checker."""
import pandas as pd
import pytest

from backend.nlp.categories import AGREEMENT
from evaluation.check_test_set import find_problems

GOOD = [[1, "She eat.", "She eats. || She ate.", AGREEMENT, False],
        [2, "We work.", "We work.", "", True]]


def check(*rows, used=()):
    columns = ["id", "source", "references", "categories", "is_correct"]
    return find_problems(pd.DataFrame(rows, columns=columns), used)


def test_accepts_a_good_test_set():
    assert check(*GOOD) == []


@pytest.mark.parametrize("row", [
    [3, "They goes.", "", AGREEMENT, False],            # No correction.
    [3, "They goes.", "They goes.", AGREEMENT, False],  # The mistake is still there.
    [3, "They goes.", "They go.", "Agrement", False],   # Unknown category.
    [3, "They go.", "They went.", "", True],            # Correct, but changed.
    [1, "They goes.", "They go.", AGREEMENT, False],    # The id is used twice.
    [3, "she eat", "She eats.", AGREEMENT, False],      # The same sentence again.
])
def test_finds_each_kind_of_problem(row):
    assert len(check(*GOOD, row)) >= 1


def test_finds_a_sentence_the_app_has_already_seen():
    assert check(*GOOD, used=["we work"]) == [
        "Sentence 2: is also in the tuning set or the brief"]
