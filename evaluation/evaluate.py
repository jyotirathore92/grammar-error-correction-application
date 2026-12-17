"""Calculates the scores of the app. ERRANT finds the changes, not our own engine code."""
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache

from backend.nlp.categories import get_annotator, get_category
from evaluation.check_test_set import SEPARATOR


@dataclass(frozen=True)
class Counts:
    """The changes in one or more sentences, with the same formulas as ERRANT."""

    right: int = 0   # Made and needed: a true positive.
    wrong: int = 0   # Made but not needed: a false positive.
    missed: int = 0  # Needed but not made: a false negative.

    def __add__(self, other):
        return Counts(self.right + other.right, self.wrong + other.wrong,
                      self.missed + other.missed)

    @property
    def precision(self):
        """Of the changes made, how many were right? With no wrong ones, this is 1."""
        return self.right / (self.right + self.wrong) if self.wrong else 1.0

    @property
    def recall(self):
        """Of the changes needed, how many were made?"""
        return self.right / (self.right + self.missed) if self.missed else 1.0

    @property
    def f_half(self):
        """Both together, with precision counting more than recall."""
        precision, recall = self.precision, self.recall
        if precision + recall == 0:
            return 0.0
        return 1.25 * precision * recall / (0.25 * precision + recall)


@lru_cache(maxsize=None)
def find_changes(source, text):
    """Return ERRANT's changes from source to text, as (start, end, new words, type).

    Our own code only gives ERRANT's type codes the names of our categories.
    """
    if source == text:
        return ()
    annotator = get_annotator()
    before, after = (annotator.parse(words, tokenise=True) for words in (source, text))
    return tuple((edit.o_start, edit.o_end, edit.c_str,
                  get_category(edit.type, edit.o_str, edit.c_str))
                 for edit in annotator.annotate(before, after))


def compare(made, needed, only_place=False):
    """Count the right, wrong and missed changes against one accepted correction.

    only_place gives detection: the right place is enough, even with the wrong new words.
    """
    size = 2 if only_place else 3
    made, needed = (Counter(change[:size] for change in changes)
                    for changes in (made, needed))
    return Counts(sum(count for change, count in needed.items() if change in made),
                  sum(count for change, count in made.items() if change not in needed),
                  sum(count for change, count in needed.items() if change not in made))


def match_references(rows, only_place=False):
    """Return (changes made, changes needed) for each row, using its best reference.

    As in ERRANT, the best reference is the one that gives the best total so far.
    """
    total, matches = Counts(), []
    for row in rows.itertuples():
        made = find_changes(row.source, row.output)
        options = [find_changes(row.source, reference)
                   for reference in row.references.split(SEPARATOR)]

        def rank(needed):
            counts = compare(made, needed, only_place)
            # ERRANT rounds to 4 digits here, which can decide between two references.
            return (round((total + counts).f_half, 4), counts.right, -counts.wrong,
                    -counts.missed)

        best = max(options, key=rank)
        total += compare(made, best, only_place)
        matches.append((made, best))
    return matches


def count_changes(rows, only_place=False):
    """Return the total counts. Each row has a source, an output and its references."""
    return sum((compare(made, needed, only_place)
                for made, needed in match_references(rows, only_place)), Counts())


def count_by_category(rows):
    """Return the counts for each category.

    As in ERRANT, a wrong change counts for the type of change that was made. "go ->
    went" is wrong for tense, while the missing "go -> goes" is missed for agreement.
    """
    result = {}
    for made, needed in match_references(rows):
        for name in {change[3] for change in (*made, *needed)}:
            counts = Counts(
                right=sum(change[3] == name and change[:3] in {m[:3] for m in made}
                          for change in needed),
                wrong=sum(change[3] == name and change[:3] not in {n[:3] for n in needed}
                          for change in made),
                missed=sum(change[3] == name and change[:3] not in {m[:3] for m in made}
                           for change in needed))
            result[name] = result.get(name, Counts()) + counts
    return result


def is_exact(row):
    """Say whether the whole sentence matches an accepted correction."""
    return row.output in row.references.split(SEPARATOR)


def count_exact_matches(rows):
    """Return how many whole sentences are exactly right."""
    return sum(is_exact(row) for row in rows.itertuples())


def count_overcorrections(rows):
    """Return how many correct sentences were changed, and how many there are."""
    correct = rows[rows.is_correct]
    return int((correct.source != correct.output).sum()), len(correct)


def count_right_categories(rows):
    """Return for how many fully corrected sentences the categories are right too.

    Only these sentences count, because the test set names the categories per sentence,
    and not for each change.
    """
    fixed = [row for row in rows.itertuples() if not row.is_correct and is_exact(row)]
    right = sum(set(row.output_categories.split("; ")) == set(row.categories.split("; "))
                for row in fixed)
    return right, len(fixed)
