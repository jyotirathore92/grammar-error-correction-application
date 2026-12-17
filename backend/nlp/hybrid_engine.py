"""The real grammar engine: joins T5, LanguageTool, the gate and the explanations."""
import json
import logging
import re
from dataclasses import replace
from pathlib import Path

from backend.nlp.correctors import LanguageToolCorrector, T5Corrector
from backend.nlp.edits import SourceSentence
from backend.nlp.engine import GrammarError, SentenceResult, apply_errors
from backend.nlp.explain import explain
from backend.nlp.gate import Gate, collect_candidates

CONFIG = Path(__file__).with_name("config.json")
# The app uses "hybrid". The others exist to be compared with it in the evaluation.
MODES = ("languagetool", "t5", "hybrid_no_gate", "hybrid")

logger = logging.getLogger(__name__)


class HybridEngine:
    """Fits the GrammarEngine interface by having the same correct() method."""

    def __init__(self, t5, language_tool, cutoff, supported_cutoff, mode="hybrid"):
        """Use load() for the real tools; tests pass in fake ones. A tool may be None."""
        if mode not in MODES:
            raise ValueError(f"Unknown mode: {mode}")
        self.t5 = t5 if mode != "languagetool" else None
        self.language_tool = language_tool if mode != "t5" else None
        if not self.t5 and not self.language_tool:
            raise RuntimeError("No correction tool is available.")
        has_gate = mode == "hybrid" and self.t5
        self.gate = Gate(self.t5, cutoff, supported_cutoff) if has_gate else None

    @classmethod
    def load(cls, mode="hybrid"):
        """Start the real tools. This is slow, so call it once, when the app starts."""
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
        engine = cls(attempt(T5Corrector), attempt(LanguageToolCorrector), mode=mode, **config)
        engine.correct("This is a test.")  # The first check is slow; do it before any user.
        return engine

    def correct(self, sentence):
        """Find, classify, correct and explain the errors in one sentence."""
        if is_all_capitals(sentence):
            return restore_capitals(sentence, self.check(to_normal_case(sentence)))
        return self.check(sentence)

    def check(self, sentence):
        """Do the work of correct(), for a sentence in normal case."""
        suggestion = self.t5 and attempt(self.t5.suggest, sentence)
        problems = self.language_tool and attempt(self.language_tool.find_problems, sentence)
        if suggestion is None and problems is None:
            # Never answer "No error" for a sentence that nothing has checked.
            raise RuntimeError("No tool could check the sentence.")

        source = SourceSentence(sentence)
        # If T5 failed on this sentence, it cannot score it either.
        t5 = self.t5 if suggestion is not None else None
        candidates = collect_candidates(source, suggestion, problems or [], t5)
        if self.gate and t5:
            candidates = [decision.candidate for decision in self.gate.decide(source, candidates)
                          if decision.is_accepted]
        return build_result(source, candidates)


def is_all_capitals(sentence):
    """Say whether every letter is a capital. One word alone may be a name, like "NASA"."""
    return sentence.isupper() and len(sentence.split()) > 1


def to_normal_case(sentence):
    """Return the sentence as it is usually written: the tools know little else.

    This loses nothing, because capitals mean nothing if every letter is one. The length
    must stay the same, so that the positions of errors still fit the typed sentence.
    """
    small = "".join(letter.lower() if len(letter.lower()) == 1 else letter
                    for letter in sentence)
    small = re.sub(r"\bi\b", "I", small)
    first = next(index for index, letter in enumerate(small) if letter.isalpha())
    return small[:first] + sentence[first] + small[first + 1:]


def restore_capitals(sentence, result):
    """Return the result for the sentence as it was typed, in capitals."""
    errors = [replace(error, original=sentence[error.start:error.end],
                      replacement=error.replacement.upper()) for error in result.errors]
    # "usa" -> "USA" was only wrong in our copy, not in what the user typed.
    errors = [error for error in errors if error.original != error.replacement]
    return SentenceResult(sentence, apply_errors(sentence, errors), errors)


def attempt(action, *arguments):
    """Run one tool. If it fails, log why and return None, so the other can continue."""
    try:
        return action(*arguments)
    except Exception:
        logger.exception("A correction tool failed")
        return None


def build_result(source, candidates):
    """Apply the accepted edits and describe each one for the user."""
    explanations = {id(candidate.edit): explain(candidate.edit, candidate.message)
                    for candidate in candidates}
    corrected, placed = source.apply([candidate.edit for candidate in candidates])
    errors = [
        GrammarError(item.start, item.end, source.text[item.start:item.end],
                     item.replacement, item.edit.category, explanations[id(item.edit)])
        for item in placed
    ]
    return SentenceResult(source.text, corrected, errors)
