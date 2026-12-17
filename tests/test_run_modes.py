"""Tests for running the modes, with fake tools. No model is loaded."""
import logging

import pytest

from backend.nlp.hybrid_engine import HybridEngine
from evaluation.run_modes import StopOnFailure, change_nothing, make_mode, make_raw_t5, run


class FakeT5:
    """Fixes the verb, but also adds a comma, which belongs to Other."""

    def suggest(self, sentence):
        return " " + sentence.replace("Today he go", "Today, he goes")


class BrokenT5:
    def suggest(self, sentence):
        raise ValueError("broken")


def make_engine(t5):
    return HybridEngine(t5, None, 1.0, 1.0, mode="t5")


def test_saves_the_answer_of_every_system():
    systems = {"change_nothing": change_nothing, "raw_t5": make_raw_t5(FakeT5()),
               "t5": make_mode(make_engine(FakeT5()))}
    rows = run(systems, [("test", 1, "Today he go.")])
    assert rows[["set", "id", "mode", "output", "output_categories"]].values.tolist() == [
        ["test", 1, "change_nothing", "Today he go.", ""],
        ["test", 1, "raw_t5", "Today, he goes.", ""],
        ["test", 1, "t5", "Today he goes.", "Subject-verb agreement"],  # No comma.
    ]


def test_stops_when_a_tool_fails():
    logger = logging.getLogger("backend.nlp.hybrid_engine")
    handler = StopOnFailure()
    logger.addHandler(handler)
    try:
        with pytest.raises(RuntimeError, match="Results would be wrong"):
            run({"t5": make_mode(make_engine(BrokenT5()))}, [])
    finally:
        logger.removeHandler(handler)
