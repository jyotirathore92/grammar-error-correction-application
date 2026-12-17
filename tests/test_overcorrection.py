"""Tests for the overcorrection tables. No model is loaded."""
from dataset.tune import Practice
from evaluation.overcorrection import compare_cutoffs, list_changes

# One useful change, and a worse one that spoils a correct sentence.
PRACTICE = [Practice(False, [((1, 2, "goes"), 3.0, False)], [({(1, 2, "goes")},) * 2]),
            Practice(True, [((1, 2, "works"), 0.5, False)], [(set(), set())])]


def test_higher_cutoff_changes_fewer_correct_sentences_but_fixes_less():
    rows = {row[0]: row[1:4] for row in compare_cutoffs(PRACTICE, gap=0.5)}
    assert rows["No gate"] == ["1 of 1", 1, 1]
    assert rows[1.0] == ["0 of 1", 1, 0]
    assert rows[4.0] == ["0 of 1", 0, 0]


def test_lists_only_changes_to_correct_sentences():
    assert list_changes(["She go.", "We work."], PRACTICE, 1.0, 0.5) == [
        ["We work.", "work → works", "0.50", "Rejected"]]
