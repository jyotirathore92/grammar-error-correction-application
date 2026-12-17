"""Shows what a stricter or looser gate would do. Run with: python -m evaluation.overcorrection

It uses the practice sentences. Looking for a better cut-off with the test sentences would
be tuning on them, and they would no longer be a fair test.
"""
import json

import pandas as pd

from backend.nlp.edits import SourceSentence
from backend.nlp.hybrid_engine import CONFIG, HybridEngine
from dataset.prepare import TUNING_SET
from dataset.tune import ACCEPT_ALL, evaluate, prepare_sentence
from evaluation.run_modes import RESULTS
from evaluation.tables import make_table

REPORT = RESULTS / "overcorrection.md"
CUTOFFS = [ACCEPT_ALL, -4.0, -2.0, -1.0, 0.0, 1.0, 2.0, 3.0, 4.0]


def compare_cutoffs(practice, gap):
    """Return one table row per cut-off. The gap to the cut-off with support stays."""
    rows = []
    for cutoff in CUTOFFS:
        result = evaluate(practice, cutoff, cutoff - gap)
        rows.append(["No gate" if cutoff == ACCEPT_ALL else cutoff,
                     f"{result.changed_correct} of "
                     f"{sum(sentence.is_correct for sentence in practice)}",
                     result.right, result.wrong, f"{result.precision:.1%}",
                     f"{result.recall:.1%}", f"{result.f_half:.3f}"])
    return rows


def list_changes(sources, practice, cutoff, supported_cutoff):
    """Return every change suggested for a correct sentence, and the gate's decision."""
    rows = []
    for text, sentence in zip(sources, practice):
        if not sentence.is_correct:
            continue
        words = SourceSentence(text).words
        for (first, last, new), score, is_supported in sentence.suggestions:
            old = " ".join(word.text for word in words[first:last])
            limit = supported_cutoff if is_supported else cutoff
            rows.append([text, f"{old or '(nothing)'} → {new or '(removed)'}",
                         f"{score:.2f}", "Accepted" if score >= limit else "Rejected"])
    return rows


def main():
    table = pd.read_csv(TUNING_SET, keep_default_na=False)
    engine = HybridEngine.load()
    practice = [prepare_sentence(engine, row) for row in table.itertuples()]
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    lines = ["# Overcorrection on the practice sentences", "",
             f"Our app uses {config['cutoff']}, and {config['supported_cutoff']} with "
             "LanguageTool's support.", "",
             *make_table(["Cut-off", "Correct sentences changed", "Right", "Wrong",
                          "Precision", "Recall", "F0.5"],
                         compare_cutoffs(practice,
                                         config["cutoff"] - config["supported_cutoff"])),
             "## Changes suggested for correct sentences", "",
             *make_table(["Correct sentence", "Suggested change", "Score", "Gate"],
                         list_changes(table.source, practice, **config))]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
