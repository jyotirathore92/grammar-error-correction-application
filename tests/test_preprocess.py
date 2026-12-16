"""Tests for sentence splitting. Run with: python -m pytest"""
import pytest

from backend.nlp.preprocess import split_sentences


# parametrize runs the test once per pair, like @ParameterizedTest in JUnit.
@pytest.mark.parametrize(
    "text, expected",
    [
        pytest.param(
            "She go to college every day. They was playing cricket.",
            ["She go to college every day.", "They was playing cricket."],
            id="two sentences",
        ),
        pytest.param(
            "Dr. Smith go home at 9 a.m. every day. He like it.",
            ["Dr. Smith go home at 9 a.m. every day.", "He like it."],
            id="abbreviations",
        ),
        pytest.param(
            "The price are 3.5 dollars. It rise.",
            ["The price are 3.5 dollars.", "It rise."],
            id="decimal number",
        ),
        pytest.param(
            "Is she like it? No! She hate it.",
            ["Is she like it?", "No!", "She hate it."],
            id="question and exclamation marks",
        ),
        pytest.param(
            "She go to college every day\n\nThey was playing cricket",
            ["She go to college every day", "They was playing cricket"],
            id="paragraphs without full stops",
        ),
        pytest.param(
            "She not like coffee but he like.",
            ["She not like coffee but he like."],
            id="grammar error does not split a sentence",
        ),
    ],
)
def test_finds_sentence_boundaries(text, expected):
    assert split_sentences(text) == expected


def test_trims_spaces_and_drops_empty_lines():
    assert split_sentences("  She go.  \n \n  He go. ") == ["She go.", "He go."]


@pytest.mark.parametrize("text", ["", "   ", "\n\n"])
def test_blank_text_gives_no_sentences(text):
    assert split_sentences(text) == []


def test_does_not_change_the_wording():
    """Case, stop words, word forms and inner spacing are evidence of errors."""
    sentence = "yesterday  The Students HAS went to an university."
    assert split_sentences(sentence) == [sentence]
