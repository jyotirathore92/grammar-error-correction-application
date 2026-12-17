"""Finds the gate's cut-offs with the practice sentences. Run with: python -m dataset.tune"""
import json
from dataclasses import dataclass

import pandas as pd

from backend.nlp.categories import OTHER
from backend.nlp.edits import SourceSentence
from backend.nlp.gate import collect_candidates
from backend.nlp.hybrid_engine import CONFIG, HybridEngine
from dataset.prepare import PROJECT, TUNING_SET

REPORT = PROJECT / "docs" / "tuning-results.md"
CUTOFFS = [number / 4 for number in range(-40, 41)]  # -10 to 10, in steps of 0.25.
ACCEPT_ALL = float("-inf")
MIN_GAIN = 0.005  # A smaller gain in F0.5 is only a few edits, so it may be chance.


@dataclass(frozen=True)
class Practice:
    """One practice sentence: what the tools suggest, and what each person changed."""

    is_correct: bool
    suggestions: list  # (change, score, is_supported)
    people: list  # For each person: (all their changes, the changes we could make)


@dataclass(frozen=True)
class Result:
    """How good the corrections are with one pair of cut-offs."""

    cutoff: float
    supported_cutoff: float
    right: int
    wrong: int
    missed: int
    changed_correct: int  # Correct sentences that were changed: overcorrection.

    @property
    def precision(self):
        return divide(self.right, self.right + self.wrong)

    @property
    def recall(self):
        return divide(self.right, self.right + self.missed)

    @property
    def f_half(self):
        return f_half(self.right, self.wrong, self.missed)


def divide(part, whole):
    """Return part / whole. With nothing to judge, nothing went wrong, so return 1."""
    return part / whole if whole else 1.0


def f_half(right, wrong, missed):
    """Return F0.5, which combines both but values precision more than recall."""
    precision, recall = divide(right, right + wrong), divide(right, right + missed)
    return divide(1.25 * precision * recall, 0.25 * precision + recall) if right else (
        0.0 if wrong or missed else 1.0)


def get_change(edit):
    """Return what makes two edits the same: the place and the new words."""
    return edit.first, edit.last, edit.replacement


def prepare_sentence(engine, row):
    """Score the suggestions for one sentence. This is the slow part, so do it once."""
    source = SourceSentence(row.source)
    problems = engine.language_tool.find_problems(row.source)
    candidates = collect_candidates(source, engine.t5.suggest(row.source), problems, engine.t5)
    suggestions = [(get_change(decision.candidate.edit), decision.score,
                    decision.candidate.is_supported)
                   for decision in engine.gate.decide(source, candidates)]
    people = []
    for target in json.loads(row.targets):
        edits = source.find_edits(target)
        # The app never makes "Other" changes, so it is not blamed for missing them.
        people.append(({get_change(edit) for edit in edits},
                       {get_change(edit) for edit in edits if edit.category != OTHER}))
    return Practice(row.is_correct, suggestions, people)


def compare(accepted, people):
    """Count right, wrong and missed changes, against the person who agrees with us most.

    There are several good ways to correct a sentence, so matching one person is enough.
    """
    counts = [(len(accepted & all_changes), len(accepted - all_changes),
               len(possible - accepted)) for all_changes, possible in people]
    return max(counts, key=lambda count: (f_half(*count), count[0], -count[2]))


def evaluate(practice, cutoff, supported_cutoff):
    """Return the result for all practice sentences with one pair of cut-offs."""
    right = wrong = missed = changed_correct = 0
    for sentence in practice:
        accepted = {change for change, score, is_supported in sentence.suggestions
                    if score >= (supported_cutoff if is_supported else cutoff)}
        counts = compare(accepted, sentence.people)
        right, wrong, missed = right + counts[0], wrong + counts[1], missed + counts[2]
        changed_correct += sentence.is_correct and bool(accepted)
    return Result(cutoff, supported_cutoff, right, wrong, missed, changed_correct)


def find_best(practice):
    """Try every pair of cut-offs and return the results, the best one first.

    The cut-off with LanguageTool's support is never the higher one. If two pairs are
    equally good, the higher cut-offs win, because they change less.
    """
    results = [evaluate(practice, cutoff, supported)
               for cutoff in CUTOFFS for supported in CUTOFFS if supported <= cutoff]
    return sorted(results, key=lambda result: (
        result.f_half, result.cutoff, result.supported_cutoff), reverse=True)


def choose(best, current):
    """Keep the current cut-offs, unless the best ones are clearly better."""
    return best if best.f_half - current.f_half >= MIN_GAIN else current


def describe(name, result, correct_count):
    """Return one row of the results table."""
    return (f"| {name} | {result.cutoff} | {result.supported_cutoff} | {result.right} "
            f"| {result.wrong} | {result.missed} | {result.precision:.1%} "
            f"| {result.recall:.1%} | {result.f_half:.3f} "
            f"| {result.changed_correct} of {correct_count} |")


def main():
    rows = pd.read_csv(TUNING_SET, keep_default_na=False)
    engine = HybridEngine.load()
    practice = [prepare_sentence(engine, row) for row in rows.itertuples()]
    old = json.loads(CONFIG.read_text(encoding="utf-8"))
    results = find_best(practice)
    current = evaluate(practice, **old)
    chosen = choose(results[0], current)

    correct_count = sum(sentence.is_correct for sentence in practice)
    lines = ["# Tuning results", "",
             f"{len(practice)} practice sentences, {len(results)} pairs of cut-offs.", "",
             "| Setting | Cut-off | With support | Right | Wrong | Missed | Precision "
             "| Recall | F0.5 | Correct sentences changed |",
             "|---|---|---|---|---|---|---|---|---|---|",
             describe("No gate", evaluate(practice, ACCEPT_ALL, ACCEPT_ALL), correct_count),
             describe("Current", current, correct_count),
             *(describe(f"Number {place}", result, correct_count)
               for place, result in enumerate(results[:5], start=1)),
             "", f"Chosen: {chosen.cutoff}, and {chosen.supported_cutoff} with support. The "
             f"current cut-offs stay unless F0.5 improves by at least {MIN_GAIN}."]
    text = "\n".join(lines) + "\n"
    REPORT.parent.mkdir(exist_ok=True)  # docs/ is not in the repository.
    REPORT.write_text(text, encoding="utf-8")
    CONFIG.write_text(json.dumps({"cutoff": chosen.cutoff,
                                  "supported_cutoff": chosen.supported_cutoff}, indent=2)
                      + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
