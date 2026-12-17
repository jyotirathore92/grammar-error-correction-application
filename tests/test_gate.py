"""Tests for the gate, with a fake T5 whose scores we choose. No model is loaded."""
from backend.nlp.correctors import RuleMatch
from backend.nlp.edits import SourceSentence
from backend.nlp.gate import Candidate, Gate, collect_candidates


class FakeT5:
    """Adds up the points of the words in each version."""

    def __init__(self, **points):
        self.points = points

    def score(self, sentence, versions):
        return [sum(self.points.get(word, 0) for word in version.strip(".").split())
                for version in versions]


def decide(source, target, t5, message=None):
    sentence = SourceSentence(source)
    candidates = [Candidate(edit, message) for edit in sentence.find_edits(target)]
    return Gate(t5, cutoff=1.0, supported_cutoff=-1.0).decide(sentence, candidates)


def test_accepts_only_edits_that_reach_the_cutoff():
    decisions = decide("He have two book.", "He has two books.", FakeT5(has=3, books=0.5))
    assert [(d.candidate.edit.replacement, d.score, d.is_accepted) for d in decisions] == [
        ("has", 3, True), ("books", 0.5, False)]


def test_support_from_language_tool_lowers_the_cutoff():
    sentences = ("He bought an university book.", "He bought a university book.")
    t5 = FakeT5(an=0.8)  # T5 slightly prefers the wrong word, as the real one does.
    [alone] = decide(*sentences, t5)
    [supported] = decide(*sentences, t5, message="Use 'a' before a consonant sound.")
    assert (alone.is_accepted, supported.is_accepted) == (False, True)


def test_correct_sentence_has_nothing_to_decide():
    assert decide("They work.", "They work.", FakeT5()) == []


def test_other_changes_never_become_candidates():
    source = SourceSentence("After that he go.")
    candidates = collect_candidates(source, "After that, he goes.", [], FakeT5())
    assert [candidate.edit.replacement for candidate in candidates] == ["goes"]


def test_t5_chooses_between_language_tool_replacements():
    """LanguageTool really does put "are" first, which changes the tense."""
    source = SourceSentence("They was playing.")
    problem = RuleMatch(5, 8, ["are", "were"], "Use a plural verb.")
    [candidate] = collect_candidates(source, None, [problem], FakeT5(were=1))
    assert (candidate.edit.replacement, candidate.message) == ("were", "Use a plural verb.")


def test_tools_do_not_fix_the_same_problem_twice():
    """A real case: both changes together gave "I agreeing with you"."""
    source = SourceSentence("I am agree with you.")
    problem = RuleMatch(2, 10, ["agree", "am agreeing"], "Did you mean 'agree'?")
    [candidate] = collect_candidates(source, "I agree with you.", [problem], FakeT5())
    assert (candidate.edit.original, candidate.edit.replacement) == ("am", "")
    assert candidate.is_supported


def test_a_name_without_capitals_is_not_replaced_by_another_name():
    """A real case: "rahul" became "Raul"."""
    source = SourceSentence("I met rahul.")
    problem = RuleMatch(6, 11, ["Rahul", "Raoul", "Raul"], "Possible spelling mistake found.")
    assert collect_candidates(source, None, [problem], FakeT5(Raul=5)) == []


def test_language_tool_does_not_override_t5():
    source = SourceSentence("He run yesterday.")
    problem = RuleMatch(3, 6, ["runs"], "Use a third-person verb.")
    [candidate] = collect_candidates(source, "He ran yesterday.", [problem], FakeT5())
    assert candidate.edit.replacement == "ran"
    assert not candidate.is_supported  # It flagged the word, but wanted another change.
