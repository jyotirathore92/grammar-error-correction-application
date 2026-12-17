"""Tests for measuring corrections and choosing the cut-offs. No model is loaded."""
import pytest

from dataset.tune import Practice, compare, evaluate, f_half, find_best

GO, TWO, BAD = (1, 2, "goes"), (3, 4, "dogs"), (0, 1, "Her")


def person(*changes):
    """Return one person's changes, all of a kind that the app can make."""
    return set(changes), set(changes)


def test_f_half_values_precision_more_than_recall():
    """The example with 10 real mistakes: 8 right and 8 wrong, or 6 right and none wrong."""
    assert f_half(8, 8, 2) == pytest.approx(0.54, abs=0.005)
    assert f_half(6, 0, 4) == pytest.approx(0.88, abs=0.005)


def test_f_half_without_any_right_change():
    assert f_half(0, 0, 0) == 1  # Nothing to fix, and nothing changed.
    assert f_half(0, 1, 0) == f_half(0, 0, 1) == 0


def test_compares_with_the_person_who_agrees_most():
    assert compare({GO}, [person(GO, TWO), person(GO), person(BAD)]) == (1, 0, 0)


def test_is_not_blamed_for_missing_an_other_change():
    comma = (2, 2, ",")
    assert compare({GO}, [({GO, comma}, {GO})]) == (1, 0, 0)


def test_counts_right_wrong_missed_and_overcorrection():
    practice = [
        Practice(False, [(GO, 4.0, False), (BAD, 0.5, False)], [person(GO, TWO)]),
        Practice(True, [(BAD, -0.5, True)], [person()]),
    ]
    result = evaluate(practice, cutoff=1.0, supported_cutoff=-1.0)
    assert (result.right, result.wrong, result.missed, result.changed_correct) == (1, 1, 1, 1)


def test_finds_cutoffs_that_separate_good_from_bad():
    practice = [
        Practice(False, [(GO, 3.0, False), (BAD, 2.0, False)], [person(GO)]),
        Practice(False, [(GO, -1.0, True), (BAD, -2.0, True)], [person(GO)]),
    ]
    best = find_best(practice)[0]
    # All perfect pairs are equal here, so the highest cut-offs that still work win.
    assert (best.cutoff, best.supported_cutoff, best.f_half) == (3.0, -1.0, 1.0)
