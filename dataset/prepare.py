"""Prepares the dataset, saving the findings and the practice sentences. Run with: python -m dataset.prepare"""
import json
import re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

from backend.nlp.categories import CATEGORIES, OTHER, SPELLING, find_edits
from backend.nlp.preprocess import split_sentences
from dataset.download import load_raw

PROJECT = Path(__file__).resolve().parent.parent
FINDINGS = PROJECT / "docs" / "dataset-findings.md"
TUNING_SET = PROJECT / "data" / "tuning_set.csv"
# T5's authors published their training code, and it trains on this file. T5 may therefore
# remember its answers, which would make T5's scores look better than they are.
T5_TRAINING_FILE = "train_updated.csv"
MISTAKE_COUNT = 200  # Practice sentences that contain mistakes.
CORRECT_COUNT = 100  # Practice sentences that the app should leave alone.
SEED = 42  # Fixed, so that every run picks the same random rows.
MIN_PEOPLE = 2  # A type of mistake counts if at least this many of the 4 people fixed it.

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
    pairs = pd.DataFrame({"source": raw.input.map(tidy), "target": raw.target.map(tidy),
                          "file": raw.file})
    # A usable pair has text, with at least one letter, on both sides.
    has_text = pairs.source.str.contains("[A-Za-z]", na=False) & pairs.target.str.contains(
        "[A-Za-z]", na=False)
    usable = pairs[has_text]

    rows = []
    for source, group in usable.groupby("source", sort=False):
        targets = list(group.target)
        target = choose_target(source, targets)
        rows.append({"source": source, "target": target, "targets": targets,
                     "is_correct": target == source,
                     "seen_by_t5": (group.file == T5_TRAINING_FILE).any()})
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


def label(single):
    """Add each sentence's labelled edits, and the types of mistake people agreed on."""
    labelled = single.copy()
    # One list of edits per person, in the same order as the targets.
    labelled["edits"] = [
        [find_edits(row.source, target) for target in row.targets]
        for row in single.itertuples()
    ]
    labelled["categories"] = labelled.edits.map(agreed_categories)
    return labelled


def agreed_categories(edits_per_person):
    """Return the types that at least MIN_PEOPLE fixed, each counted once per sentence."""
    people = Counter()
    for edits in edits_per_person:
        # A set, so that one person fixing two articles still counts as one person.
        people.update({edit.category for edit in edits})
    return sorted(category for category, count in people.items() if count >= MIN_PEOPLE)


def find_example(rows, category):
    """Return a sentence and its change, preferring the change most people agreed on."""
    def top_change(row):
        changes = Counter()
        for edits in row.edits:
            # dict.fromkeys: each person counts once, in a fixed order on every run.
            changes.update(dict.fromkeys((edit.original, edit.replacement)
                                         for edit in edits if edit.category == category)
                           .keys())
        return changes.most_common(1)[0]

    # Of the equally agreed ones, the shortest sentence is the easiest to read.
    best = max(rows.itertuples(), key=lambda row: (top_change(row)[1], -len(row.source)))
    (original, replacement), _ = top_change(best)
    return best.source, f"{original or '(missing)'} → {replacement or '(removed)'}"


def count_categories(labelled):
    """Return Markdown lines with the number of sentences that have each type."""
    lines = ["", "## Types of mistake", "",
             f"A type counts once per sentence, if at least {MIN_PEOPLE} of the 4 people "
             "fixed it. A sentence can have several types, so the percentages add up to "
             "more than 100.", "",
             "| Type | Sentences | Percent | Example sentence | Change |",
             "|---|---|---|---|---|"]
    names = dict.fromkeys([*CATEGORIES.values(), SPELLING, OTHER])  # Each name once, in order.
    tables = {name: labelled[labelled.categories.map(lambda found: name in found)]
              for name in names}
    for name, rows in sorted(tables.items(), key=lambda item: -len(item[1])):
        sentence, change = find_example(rows, name)
        lines.append(f"| {name} | {len(rows)} | {len(rows) / len(labelled):.1%} "
                     f"| {sentence} | {change} |")
    none = (labelled.categories.str.len() == 0).sum()
    return lines + ["", f"Sentences with no agreed type: {none}"]


