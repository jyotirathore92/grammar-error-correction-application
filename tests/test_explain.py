"""Tests for the explanations shown to the user."""
import pytest

from backend.nlp.categories import CATEGORIES, SPELLING
from backend.nlp.edits import SourceSentence
from backend.nlp.explain import REASONS, WORD_NAMES, explain


def only_edit(source, target):
    [edit] = SourceSentence(source).find_edits(target)
    return edit


@pytest.mark.parametrize(
    "source, target, explanation",
    [
        ("She go home.", "She goes home.",
         "The verb does not agree with its subject. Use 'goes' instead of 'go'."),
        ("I bought new laptop.", "I bought a new laptop.",
         "The article or determiner is missing. Add 'a'."),
        ("She discussed about the plan.", "She discussed the plan.",
         "The preposition is not needed here. Remove 'about'."),
        ("She lost their book.", "She lost her book.",
         "The pronoun does not fit here. Use 'her' instead of 'their'."),
        ("He is hapy.", "He is happy.",
         "This looks like a spelling mistake. Use 'happy' instead of 'hapy'."),
        # spaCy cuts both words in two, but the user should see them whole.
        ("I dont like it.", "I don't like it.",
         "This looks like a spelling mistake. Use 'don't' instead of 'dont'."),
        ("She don't like it.", "She doesn't like it.",
         "The verb does not agree with its subject. Use 'doesn't' instead of 'don't'."),
    ],
)
def test_names_the_reason_and_the_words(source, target, explanation):
    assert explain(only_edit(source, target)) == explanation


def test_uses_the_language_tool_message_except_for_spelling():
    article = only_edit("He bought an university book.", "He bought a university book.")
    assert explain(article, "Use 'a' before a consonant sound.") == (
        "Use 'a' before a consonant sound.")
    spelling = only_edit("He is hapy.", "He is happy.")
    assert "'happy'" in explain(spelling, "Possible spelling mistake found.")


def test_every_category_we_correct_has_an_explanation():
    assert set(REASONS) | set(WORD_NAMES) == {*CATEGORIES.values(), SPELLING}
