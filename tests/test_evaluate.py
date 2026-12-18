"""Tests for the scores, with small examples that were worked out by hand."""
import json
import os
import subprocess
import sys

import pandas as pd
import pytest

from backend.nlp.categories import AGREEMENT, SPELLING, TENSE
from dataset.prepare import TUNING_SET
from evaluation.evaluate import (
    Counts, count_by_category, count_changes, count_exact_matches, count_overcorrections,
    count_right_categories,
)

SOURCE = "He watch a movie everday."
BOTH_FIXED = "He watches a movie every day."


def make_rows(*rows):
    return pd.DataFrame(rows, columns=["source", "output", "references"])


@pytest.mark.parametrize("output, counts", [
    (BOTH_FIXED, Counts(right=2)),
    ("He watches a movie everday.", Counts(right=1, missed=1)),
    (SOURCE, Counts(missed=2)),
])
def test_counts_right_and_missed_changes(output, counts):
    assert count_changes(make_rows([SOURCE, output, BOTH_FIXED])) == counts


def test_wrong_fix_in_the_right_place_counts_twice():
    """One change that was not needed, and one needed change that is still missing."""
    rows = make_rows(["She go home.", "She went home.", "She goes home."])
    assert count_changes(rows) == Counts(wrong=1, missed=1)
    assert count_changes(rows, only_place=True) == Counts(right=1)


def test_wrong_fix_counts_for_the_type_of_change_that_was_made():
    rows = make_rows(["She go home.", "She went home.", "She goes home."],
                     [SOURCE, BOTH_FIXED, BOTH_FIXED])
    assert count_by_category(rows) == {
        TENSE: Counts(wrong=1), AGREEMENT: Counts(right=1, missed=1),
        SPELLING: Counts(right=1)}


def test_any_accepted_correction_is_enough():
    rows = make_rows(["She bring tea.", "She brings tea.", "She brought tea. || She brings tea."])
    assert count_changes(rows) == Counts(right=1)


def test_formulas():
    counts = Counts(right=6, wrong=2, missed=4)
    assert (counts.precision, counts.recall) == (0.75, 0.6)
    assert counts.f_half == pytest.approx(0.714, abs=0.0005)


def test_changing_nothing_has_perfect_precision_but_no_recall():
    nothing = Counts(missed=10)
    assert (nothing.precision, nothing.recall, nothing.f_half) == (1.0, 0.0, 0.0)


def test_scores_for_whole_sentences():
    rows = pd.DataFrame([
        ["She go.", "She goes.", "She goes.", False, "Agreement", "Agreement"],
        ["He go.", "He goes.", "He goes.", False, "Agreement", "Tense"],  # Wrong category.
        ["They goes.", "They goes.", "They go.", False, "Agreement", ""],
        ["We work.", "We work.", "We work.", True, "", ""],
        ["I rest.", "I rested.", "I rest.", True, "", "Tense"],           # Overcorrection.
    ], columns=["source", "output", "references", "is_correct", "categories",
                "output_categories"])
    assert count_exact_matches(rows) == 3
    assert count_overcorrections(rows) == (1, 2)
    assert count_right_categories(rows) == (1, 2)


def run_errant(folder, rows, *options):
    """Return right, wrong and missed as counted by ERRANT's own programs."""
    references = [row.split(" || ") for row in rows.references]
    size = max(map(len, references))
    columns = {"source": rows.source, "output": rows.output}
    # ERRANT needs equally many references everywhere. Repeating one changes nothing.
    columns |= {f"reference{place}": [(texts * size)[place] for texts in references]
                for place in range(size)}
    for name, lines in columns.items():
        (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")

    def run(program, *arguments):
        # These are the commands errant_parallel and errant_compare.
        code = f"from errant.commands.{program} import main; main()"
        return subprocess.run(
            [sys.executable, "-c", code, *arguments], cwd=folder,
            env={**os.environ, "PYTHONUTF8": "1"}, check=True, capture_output=True, text=True,
        ).stdout

    run("parallel_to_m2", "-tok", "-orig", "source", "-cor", "output", "-out", "made")
    run("parallel_to_m2", "-tok", "-orig", "source", "-cor", *list(columns)[2:],
        "-out", "needed")
    table = run("compare_m2", "-hyp", "made", "-ref", "needed", *options).strip().split("\n")
    return Counts(*map(int, table[2].split()[:3]))


@pytest.mark.slow
def test_agrees_with_errants_own_programs(tmp_path):
    """Uses the practice sentences: one person's correction plays the app's output."""
    tuning = pd.read_csv(TUNING_SET, keep_default_na=False)
    targets = tuning.targets.map(json.loads)
    rows = pd.DataFrame({
        "source": tuning.source,
        "output": targets.map(lambda texts: texts[0]),
        "references": targets.map(lambda texts: " || ".join(texts[1:] or texts)),
    })
    ours = count_changes(rows)
    assert ours.right and ours.wrong and ours.missed
    assert ours == run_errant(tmp_path, rows)
    assert count_changes(rows, only_place=True) == run_errant(tmp_path, rows, "-ds")


def test_sentence_list_judges_each_sentence():
    from evaluation.sentences import make_rows
    answers = pd.DataFrame([
        [1, "He go.", "He goes. || He went.", "He went.", "Verb", False],
        [2, "He go.", "He goes.", "He go.", "", False],
        [3, "He goes.", "He goes.", "He goes.", "", True],
    ], columns=["id", "source", "references", "output", "output_categories", "is_correct"])
    rows = make_rows(answers)
    assert rows[0][2] == ["He goes.", "He went."]
    assert [row[5] for row in rows] == ["Pass", "Fail", "Pass (left unchanged)"]
    assert rows[1][4] == "-"


def test_sentence_list_formats():
    from evaluation.sentences import to_html, to_markdown
    rows = [[1, "I <3 it.", ["I love it.", "I like it."], "I <3 it.", "-", "Fail"]]
    markdown = to_markdown(rows, "0 of 1")
    assert "I love it. <br>or I like it." in markdown and "**Fail**" in markdown
    html = to_html(rows, "0 of 1")
    assert "I &lt;3 it." in html and "<3" not in html  # A sentence is never read as HTML.
    assert '<td class="fail">Fail</td>' in html
