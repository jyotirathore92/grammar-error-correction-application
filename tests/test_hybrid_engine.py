"""Tests for the engine. Most use fake tools; the slow ones load the real models."""
import pytest

from backend.app import create_app
from backend.nlp.correctors import RuleMatch
from backend.nlp.engine import apply_errors
from backend.nlp.hybrid_engine import MODES, HybridEngine, to_normal_case

SENTENCE = "He have bought an university book."


class FakeT5:
    """Fixes only the verb, is sure about it, and slightly prefers the wrong article."""

    def suggest(self, sentence):
        return sentence.replace("have", "has")

    def score(self, sentence, versions):
        return [3 * ("has" in version) + 0.8 * (" an " in version) for version in versions]


class FakeLanguageTool:
    """Finds only the wrong article."""

    def find_problems(self, sentence):
        start = sentence.find("an university")
        return [RuleMatch(start, start + 2, ["a"], "Say 'a'.")] if start >= 0 else []


class Broken:
    def suggest(self, sentence):
        raise RuntimeError("broken")

    find_problems = suggest


def make_engine(t5=FakeT5(), language_tool=FakeLanguageTool(), supported_cutoff=-1.0, **more):
    return HybridEngine(t5, language_tool, 1.0, supported_cutoff, **more)


def test_combines_both_tools_and_explains_each_error():
    result = make_engine().correct(SENTENCE)
    assert result.corrected == "He has bought a university book."
    assert [error.explanation for error in result.errors] == [
        "The verb does not agree with its subject. Use 'has' instead of 'have'.", "Say 'a'."]


def test_positions_match_the_text_after_an_emoji():
    text = "\U0001F600 " + SENTENCE
    result = make_engine().correct(text)
    assert len(result.errors) == 2
    for error in result.errors:
        assert text[error.start:error.end] == error.original
    assert apply_errors(text, result.errors) == result.corrected


def test_sentence_in_capitals_is_corrected_in_capitals():
    text = SENTENCE.upper()
    result = make_engine().correct(text)
    assert result.original == text
    assert result.corrected == "HE HAS BOUGHT A UNIVERSITY BOOK."
    assert [text[error.start:error.end] for error in result.errors] == ["HAVE", "AN"]


def test_capitals_that_were_already_right_are_not_an_error():
    class FixesTheName(FakeT5):
        def find_problems(self, sentence):
            return [RuleMatch(8, 11, ["USA"], "Spelling.")]

    result = make_engine(language_tool=FixesTheName()).correct("SEE THE USA.")
    assert (result.corrected, result.errors) == ("SEE THE USA.", [])


def test_normal_case_keeps_the_length_and_the_word_i():
    assert to_normal_case('"MY DOG AND I RUN."') == '"My dog and I run."'
    text = "\u0130 AM HERE."  # A Turkish capital whose small form is two characters.
    assert len(to_normal_case(text)) == len(text)


@pytest.mark.parametrize(
    "mode, corrected",
    [
        ("languagetool", "He have bought a university book."),
        ("t5", "He has bought an university book."),
        ("hybrid_no_gate", "He has bought a university book."),
        # This strict cut-off rejects the article, which shows that the gate is used.
        ("hybrid", "He has bought an university book."),
    ],
)
def test_modes(mode, corrected):
    engine = make_engine(mode=mode, supported_cutoff=0.0)
    assert engine.correct(SENTENCE).corrected == corrected


def test_one_broken_tool_does_not_stop_the_other():
    assert make_engine(t5=Broken()).correct(SENTENCE).corrected == (
        "He have bought a university book.")
    assert make_engine(language_tool=Broken()).correct(SENTENCE).corrected == (
        "He has bought an university book.")


def test_never_says_no_error_when_nothing_checked_the_sentence():
    with pytest.raises(RuntimeError):
        make_engine(t5=Broken(), language_tool=Broken()).correct(SENTENCE)
    with pytest.raises(RuntimeError):
        make_engine(t5=None, language_tool=None)


@pytest.mark.slow
def test_app_uses_the_real_engine():
    client = create_app().test_client()
    sentences = ["He run yesterday.", "He run every day.", "They  work   hard."]
    results = client.post("/correct", json={"text": "\n".join(sentences)}).get_json()["results"]
    # The right form depends on the rest of the sentence, and no rule of ours says so.
    assert [result["corrected"] for result in results] == [
        "He ran yesterday.", "He runs every day.", "They  work   hard."]
    assert results[2]["error_category"] == "No error"


@pytest.mark.slow
def test_every_mode_runs_with_the_real_tools():
    for mode in MODES:
        result = HybridEngine.load(mode).correct("She go to college every day.")
        assert result.corrected == "She goes to college every day."
