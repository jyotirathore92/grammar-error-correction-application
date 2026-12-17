"""Makes the result tables from the saved answers. Run with: python -m evaluation.tables"""
import pandas as pd

from evaluation.check_test_set import BRIEF_CASES, TEST_SET
from evaluation.evaluate import (
    Counts, count_by_category, count_changes, count_exact_matches, count_overcorrections,
    count_right_categories,
)
from evaluation.run_modes import PREDICTIONS, RESULTS

TABLES = RESULTS / "tables.md"
NAMES = {"change_nothing": "Change nothing", "raw_t5": "Raw T5",
         "languagetool": "LanguageTool", "t5": "T5, without Other",
         "hybrid_no_gate": "Hybrid, no gate", "hybrid": "**Hybrid (our app)**"}


def make_table(header, rows):
    """Return a Markdown table as lines."""
    return [f"| {' | '.join(header)} |", "|" + "---|" * len(header),
            *(f"| {' | '.join(map(str, row))} |" for row in rows), ""]


def share(part, whole):
    """Return the count beside the percentage, because the test set is small."""
    return f"{part} of {whole} ({part / whole:.0%})" if whole else "-"


def describe(counts):
    """Return precision, recall and F0.5 as text. Without any change they mean little."""
    return [f"{counts.precision:.1%}", f"{counts.recall:.1%}", f"{counts.f_half:.3f}"]


def compare_modes(test):
    """Table 1: every mode with every score."""
    rows, detection = [], []
    for mode, name in NAMES.items():
        answers = test[test["mode"] == mode]
        counts = count_changes(answers)
        has_categories = (answers.output_categories != "").any()
        rows.append([name, counts.right, counts.wrong, counts.missed, *describe(counts),
                     share(count_exact_matches(answers), len(answers)),
                     share(*count_overcorrections(answers)),
                     share(*count_right_categories(answers)) if has_categories else "-",
                     f"{answers.seconds.mean():.2f} s"])
        detection.append([name, *describe(count_changes(answers, only_place=True))])
    scores = ["Precision", "Recall", "F0.5"]
    return ["## 1. All modes", "", *make_table(
        ["Mode", "Right", "Wrong", "Missed", *scores, "Exact match",
         "Correct sentences changed", "Right category", "Time"], rows),
        "Detection: the right place is enough, even with the wrong new words.", "",
        *make_table(["Mode", *scores], detection)]


def compare_categories(test):
    """Table 2: our app for each type of mistake."""
    found = count_by_category(test[test["mode"] == "hybrid"])
    ordered = sorted(found.items(), key=lambda item: -(item[1].right + item[1].missed))
    rows = [[name, counts.right + counts.missed, counts.right, counts.wrong, counts.missed,
             share(counts.right, counts.right + counts.missed)] for name, counts in ordered]
    total = sum(found.values(), Counts())
    rows.append(["**Total**", total.right + total.missed, total.right, total.wrong,
                 total.missed, share(total.right, total.right + total.missed)])
    return ["## 2. Our app by type of mistake", "", *make_table(
        ["Type (named by ERRANT)", "Needed", "Right", "Wrong", "Missed", "Recall"], rows)]


def show_brief(brief):
    """Table 3: the sentences from the brief, which we knew while building the app."""
    answers = brief[brief["mode"] == "hybrid"]
    rows = [[row.id, row.source, row.expected, row.output,
             "Pass" if row.output == row.expected else "**Fail**"]
            for row in answers.itertuples()]
    return ["## 3. The 10 sentences from the brief", "", *make_table(
        ["No.", "Input", "Expected", "Actual", "Result"], rows)]


def main():
    predictions = pd.read_csv(PREDICTIONS, keep_default_na=False)
    test, brief = (
        predictions[predictions["set"] == name].merge(
            pd.read_csv(path, keep_default_na=False), on="id", validate="many_to_one")
        for name, path in (("test", TEST_SET), ("brief", BRIEF_CASES)))
    lines = ["# Evaluation results", "", *compare_modes(test), *compare_categories(test),
             *show_brief(brief)]
    text = "\n".join(lines)
    TABLES.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
