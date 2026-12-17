"""Shows where each failed sentence went wrong. Run with: python -m evaluation.trace"""
import json

import pandas as pd

from backend.nlp.correctors import LanguageToolCorrector, T5Corrector
from backend.nlp.edits import SourceSentence
from backend.nlp.gate import Gate, collect_candidates
from backend.nlp.hybrid_engine import CONFIG, is_all_capitals, to_normal_case
from evaluation.check_test_set import TEST_SET
from evaluation.evaluate import is_exact
from evaluation.run_modes import PREDICTIONS, RESULTS

TRACES = RESULTS / "traces.md"


def show(old, new):
    """Return a change as text."""
    return f"`{old or '(nothing)'}` → `{new or '(removed)'}`"


def trace(sentence, t5, language_tool, gate):
    """Return Markdown lines with what each step did to one sentence."""
    if is_all_capitals(sentence):
        sentence = to_normal_case(sentence)  # As the engine does.
    source = SourceSentence(sentence)
    suggestion = t5.suggest(sentence)
    problems = language_tool.find_problems(sentence)
    decisions = gate.decide(source, collect_candidates(source, suggestion, problems, t5))
    lines = [f"- T5 suggests: {suggestion.strip()}"]
    lines += [f"  - {show(edit.original, edit.replacement)}, {edit.category}"
              for edit in source.find_edits(suggestion)]
    lines += [f"- LanguageTool: `{sentence[problem.start:problem.end]}` → "
              f"{', '.join(problem.replacements)}" for problem in problems] or [
              "- LanguageTool: nothing"]
    for decision in decisions:
        edit = decision.candidate.edit
        support = " with support" if decision.candidate.is_supported else ""
        lines.append(f"- Gate: {show(edit.original, edit.replacement)} scores "
                     f"{decision.score:.2f}{support}, "
                     f"{'accepted' if decision.is_accepted else 'rejected'}")
    return lines if decisions else [*lines, "- Gate: nothing to decide"]


def find_failures():
    """Return the sentences that our app, or raw T5, did not get exactly right."""
    answers = pd.read_csv(PREDICTIONS, keep_default_na=False)
    answers = answers[answers["set"] == "test"].merge(
        pd.read_csv(TEST_SET, keep_default_na=False), on="id", validate="many_to_one")
    ours = answers[answers["mode"] == "hybrid"]
    raw = answers[answers["mode"] == "raw_t5"]
    failed = {row.id for row in [*ours.itertuples(), *raw.itertuples()] if not is_exact(row)}
    return ours[ours.id.isin(failed)].merge(raw[["id", "output"]], on="id",
                                          suffixes=("", "_raw"))


def main():
    t5, language_tool = T5Corrector(), LanguageToolCorrector()
    gate = Gate(t5, **json.loads(CONFIG.read_text(encoding="utf-8")))
    lines = ["# What happened to each failed sentence", ""]
    for row in find_failures().itertuples():
        lines += [f"## {row.id}. {row.source}", "", f"- Expected: {row.references}",
                  f"- Our app: {row.output}", f"- Raw T5: {row.output_raw}",
                  *trace(row.source, t5, language_tool, gate), ""]
    TRACES.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
