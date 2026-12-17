"""Decides which of the suggested edits to accept. This is what prevents overcorrection."""
from dataclasses import dataclass

from backend.nlp.categories import OTHER
from backend.nlp.edits import Edit


@dataclass(frozen=True)
class Candidate:
    """A suggested edit, with LanguageTool's explanation if it suggests the same change."""

    edit: Edit
    message: str | None

    @property
    def is_supported(self):
        """Say whether LanguageTool agrees."""
        return self.message is not None


@dataclass(frozen=True)
class Decision:
    """A candidate with its score, and whether we accept it."""

    candidate: Candidate
    score: float
    is_accepted: bool


class Gate:
    """Accepts an edit only if T5 does not find the sentence clearly less likely with it."""

    def __init__(self, t5, cutoff, supported_cutoff):
        """Set the lowest accepted scores.

        supported_cutoff is for edits that LanguageTool agrees with. It can be lower,
        because a rule and a model then point to the same change.
        """
        self.t5 = t5
        self.cutoff = cutoff
        self.supported_cutoff = supported_cutoff

    def decide(self, source, candidates):
        """Score every candidate and return the decisions."""
        scores = self.score_edits(source, [candidate.edit for candidate in candidates])
        return [
            Decision(candidate, score, score >= (
                self.supported_cutoff if candidate.is_supported else self.cutoff))
            for candidate, score in zip(candidates, scores)
        ]

    def score_edits(self, source, edits):
        """Return how much less likely the sentence becomes when each edit is left out.

        We leave an edit out, instead of testing it alone, because edits can depend on
        each other: in "Me and him is going", "are" is only right next to the others.
        """
        if not edits:
            return []
        without = [[other for other in edits if other is not edit] for edit in edits]
        versions = [source.apply(selection)[0] for selection in [edits, *without]]
        complete, *rest = self.t5.score(source.text, versions)
        return [complete - score for score in rest]


def collect_candidates(source, suggestion, problems, t5):
    """Combine the edits of T5 and LanguageTool, without the category Other.

    T5's edits come first, because it reads the whole sentence. LanguageTool adds edits
    where T5 changed nothing. suggestion and t5 are None if T5 is not used.
    """
    edits = keep_grammar(source.find_edits(suggestion)) if suggestion else []
    for problem in problems:
        # Both tools may fix the same problem in different ways. Together they clash: for
        # "I am agree", removing "am" and writing "agreeing" gives "I agreeing".
        if any(touches(source, edit, problem) for edit in edits):
            continue
        if needs_only_capitals(source, problem):
            continue
        options = [keep_grammar(source.find_edits(text))
                   for text in get_versions(source, problem)]
        options = [option for option in options if option]
        if options and t5 is None:
            edits += options[0]
        elif options:
            # LanguageTool's first replacement is not always right, so T5 chooses.
            versions = [source.apply([*edits, *option])[0] for option in options]
            scores = t5.score(source.text, versions)
            edits += options[scores.index(max(scores))]
    return [Candidate(edit, find_message(source, edit, problems)) for edit in edits]


def keep_grammar(edits):
    """Drop rewording, punctuation and everything else that is not a named mistake."""
    return [edit for edit in edits if edit.category != OTHER]


def needs_only_capitals(source, problem):
    """Say whether the word is right apart from its capitals, like the name "rahul".

    LanguageTool suggests "Rahul", but also other names, such as "Raul". Capitals belong
    to Other, so without this check we would choose one of the wrong names.
    """
    word = source.text[problem.start:problem.end]
    return any(option != word and option.lower() == word.lower()
               for option in problem.replacements)


def get_versions(source, problem):
    """Return the sentence once for each of LanguageTool's replacements."""
    return [source.text[:problem.start] + replacement + source.text[problem.end:]
            for replacement in problem.replacements]


def touches(source, edit, problem):
    """Say whether an edit changes or borders the words that LanguageTool flagged."""
    _, [placed] = source.apply([edit])
    return placed.start <= problem.end and problem.start <= placed.end


def find_message(source, edit, problems):
    """Return LanguageTool's message if one of its replacements makes the same change.

    Flagging the same words is not enough: it may only want a capital letter there.
    """
    change = (edit.first, edit.last, edit.replacement)
    for problem in problems:
        for text in get_versions(source, problem):
            if change in [(e.first, e.last, e.replacement) for e in source.find_edits(text)]:
                return problem.message
    return None
