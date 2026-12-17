"""Wrappers around the tools that suggest corrections. They decide nothing themselves."""
import atexit
from dataclasses import dataclass

import language_tool_python
import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

T5_MODEL = "vennify/t5-base-grammar-correction"
# The exact version of the model, so that everyone gets the same corrections.
T5_REVISION = "9e4a09d21dca1072a69302df9261289d03c3ed78"
PREFIX = "grammar: "  # The model was trained with this text before every sentence.
MAX_INPUT_TOKENS = 512

LANGUAGE_TOOL_VERSION = "6.8"  # Fixed, because newer versions have different rules.
MAX_REPLACEMENTS = 5


class T5Corrector:
    """Suggests a correction with a pretrained T5 model. We use it as it is, untrained by us."""

    def __init__(self):
        """Load the model. This is slow, so create one object and reuse it."""
        self.tokenizer = AutoTokenizer.from_pretrained(T5_MODEL, revision=T5_REVISION)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(T5_MODEL, revision=T5_REVISION)
        self.model.eval()  # Turns off dropout, the random behaviour used in training.

    @torch.inference_mode()  # Saves time and memory: nothing is recorded for training.
    def suggest(self, sentence):
        """Return the model's corrected version of one sentence."""
        inputs = self.tokenizer(PREFIX + sentence, return_tensors="pt")
        length = inputs.input_ids.shape[1]
        if length > MAX_INPUT_TOKENS:
            raise ValueError(f"The sentence is too long for T5: {length} tokens.")

        output = self.model.generate(
            **inputs,
            num_beams=5,  # Keep the 5 best partial answers at every step.
            do_sample=False,  # No randomness: the same input gives the same output.
            max_new_tokens=length * 2 + 10,  # Room for added words, but not endless.
        )[0]
        # A finished answer ends with a special end token. Without it, it was cut off.
        if self.tokenizer.eos_token_id not in output:
            raise ValueError("T5 did not finish its answer.")
        return self.tokenizer.decode(output, skip_special_tokens=True)

    @torch.inference_mode()
    def score(self, sentence, versions):
        """Return how likely T5 finds each version as the correction of the sentence.

        A score is the sum of the log probabilities of the version's tokens. It is
        0 or less, and closer to 0 means more likely.
        """
        inputs = self.tokenizer(PREFIX + sentence, return_tensors="pt")
        targets = self.tokenizer(versions, return_tensors="pt", padding=True)
        count = len(versions)
        logits = self.model(
            input_ids=inputs.input_ids.expand(count, -1),
            attention_mask=inputs.attention_mask.expand(count, -1),
            labels=targets.input_ids,
        ).logits
        # For every position, pick the log probability of the token that is really there.
        chosen = logits.log_softmax(-1).gather(-1, targets.input_ids.unsqueeze(-1)).squeeze(-1)
        # Shorter versions were padded to equal length; the mask leaves the padding out.
        return (chosen * targets.attention_mask).sum(-1).tolist()


@dataclass(frozen=True)
class RuleMatch:
    """One problem found by a rule: where it is, possible replacements, and the reason."""

    start: int
    end: int
    replacements: list[str]
    message: str


class LanguageToolCorrector:
    """Finds problems with LanguageTool's written grammar rules.

    LanguageTool is a Java program. This class starts it on this computer, so no text
    is sent to the internet.
    """

    def __init__(self):
        """Start LanguageTool, downloading it the first time. Create one and reuse it."""
        self.tool = language_tool_python.LanguageTool(
            "en-US", language_tool_download_version=LANGUAGE_TOOL_VERSION)
        atexit.register(self.close)  # Stop the Java program when Python stops.

    def close(self):
        """Stop the Java program."""
        self.tool.close()

    def find_problems(self, sentence):
        """Return the problems that have a suggested replacement, in order.

        We keep several replacements, because the first is not always the best: for
        "They was playing" they are "are", then "were", and "are" changes the tense.
        """
        return [
            RuleMatch(match.offset, match.offset + match.error_length,
                      match.replacements[:MAX_REPLACEMENTS], match.message)
            for match in self.tool.check(sentence) if match.replacements
        ]
