"""Splits a suggested correction into small edits, and applies any selection of them."""
from dataclasses import dataclass

from errant.edit import Edit as ErrantEdit

from backend.nlp.categories import get_annotator, get_category, is_joined_word
from backend.nlp.engine import apply_errors

OPENING = {"(", "[", "{"}


@dataclass(frozen=True)
class Word:
    """One token of a sentence, with what stood directly before it."""

    text: str
    has_space_before: bool
    previous: str | None  # None for the first word.


@dataclass(frozen=True)
class Edit:
    """One change: tokens first to last (exclusive) of the sentence become new_words."""

    first: int
    last: int
    new_words: tuple[Word, ...]
    has_space_after: bool | None  # None if a neighbour may change too.
    original: str
    replacement: str
    errant_type: str
    category: str


@dataclass(frozen=True)
class PlacedEdit:
    """An applied edit, with its positions in the sentence as the API contract needs them.

    Neighbouring spaces are included: "" -> "a " adds a word, "about " -> "" removes one.
    """

    edit: Edit
    start: int
    end: int
    replacement: str


class SourceSentence:
    """The sentence the user typed. Finds edits to it, and applies the chosen ones."""

    def __init__(self, text):
        self.text = text
        # spaCy makes tokens of extra spaces, which would confuse ERRANT, so it sees
        # single spaces. positions leads back to the text as it was typed.
        self.single_spaced, self.positions = collapse_spaces(text)
        self.doc = get_annotator().parse(self.single_spaced, tokenise=True)
        self.words = get_words(self.doc)

    def find_edits(self, suggestion):
        """Return the small edits that turn this sentence into the suggested one."""
        after = get_annotator().parse(collapse_spaces(suggestion.strip())[0], tokenise=True)
        new_words = get_words(after)
        found = find_small_edits(self.doc, after)
        edits = []
        for before, edit, following in zip([None, *found], found, [*found[1:], None]):
            is_known = following is None or following.o_start > edit.o_end
            if edit.c_start == edit.c_end and before and before.o_end == edit.o_start:
                is_known = False  # A removed word, and the word before it changes as well.
            space = bool(edit.c_end and after[edit.c_end - 1].whitespace_)
            edits.append(Edit(
                edit.o_start, edit.o_end, tuple(new_words[edit.c_start:edit.c_end]),
                space if is_known else None, edit.o_str, edit.c_str, edit.type,
                get_category(edit.type, edit.o_str, edit.c_str)))
        return edits

    def apply(self, edits):
        """Return the corrected text and the placed edits. The edits must not overlap.

        Spaces are worked out here and not earlier, because they depend on which of
        the neighbouring edits were chosen.
        """
        edits = sorted(edits, key=lambda edit: (edit.first, edit.last))
        placed = []
        previous = None  # The last word written by the edit just before this one.
        for edit, following in zip(edits, [*edits[1:], None]):
            is_joined = bool(placed) and placed[-1].edit.last == edit.first
            if not is_joined:
                previous = self.words[edit.first - 1] if edit.first else None
            new = ""
            for word in edit.new_words:
                new += " " * needs_space(previous, word) + word.text
                previous = word

            start = self.end_of(edit.first - 1)
            if following and following.first == edit.last:
                end = max(start, self.end_of(edit.last - 1))  # The next edit adds the space.
            elif edit.last < len(self.doc):
                end = self.doc[edit.last].idx
                has_space = edit.has_space_after
                if has_space is None or (is_joined and not edit.new_words):
                    has_space = needs_space(previous, self.words[edit.last])
                new += " " * has_space
            else:
                end = len(self.single_spaced)
            placed.append(self.place(edit, start, end, new))
        return apply_errors(self.text, placed), placed

    def end_of(self, index):
        """Return the position just after a token, or 0 before the first one."""
        return self.doc[index].idx + len(self.doc[index]) if index >= 0 else 0

    def place(self, edit, start, end, new):
        """Drop the outer spaces that do not change, and convert to the typed positions."""
        old = self.single_spaced[start:end]
        if old[:1] == new[:1] == " ":
            old, new, start = old[1:], new[1:], start + 1
        if old[-1:] == new[-1:] == " ":
            new, end = new[:-1], end - 1
        typed_start = self.positions[start]
        typed_end = self.positions[end - 1] + 1 if end > start else typed_start
        return PlacedEdit(edit, typed_start, typed_end, new)


