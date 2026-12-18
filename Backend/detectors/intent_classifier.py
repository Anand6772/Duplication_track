"""Delete intent / negation classification (POSITIVE or NEGATIVE only)."""
from dataclasses import dataclass

import re

from config import INTENT_CONTEXT_WORDS, INTENT_NEGATION_THRESHOLD

_WORD = re.compile(r"\w+", re.UNICODE)


def context_views(text, start, end, n=INTENT_CONTEXT_WORDS):
    """Candidate + n words to its left, and candidate + n words to its right.

    Each side is a separate premise so the words on one side (typically the
    company name) cannot dilute negation evidence on the other. Nothing here
    assumes where in the name the keyword or its negator sits.
    """
    words = list(_WORD.finditer(text))
    inside = [
        i for i, w in enumerate(words) if w.end() > start and w.start() < end
    ]
    if not inside:
        return [text]

    first, last = inside[0], inside[-1]
    left = words[max(first - n, 0)].start()
    right = words[min(last + n, len(words) - 1)].end()

    return [text[left:words[last].end()], text[words[first].start():right]]


@dataclass
class IntentResult:
    positive: bool
    negation_score: float
    evidence: str


class NliIntentClassifier:

    def __init__(self, detector):
        self.detector = detector

    def classify_batch(self, items):
        """items: [(text, keyword, start, end)] -> [IntentResult].

        The keyword candidate is already established; this only decides
        whether the instruction is prohibited ("do not delete").
        """
        sentences = [
            self.detector.get_sentence_context(text, start, end)
            for text, _, start, end in items
        ]
        views = [
            context_views(text, start, end) for text, _, start, end in items
        ]
        hypotheses = [
            f"Do not {keyword.casefold()}."
            for _, keyword, _, _ in items
        ]

        # Premises per candidate: the whole sentence plus the left/right
        # context views. The strongest negation evidence wins.
        premises, owners = [], []
        for index, (sentence, item_views) in enumerate(zip(sentences, views)):
            for premise in [sentence, *item_views]:
                premises.append((premise.casefold(), hypotheses[index]))
                owners.append(index)

        negation = [0.0] * len(items)
        for owner, scores in zip(owners, self.detector.analyze_batch(premises)):
            negation[owner] = max(negation[owner], scores.get("entailment", 0.0))

        return [
            IntentResult(
                positive=score < INTENT_NEGATION_THRESHOLD,
                negation_score=score,
                evidence=sentence,
            )
            for sentence, score in zip(sentences, negation)
        ]
