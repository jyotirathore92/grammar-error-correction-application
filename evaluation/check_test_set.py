"""Checks the test set before we freeze it. Run with: python -m evaluation.check_test_set"""
from pathlib import Path

import pandas as pd

from backend.nlp.categories import CATEGORIES, OTHER, SPELLING
from dataset.prepare import TUNING_SET

FOLDER = Path(__file__).resolve().parent
TEST_SET = FOLDER / "test_set.csv"
BRIEF_CASES = FOLDER / "brief_cases.csv"
SEPARATOR = " || "  # Between the accepted corrections of one sentence.
KNOWN = {*CATEGORIES.values(), SPELLING, OTHER}


def simplify(sentence):
    """Return only the words, so that capitals and punctuation cannot hide a repeat."""
    return " ".join("".join(letter for letter in sentence.lower()
                            if letter.isalnum() or letter.isspace()).split())


def check_row(row):
    """Return the problems in one row."""
    references = row.references.split(SEPARATOR)
    categories = set(row.categories.split("; ")) if row.categories else set()
    problems = []
    if not row.source.strip() or not all(text.strip() for text in references):
        problems.append("an empty sentence or reference")
    if row.is_correct and (references != [row.source] or categories):
        problems.append("correct, so it needs itself as reference and no category")
    if not row.is_correct and (row.source in references or not categories):
        problems.append("has a mistake, so it needs a correction and a category")
    if categories - KNOWN:
        problems.append(f"unknown category {sorted(categories - KNOWN)}")
    return [f"Sentence {row.id}: {problem}" for problem in problems]


def find_problems(rows, used):
    """Return every problem in the test set. used holds sentences the app has seen."""
    problems = [problem for row in rows.itertuples() for problem in check_row(row)]
    simple = rows.source.map(simplify)
    seen = {simplify(sentence) for sentence in used}
    for number in rows.id[rows.id.duplicated()]:
        problems.append(f"Sentence {number}: the id is used twice")
    for number in rows.id[simple.duplicated()]:
        problems.append(f"Sentence {number}: appears twice")
    for number in rows.id[simple.isin(seen)]:
        problems.append(f"Sentence {number}: is also in the tuning set or the brief")
    return problems


def main():
    rows = pd.read_csv(TEST_SET, keep_default_na=False)
    tuning = pd.read_csv(TUNING_SET, keep_default_na=False)
    brief = pd.read_csv(BRIEF_CASES, keep_default_na=False)
    problems = find_problems(rows, [*tuning.source, *tuning.target,
                                    *brief.source, *brief.expected])
    print(f"{len(rows)} sentences: {(~rows.is_correct).sum()} with mistakes, "
          f"{rows.is_correct.sum()} correct")
    print(rows.categories[~rows.is_correct].str.split("; ").explode().value_counts().to_string())
    print("\n".join(problems) or "No problems found.")


if __name__ == "__main__":
    main()