def collapse_spaces(text):
    """Return the text with single spaces, and each character's position in the original."""
    kept = [index for index, character in enumerate(text)
            if not (character.isspace() and index and text[index - 1].isspace())]
    single = "".join(" " if text[index].isspace() else text[index] for index in kept)
    return single, [*kept, len(text)]


def get_words(doc):
    """Return the tokens of a parsed sentence as Words."""
    return [Word(token.text, bool(token.i and doc[token.i - 1].whitespace_),
                 doc[token.i - 1].text if token.i else None) for token in doc]


def needs_space(previous, word):
    """Say whether a space belongs between two words that may not have met before."""
    if previous is None or previous.text in OPENING:
        return False
    if word.has_space_before or word.previous is None:
        return True
    # It was attached, like "." or "n't" or the "stop" of "non-stop". Punctuation and
    # contractions stay attached; another word does only after the same word as before.
    is_plain_word = word.text[0].isalnum() and "'" not in word.text
    return is_plain_word and previous.text != word.previous


def find_small_edits(before, after):
    """Return ERRANT's edits, splitting the ones it could not name.

    ERRANT joins neighbouring changes: adding "with a" is one edit called OTHER, which
    hides a missing preposition and a missing article. Edits with a real name stay
    whole, because "have seen -> saw" is one change of tense. So do joined words: the
    parts of "everday -> every day" make no sense alone.
    """
    annotator = get_annotator()
    pieces = annotator.merge(annotator.align(before, after), "all-split")
    small = []
    for edit in annotator.annotate(before, after):
        if not edit.type.endswith(":OTHER") or is_joined_word(edit.o_str, edit.c_str):
            small.append(edit)
            continue
        small += [annotator.classify(piece) for piece in pieces
                  if edit.o_start <= piece.o_start and piece.o_end <= edit.o_end
                  and edit.c_start <= piece.c_start and piece.c_end <= edit.c_end]
    joined = join_split_words(annotator, before, after, small)
    return [cover_whole_word(before, after, edit) for edit in joined]


def join_split_words(annotator, before, after, edits):
    """Join edits that meet inside one written word.

    spaCy cuts "can't" into "ca" and "n't". Changing only one half makes no sense.
    """
    joined = []
    for edit in edits:
        last = joined[-1] if joined else None
        if last and last.o_end == edit.o_start and last.c_end == edit.c_start and (
                is_inside_word(before, edit.o_start) or is_inside_word(after, edit.c_start)):
            span = [last.o_start, edit.o_end, last.c_start, edit.c_end]
            joined[-1] = annotator.classify(ErrantEdit(before, after, span))
        else:
            joined.append(edit)
    return joined


def cover_whole_word(before, after, edit):
    """Extend an edit that changes half a written word, so the user sees all of it.

    "nt" -> "n't" becomes "dont" -> "don't". The kind of mistake stays the same.
    """
    start = -1 if is_inside_word(before, edit.o_start) and edit.c_start else 0
    end = 1 if is_inside_word(before, edit.o_end) and is_inside_word(after, edit.c_end) else 0
    if not start and not end:
        return edit
    span = [edit.o_start + start, edit.o_end + end, edit.c_start + start, edit.c_end + end]
    return ErrantEdit(before, after, span, edit.type)


def is_inside_word(doc, index):
    """Say whether the token at index continues the word before it, like "n't"."""
    if not 0 < index < len(doc) or doc[index - 1].whitespace_:
        return False
    return doc[index - 1].text[-1].isalnum() and any(map(str.isalpha, doc[index].text))
