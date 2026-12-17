"""Tests with the real models, so they are slow. Run with: python -m pytest -m slow"""
import pytest

from backend.nlp.correctors import LanguageToolCorrector, T5Corrector

pytestmark = pytest.mark.slow  # Applies to every test in this file.


@pytest.fixture(scope="module")
def t5():
    """Load the model once for all tests in this file, like @BeforeAll in JUnit."""
    return T5Corrector()


def test_t5_uses_the_context(t5):
    assert t5.suggest("He run yesterday.") == "He ran yesterday."
    assert t5.suggest("He run every day.") == "He runs every day."


def test_t5_leaves_a_correct_sentence_alone(t5):
    sentence = "The students completed their assignments."
    assert t5.suggest(sentence) == sentence


def test_t5_rejects_a_sentence_that_is_too_long(t5):
    with pytest.raises(ValueError, match="too long"):
        t5.suggest("word " * 600)


@pytest.fixture(scope="module")
def language_tool():
    """Start LanguageTool once, and stop it after the last test that uses it."""
    corrector = LanguageToolCorrector()
    yield corrector
    corrector.close()


def test_language_tool_finds_the_wrong_article(language_tool):
    [problem] = language_tool.find_problems("He bought an university book.")
    assert (problem.start, problem.end, problem.replacements) == (10, 12, ["a"])
    assert problem.message


def test_language_tool_keeps_several_replacements(language_tool):
    [problem] = language_tool.find_problems("They was playing cricket.")
    assert problem.replacements == ["are", "were"]


def test_language_tool_positions_are_right_after_an_emoji(language_tool):
    sentence = "\U0001F600 She have a laptop."
    [problem] = language_tool.find_problems(sentence)
    assert sentence[problem.start:problem.end] == "have"


def test_language_tool_leaves_a_correct_sentence_alone(language_tool):
    assert language_tool.find_problems("The students completed their assignments.") == []


def test_t5_scores_the_correct_version_higher(t5):
    wrong, right = t5.score("She go home.", ["She go home.", "She goes home."])
    assert wrong < right <= 0


def test_t5_score_does_not_depend_on_the_other_versions(t5):
    """Versions of different length are padded, which must not change their scores."""
    short, long = "She goes home.", "She goes home every single day of the week."
    together = t5.score("She go home.", [short, long])
    alone = [t5.score("She go home.", [version])[0] for version in (short, long)]
    assert together == pytest.approx(alone, abs=0.01)
