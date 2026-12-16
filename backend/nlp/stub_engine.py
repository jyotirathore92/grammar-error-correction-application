"""PLACEHOLDER: returns fixed answers and does NO grammar checking.

It lets us build and test the API before the real engine exists (Task 2B).
"""
from backend.nlp.engine import GrammarError, SentenceResult, apply_errors

AGREEMENT = "Subject-verb agreement"
ARTICLE = "Article/determiner"
PREPOSITION = "Preposition"

# sentence -> edits, in order: (start, end, replacement, category, explanation)
FIXED_ANSWERS = {
    "She go to college every day.": [
        (4, 6, "goes", AGREEMENT, "A singular subject (She) needs a singular verb."),
    ],
    "They was playing cricket.": [
        (5, 8, "were", AGREEMENT, "A plural subject (They) needs 'were'."),
    ],
    "He have bought an university book.": [
        (3, 7, "has", AGREEMENT, "A singular subject (He) needs 'has'."),
        (15, 17, "a", ARTICLE, "'University' starts with a 'y' sound, so it takes 'a'."),
    ],
    "I bought new laptop.": [
        (9, 9, "a ", ARTICLE, "A singular countable noun needs an article."),
    ],
    "She discussed about the research proposal.": [
        (14, 20, "", PREPOSITION, "'Discuss' takes a direct object, without 'about'."),
    ],
}


class StubEngine:
    """Fits the GrammarEngine interface by having the same correct() method."""

    def correct(self, sentence):
        """Return the fixed answer, or the sentence unchanged if it is not listed."""
        errors = [
            GrammarError(start, end, sentence[start:end], replacement, category, why)
            for start, end, replacement, category, why in FIXED_ANSWERS.get(sentence, [])
        ]
        return SentenceResult(sentence, apply_errors(sentence, errors), errors)