def keep_unseen(labelled):
    """Keep the sentences that T5 was probably not trained on, and say how many."""
    unseen = labelled[~labelled.seen_by_t5]
    lines = ["", "## Sentences T5 has probably not seen", "",
             f"- Left out, from {T5_TRAINING_FILE}: {len(labelled) - len(unseen)}",
             f"- Available for the practice sentences: {len(unseen)}",
             f"- Already correct: {unseen.is_correct.sum()}"]
    return unseen, lines


def choose_with_mistakes(labelled, total):
    """Choose sentences with mistakes, shared as evenly as possible over the seven types.

    The rarest type goes first, before its few sentences are used up by the others.
    """
    def having(name):
        return labelled[labelled.categories.map(lambda found: name in found)]

    names = sorted(dict.fromkeys(CATEGORIES.values()), key=lambda name: len(having(name)))
    chosen = []
    for position, name in enumerate(names):
        share = (total - len(chosen)) // (len(names) - position)
        available = having(name).drop(index=chosen, errors="ignore")
        chosen += list(available.sample(min(share, len(available)), random_state=SEED).index)
    return labelled.loc[chosen]


def choose_correct(labelled, used, total):
    """Choose correct sentences: those nobody changed, then corrections two people share.

    The second kind comes only from unused sentences. It is marked, because a
    corrected sentence can still contain a mistake.
    """
    unchanged = labelled[labelled.is_correct]
    unchanged = unchanged.sample(min(total, len(unchanged)), random_state=SEED)
    shared = labelled[~labelled.is_correct & ~labelled.index.isin(used)
                      & labelled.apply(lambda row: row.targets.count(row.target) >= 2, axis=1)]
    shared = shared.sample(total - len(unchanged), random_state=SEED)
    return pd.concat([unchanged.assign(from_correction=False),
                      shared.assign(source=shared.target, from_correction=True)])


def build_tuning_set(labelled, mistake_count=MISTAKE_COUNT, correct_count=CORRECT_COUNT):
    """Return the practice sentences for adjusting the engine in Task 2B."""
    mistakes = choose_with_mistakes(labelled, mistake_count)
    correct = choose_correct(labelled, mistakes.index, correct_count)
    rows = []
    for row in mistakes.itertuples():
        # Leave out "no change": it would reward the app for missing the mistake.
        targets = [target for target in dict.fromkeys(row.targets) if target != row.source]
        rows.append([row.source, row.target, json.dumps(targets),
                     "; ".join(row.categories), False, False])
    for row in correct.itertuples():
        rows.append([row.source, row.source, json.dumps([row.source]),
                     "", True, row.from_correction])
    table = pd.DataFrame(rows, columns=[
        "source", "target", "targets", "categories", "is_correct", "from_correction"])
    table.insert(0, "id", range(1, len(table) + 1))
    return table


def describe_tuning_set(table):
    """Return Markdown lines that summarise the practice sentences."""
    types = Counter(name for names in table.categories if names for name in names.split("; "))
    return ["", "## Practice sentences (tuning set)", "",
            f"- With mistakes: {(~table.is_correct).sum()}",
            f"- Correct, nobody changed them: {(table.is_correct & ~table.from_correction).sum()}",
            f"- Correct, taken from a shared correction: {table.from_correction.sum()}",
            "", "| Type | Sentences |", "|---|---|",
            *(f"| {name} | {count} |" for name, count in types.most_common())]


def main():
    raw = load_raw()
    cleaned, cleaning = clean(raw)
    single, preprocessing = keep_single_sentences(cleaned)
    labelled = label(single)
    unseen, leaving_out = keep_unseen(labelled)
    tuning_set = build_tuning_set(unseen)
    tuning_set.to_csv(TUNING_SET, index=False, lineterminator="\n")
    lines = ["# Dataset findings", "", *inspect(raw), *cleaning, *preprocessing,
             *count_categories(labelled), *leaving_out,
             *describe_tuning_set(tuning_set)]
    text = "\n".join(lines) + "\n"
    FINDINGS.parent.mkdir(exist_ok=True)
    FINDINGS.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
