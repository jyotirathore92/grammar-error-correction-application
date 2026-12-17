"""Writes the explanation that the user sees for each correction."""
from backend.nlp.categories import (
    AGREEMENT, ARTICLE, NOUN_NUMBER, PREPOSITION, PRONOUN, SPELLING, TENSE, WORD_ORDER,
)

# These say only what ERRANT's category tells us. A more exact reason, such as a vowel
# sound, may come only from a LanguageTool rule that really checked it.
REASONS = {
    AGREEMENT: "The verb does not agree with its subject.",
    TENSE: "The tense or form of the verb does not fit this sentence.",
    NOUN_NUMBER: "The noun should be in its other form, singular or plural.",
    WORD_ORDER: "The words are in the wrong order.",
    SPELLING: "This looks like a spelling mistake.",
}

# For these, the reason depends on whether a word is missing, extra or wrong.
WORD_NAMES = {
    ARTICLE: "article or determiner",
    PREPOSITION: "preposition",
    PRONOUN: "pronoun",
}


def explain(edit, rule_message=None):
    """Return the explanation for an edit, in any category except Other.

    rule_message is LanguageTool's message, if it suggested the same change. It is used
    except for spelling, where it only says "Possible spelling mistake found."
    """
    if rule_message and edit.category != SPELLING:
        return rule_message
    return f"{get_reason(edit)} {get_advice(edit)}"


def get_reason(edit):
    """Say what is wrong."""
    if edit.category in REASONS:
        return REASONS[edit.category]
    name = WORD_NAMES[edit.category]
    if not edit.original:
        return f"The {name} is missing."
    if not edit.replacement:
        return f"The {name} is not needed here."
    return f"The {name} does not fit here."


def get_advice(edit):
    """Say what to do, naming the actual words."""
    if not edit.original:
        return f"Add '{edit.replacement}'."
    if not edit.replacement:
        return f"Remove '{edit.original}'."
    return f"Use '{edit.replacement}' instead of '{edit.original}'."
