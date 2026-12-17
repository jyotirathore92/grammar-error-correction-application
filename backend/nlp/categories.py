"""Finds the changes between a sentence and its correction, and names each mistake."""
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache

import errant

AGREEMENT = "Subject-verb agreement"
TENSE = "Verb tense and aspect"
ARTICLE = "Article and determiner"
PREPOSITION = "Preposition"
PRONOUN = "Pronoun agreement"
WORD_ORDER = "Word order"
NOUN_NUMBER = "Singular/plural noun"
SPELLING = "Spelling"
OTHER = "Other"

# ERRANT's codes, without the first letter, and the assignment's names for them.
CATEGORIES = {
    "VERB:SVA": AGREEMENT,
    "VERB:TENSE": TENSE,
    "VERB:FORM": TENSE,
    "VERB:INFL": TENSE,  # A form that does not exist, such as "buyed".
    "DET": ARTICLE,
    "PREP": PREPOSITION,
    "PRON": PRONOUN,
    "WO": WORD_ORDER,
    "NOUN:NUM": NOUN_NUMBER,
    "NOUN:INFL": NOUN_NUMBER,  # A plural that does not exist, such as "informations".
}

# Kept apart from the seven above, because the assignment does not count spelling as a
# grammar category. CONTR is a wrongly written contraction, such as "dont".
SPELLING_CODES = {"SPELL", "CONTR"}

POSSESSIVES = {"my", "your", "his", "her", "its", "our", "their"}
PRONOUNS = POSSESSIVES | {
    "i", "me", "you", "he", "him", "she", "it", "we", "us", "they", "them"}


@dataclass(frozen=True)
class LabelledEdit:
    """One change: the wrong words, the new words, ERRANT's code and our category."""

    original: str
    replacement: str
    errant_type: str
    category: str


@lru_cache(maxsize=1)
def get_annotator():
    """Load ERRANT on first use, then reuse it. It loads its own full spaCy model."""
    return errant.load("en")


def get_category(errant_type, original, replacement):
    """Turn an ERRANT code such as "R:VERB:SVA" into one of our category names."""
    # The first letter says Missing, Replaced or Unnecessary, not the kind of mistake.
    code = errant_type.split(":", 1)[-1]
    # ERRANT puts "their -> her" under DET, like "a -> the", but it is a pronoun mistake.
    if (code == "DET" and original.lower() in PRONOUNS
            and replacement.lower() in POSSESSIVES):
        return PRONOUN
    if code in SPELLING_CODES or is_joined_word(original, replacement):
        return SPELLING
    return CATEGORIES.get(code, OTHER)


def is_joined_word(original, replacement):
    """Say whether one word should be two, such as "alot" or "everday" -> "every day".

    ERRANT has no type for this. The letters must be almost the same, so that a real
    change of words, such as "gonna" -> "going to", does not count.
    """
    before, after = original.lower(), replacement.lower()
    if " " in before or " " not in after or before[:1] != after[:1]:
        return False
    return SequenceMatcher(None, before, after.replace(" ", "")).ratio() >= 0.9


def find_edits(source, target):
    """Return the labelled changes that turn source into target."""
    annotator = get_annotator()
    # tokenise=True separates punctuation. Otherwise "go." would count as one word.
    before = annotator.parse(source, tokenise=True)
    after = annotator.parse(target, tokenise=True)
    return [
        LabelledEdit(edit.o_str, edit.c_str, edit.type,
                     get_category(edit.type, edit.o_str, edit.c_str))
        for edit in annotator.annotate(before, after)
    ]
