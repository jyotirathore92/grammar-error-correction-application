
"""Splits the input text into sentences without changing their wording."""
import re

import spacy

# Loaded once, when this module is first imported, and then shared by all requests.
# The excluded parts find names, word types and base forms; splitting needs none of them.
NLP = spacy.load(
    "en_core_web_sm", exclude=["ner", "tagger", "attribute_ruler", "lemmatizer"]
)

# Text that ends with . ! ? or an ellipsis, perhaps followed by closing quotes or brackets.
SENTENCE_END = re.compile(r"[.!?…][\"'”’)\]]*$")


def split_sentences(text):
    """Return the sentences of the text, in order and without surrounding spaces."""
    sentences = []
    # Split lines first: spaCy may join two paragraphs if the first has no full stop.
    for line in text.splitlines():
        sentences.extend(split_line(line))
    return sentences


def split_line(line):
    """Split one line, accepting spaCy's boundaries only after end punctuation.

    spaCy finds boundaries from the grammar, so a grammar error can make it split
    in the middle of a sentence: "She not like coffee | but he like."
    """
    sentences = []
    start = 0
    for sentence in NLP(line).sents:
        candidate = line[start:sentence.end_char].strip()
        if SENTENCE_END.search(candidate):
            sentences.append(candidate)
            start = sentence.end_char
    # Whatever is left has no end punctuation, but is still the user's text.
    rest = line[start:].strip()
    if rest:
        sentences.append(rest)
    return sentences
