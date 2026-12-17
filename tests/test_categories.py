"""Tests for naming mistakes, using real ERRANT output. Run with: python -m pytest"""
import pytest

from backend.nlp.categories import (
    AGREEMENT, ARTICLE, NOUN_NUMBER, OTHER, PREPOSITION, PRONOUN, SPELLING, TENSE,
    WORD_ORDER, find_edits,
)


@pytest.mark.parametrize(
    "source, target, errant_type, category",
    [
        ("She go to college.", "She goes to college.", "R:VERB:SVA", AGREEMENT),
        ("She go", "She goes", "R:VERB:SVA", AGREEMENT),
        ("I have seen him yesterday.", "I saw him yesterday.", "R:VERB:TENSE", TENSE),
        ("She is play cricket.", "She is playing cricket.", "R:VERB:FORM", TENSE),
        ("She buyed a car.", "She bought a car.", "R:VERB:INFL", TENSE),
        ("He gave me informations.", "He gave me information.", "R:NOUN:INFL", NOUN_NUMBER),
        ("He bought an university book.", "He bought a university book.", "R:DET", ARTICLE),
        ("I am interested on NLP.", "I am interested in NLP.", "R:PREP", PREPOSITION),
        ("I gave it to they.", "I gave it to them.", "R:PRON", PRONOUN),
        ("To school I went yesterday.", "I went to school yesterday.", "R:WO", WORD_ORDER),
        ("I have two book.", "I have two books.", "R:NOUN:NUM", NOUN_NUMBER),
        ("Afther that he left.", "After that he left.", "R:SPELL", SPELLING),
        ("After that he left.", "After that, he left.", "M:PUNCT", OTHER),
        # Missing and unnecessary words get the same category as replaced ones.
        ("I bought new laptop.", "I bought a new laptop.", "M:DET", ARTICLE),
        ("She discussed about the plan.", "She discussed the plan.", "U:PREP", PREPOSITION),
        # ERRANT says DET for all three; only the first two are pronoun mistakes.
        ("She lost their book.", "She lost her book.", "R:DET", PRONOUN),
        ("The dog wagged it tail.", "The dog wagged its tail.", "R:DET", PRONOUN),
        ("She lost a book.", "She lost her book.", "R:DET", ARTICLE),
    ],
)
def test_names_the_mistake(source, target, errant_type, category):
    [edit] = find_edits(source, target)
    assert (edit.errant_type, edit.category) == (errant_type, category)


def test_finds_several_mistakes_in_order():
    edits = find_edits("He have bought an university book.",
                       "He has bought a university book.")
    assert [(edit.original, edit.replacement, edit.category) for edit in edits] == [
        ("have", "has", AGREEMENT), ("an", "a", ARTICLE)]


def test_correct_sentence_has_no_edits():
    sentence = "The students completed their assignments."
    assert find_edits(sentence, sentence) == []
