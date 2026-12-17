"""Tests for splitting corrections into edits and applying some of them."""
import pytest

from backend.nlp.categories import AGREEMENT, ARTICLE, OTHER, PREPOSITION, SPELLING, TENSE
from backend.nlp.edits import SourceSentence

PAIRS = [
    pytest.param("He is engineer.", "He is an engineer.", id="insertion"),
    pytest.param("She discussed about the plan.", "She discussed the plan.", id="deletion"),
    pytest.param("He went home there.", "He went home.", id="deletion before full stop"),
    pytest.param("To school I went.", "I went to school.", id="word order"),
    pytest.param("They work", "They work hard", id="insertion at the end"),
    pytest.param("professor need them.", "The professor needs them.", id="insertion at start"),
    pytest.param("I can not go.", "I can't go.", id="contraction"),
    pytest.param("He like (red) car.", "He likes (the red) cars.", id="brackets"),
    pytest.param("It is self satisfaction.", "It is self-satisfaction.", id="hyphen"),
    pytest.param("Not for use car.", "Not for use with a car.", id="two insertions"),
]


@pytest.mark.parametrize("source, target", PAIRS)
def test_all_edits_give_the_correction_and_none_the_original(source, target):
    sentence = SourceSentence(source)
    edits = sentence.find_edits(target)
    assert sentence.apply(edits)[0] == target
    assert sentence.apply([])[0] == source


@pytest.mark.parametrize("source, target", PAIRS)
def test_one_edit_alone_never_breaks_the_spacing(source, target):
    sentence = SourceSentence(source)
    known_words = set(source.split()) | set(target.split())
    for edit in sentence.find_edits(target):
        corrected = sentence.apply([edit])[0]
        assert "  " not in corrected
        # Words joined by mistake, such as "anengineer.", would not be known.
        assert set(corrected.split()) <= known_words


def test_unnamed_edit_is_split_into_named_ones():
    edits = SourceSentence("Not for use car.").find_edits("Not for use with a car.")
    assert [(edit.replacement, edit.category) for edit in edits] == [
        ("with", PREPOSITION), ("a", ARTICLE)]


def test_named_edit_stays_whole():
    [edit] = SourceSentence("I have seen him.").find_edits("I saw him.")
    assert (edit.original, edit.replacement, edit.category) == ("have seen", "saw", TENSE)


def test_good_edit_can_be_kept_without_the_bad_one():
    """T5 really did remove this emoji while correcting the verb."""
    text = "\U0001F600 She have a laptop."
    sentence = SourceSentence(text)
    emoji, verb = sentence.find_edits(" She has a laptop.")
    assert (emoji.category, verb.category) == (OTHER, AGREEMENT)
    corrected, [placed] = sentence.apply([verb])
    assert corrected == "\U0001F600 She has a laptop."
    assert text[placed.start:placed.end] == "have"


def test_extra_spaces_stay_as_typed():
    text = "She  go   to college."
    sentence = SourceSentence(text)
    corrected, [verb, article] = sentence.apply(sentence.find_edits("She goes to the college."))
    assert corrected == "She  goes   to the college."
    assert (text[verb.start:verb.end], article.replacement) == ("go", "the ")


@pytest.mark.parametrize("wrong, right", [
    ("everday", "every day"), ("everyday", "every day"), ("alot", "a lot")])
def test_joined_word_is_one_spelling_mistake(wrong, right):
    [edit] = SourceSentence(f"She goes {wrong}.").find_edits(f"She goes {right}.")
    assert (edit.original, edit.replacement, edit.category) == (wrong, right, SPELLING)


def test_a_new_article_is_not_a_joined_word():
    edits = SourceSentence("He gave informations.").find_edits("He gave an information.")
    assert [edit.replacement for edit in edits] == ["an", "information"]
