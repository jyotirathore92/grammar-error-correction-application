"""Inspects, tidies and cleans the dataset, and saves the findings. Run with: python -m dataset.prepare"""
import re
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

from backend.nlp.preprocess import split_sentences
from dataset.download import load_raw

FINDINGS = Path(__file__).resolve().parent.parent / "docs" / "dataset-findings.md"
SEED = 42  # Fixed, so that every run picks the same random rows.

# The dataset puts spaces around punctuation and uses some odd characters. These rules
# are applied in order and never touch a word, its form, its case or the word order.
TIDY_RULES = [
    (r"``|''", '"'),                              # ``modern''  -> "modern"
    (r"`|&raspsquo;", "'"),                       # it`s        -> it's
    (r"(?<=\d) (?=\d)", ""),                      # 5 0 years   -> 50 years
    (r" (?=[.,;:?!%)])", ""),                     # car .       -> car.
    (r"(?<=\() ", ""),                            # ( and       -> (and
    (r" (?=(?:n't|'(?:s|re|m|ll|ve|d))\b)", ""),  # do n't      -> don't
    (r"(?<=s) ' ", "' "),                         # students ' ideas -> students' ideas
    (r'" ([^"]*?) ?"', r'"\1"'),                  # " modern "  -> "modern"
    (r"\s+", " "),                                # extra spaces
]


def inspect(raw):
    """Describe the raw data as Markdown lines, without changing it."""
    pair = ["input", "target"]
    in_both = set(raw[raw.file == "train_updated.csv"].input) & set(
        raw[raw.file == "eval_updated.csv"].input)
    lines = ["## Raw data", ""]
    for name, rows in raw.groupby("file", sort=False):
        lines.append(f"- {name}: {len(rows)} rows")
    lines += [
        f"- Columns: {', '.join(pair)}",
        f"- Missing values: {raw[pair].isna().sum().sum()}",
        f"- Exact duplicate pairs: {raw.duplicated(pair).sum()}",
        f"- Different input sentences: {raw.input.nunique()}",
        f"- Input sentences found in both files: {len(in_both)}",
        # Ignore outer spaces, because every input seems to start with one.
        f"- Pairs where both sides are the same: "
        f"{(raw.input.str.strip() == raw.target.str.strip()).sum()}",
    ]
    for column in pair:
        words = raw[column].str.split().str.len()
        lines.append(f"- Words per {column}: shortest {words.min()}, "
                     f"median {words.median():.0f}, longest {words.max()}")
    lines += ["", "### 10 random rows", ""]
    for row in raw.sample(10, random_state=SEED).itertuples():
        lines += [f"- input: `{row.input}`", f"  - target: `{row.target}`"]
    return lines


def tidy(text):
    """Make the text look as a user would type it, without changing any grammar."""
    for pattern, replacement in TIDY_RULES:
        text = re.sub(pattern, replacement, text)
    return text.strip()


def count_changes(source, target):
    """Count the words and punctuation marks that were added, removed or replaced."""
    before, after = (re.findall(r"\w+|[^\w\s]", text) for text in (source, target))
    steps = SequenceMatcher(None, before, after, autojunk=False).get_opcodes()
    return sum(max(end1 - start1, end2 - start2)
               for kind, start1, end1, start2, end2 in steps if kind != "equal")


def choose_target(source, targets):
    """Return the simplest real correction: our app should fix grammar, not rewrite.

    People who changed nothing are skipped, as they may have missed a mistake that
    others fixed. If nobody changed anything, the sentence is already correct.
    """
    changed = [target for target in targets if target != source]
    return min(changed, key=lambda target: count_changes(source, target), default=source)


def clean(raw):
    """Return one row per sentence, and Markdown lines saying what was done."""
    pairs = pd.DataFrame({"source": raw.input.map(tidy), "target": raw.target.map(tidy)})
    # A usable pair has text, with at least one letter, on both sides.
    has_text = pairs.source.str.contains("[A-Za-z]", na=False) & pairs.target.str.contains(
        "[A-Za-z]", na=False)
    usable = pairs[has_text]

    rows = []
    for source, group in usable.groupby("source", sort=False):
        targets = list(group.target)
        target = choose_target(source, targets)
        rows.append({"source": source, "target": target, "targets": targets,
                     "is_correct": target == source})
    cleaned = pd.DataFrame(rows)

    lines = ["", "## Cleaning", "",
             f"- Rows before: {len(raw)}",
             f"- Removed, missing or without any letters: {len(raw) - len(usable)}",
             f"- Merged, same sentence corrected by several people: "
             f"{len(usable) - len(cleaned)}",
             f"- Sentences after: {len(cleaned)}",
             f"- Already correct (nobody changed them): {cleaned.is_correct.sum()}",
             f"- With a correction: {(~cleaned.is_correct).sum()}",
             "", "### 10 random cleaned sentences", ""]
    for row in cleaned.sample(10, random_state=SEED).itertuples():
        lines += [f"- source: `{row.source}`", f"  - target: `{row.target}`"]
    return cleaned, lines


def keep_single_sentences(cleaned):
    """Keep rows with exactly one sentence on both sides, and say how many were left out.

    In longer texts, a sentence could be compared with the wrong correction.
    """
    def is_single(text):
        return len(split_sentences(text)) == 1

    single = cleaned[cleaned.source.map(is_single) & cleaned.target.map(is_single)]
    lines = ["", "## Preprocessing", "",
             f"- Left out, more than one sentence: {len(cleaned) - len(single)}",
             f"- Sentences ready to use: {len(single)}",
             f"- Already correct: {single.is_correct.sum()}",
             f"- With a correction: {(~single.is_correct).sum()}"]
    return single, lines


def main():
    raw = load_raw()
    cleaned, cleaning = clean(raw)
    _, preprocessing = keep_single_sentences(cleaned)  # Step 4 will use the rows.
    lines = ["# Dataset findings", "", *inspect(raw), *cleaning, *preprocessing]
    text = "\n".join(lines) + "\n"
    FINDINGS.parent.mkdir(exist_ok=True)
    FINDINGS.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
