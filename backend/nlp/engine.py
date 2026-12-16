"""The result types and the interface that every grammar engine must provide."""
from dataclasses import asdict, dataclass
from typing import Protocol


@dataclass(frozen=True)
class GrammarError:
    """One edit. start and end are positions in the original sentence; end is exclusive.

    An insertion has start == end and an empty original. A deletion has an empty
    replacement. Both include the neighbouring space, so the result reads correctly.
    """

    start: int
    end: int
    original: str
    replacement: str
    category: str
    explanation: str


@dataclass(frozen=True)
class SentenceResult:
    """One sentence with its correction and its errors, in order of position."""

    original: str
    corrected: str
    errors: list[GrammarError]

    def to_dict(self):
        """Return the JSON structure of the API contract."""
        # dict.fromkeys removes duplicates but, unlike set(), keeps the order.
        categories = dict.fromkeys(error.category for error in self.errors)
        return {
            "original": self.original,
            "error_category": ", ".join(categories) or "No error",
            "corrected": self.corrected,
            "has_error": bool(self.errors),
            "errors": [asdict(error) for error in self.errors],
        }


class GrammarEngine(Protocol):
    """Like a Java interface, but a class only needs a matching method to fit it."""

    def correct(self, sentence: str) -> SentenceResult:
        """Find, classify and correct the errors in one sentence."""
        ...


def apply_errors(sentence, errors):
    """Return the sentence with every edit applied. Errors must be in order."""
    corrected = ""
    position = 0
    for error in errors:
        corrected += sentence[position:error.start] + error.replacement
        position = error.end
    return corrected + sentence[position:]
