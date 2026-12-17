"""Runs the test sentences through every mode and saves the answers, without any scores.

Run with: python -m evaluation.run_modes
"""
import json
import logging
import platform
import subprocess
import time
from datetime import datetime
from importlib.metadata import version

import pandas as pd

from backend.nlp.correctors import (
    LANGUAGE_TOOL_VERSION, T5_MODEL, T5_REVISION, LanguageToolCorrector, T5Corrector,
)
from backend.nlp.hybrid_engine import CONFIG, MODES, HybridEngine
from evaluation.check_test_set import BRIEF_CASES, FOLDER, TEST_SET

RESULTS = FOLDER / "results"
PREDICTIONS = RESULTS / "predictions.csv"
SETTINGS = RESULTS / "settings.json"
PACKAGES = ["errant", "language_tool_python", "spacy", "torch", "transformers"]


class StopOnFailure(logging.Handler):
    """Stops the run if a tool fails. The app would continue with the other tool, which
    is good for a user but would give us wrong results without any warning."""

    def emit(self, record):
        raise RuntimeError(f"Results would be wrong: {record.getMessage()}")


def change_nothing(sentence):
    """The baseline: every useful mode must do better than this."""
    return sentence, ""


def make_raw_t5(t5):
    """Return T5 as it comes. Our "t5" mode already blocks the category Other."""
    return lambda sentence: (t5.suggest(sentence).strip(), "")


def make_mode(engine):
    """Return a function that gives the corrected sentence and the categories."""
    def correct(sentence):
        result = engine.correct(sentence)
        categories = dict.fromkeys(error.category for error in result.errors)
        return result.corrected, "; ".join(categories)
    return correct


def make_systems():
    """Return everything we compare. All modes share the same two tools."""
    t5, language_tool = T5Corrector(), LanguageToolCorrector()
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    systems = {"change_nothing": change_nothing, "raw_t5": make_raw_t5(t5)}
    for mode in MODES:
        systems[mode] = make_mode(HybridEngine(t5, language_tool, mode=mode, **config))
    return systems


def run(systems, sentences):
    """Return one row for each system and sentence. sentences: (set, id, source)."""
    rows = []
    for name, correct in systems.items():
        correct("This is a test.")  # The first call is slow, so it is not measured.
        for set_name, number, source in sentences:
            start = time.perf_counter()
            output, categories = correct(source)
            seconds = time.perf_counter() - start
            rows.append([set_name, number, name, output, categories, round(seconds, 3)])
    return pd.DataFrame(rows, columns=[
        "set", "id", "mode", "output", "output_categories", "seconds"])


def get_settings():
    """Return everything that someone needs to repeat this run."""
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                            check=True, cwd=FOLDER).stdout.strip()
    return {
        "date": datetime.now().astimezone().isoformat(timespec="seconds"),
        "git_commit": commit,
        "cutoffs": json.loads(CONFIG.read_text(encoding="utf-8")),
        "t5_model": T5_MODEL,
        "t5_revision": T5_REVISION,
        "language_tool": LANGUAGE_TOOL_VERSION,
        "python": platform.python_version(),
        "packages": {name: version(name) for name in PACKAGES},
    }


def main():
    sentences = [(name, row.id, row.source)
                 for name, path in (("test", TEST_SET), ("brief", BRIEF_CASES))
                 for row in pd.read_csv(path, keep_default_na=False).itertuples()]
    logging.getLogger("backend.nlp.hybrid_engine").addHandler(StopOnFailure())
    predictions = run(make_systems(), sentences)
    RESULTS.mkdir(exist_ok=True)
    predictions.to_csv(PREDICTIONS, index=False, lineterminator="\n")
    SETTINGS.write_text(json.dumps(get_settings(), indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(predictions)} answers.")
    print(predictions.groupby("mode", sort=False).seconds.mean().round(2).to_string())


if __name__ == "__main__":
    main()
