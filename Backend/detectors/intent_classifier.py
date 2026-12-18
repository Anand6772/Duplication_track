"""Delete intent / negation classification (POSITIVE or NEGATIVE only)."""
from dataclasses import dataclass

from config import INTENT_NEGATION_THRESHOLD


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
        whether the instruction is prohibited ("do not delete"). The
        hypothesis is built from the keyword, and the premise is lowercased
        because the model reads all-caps text much less reliably.
        """
        premises = [
            self.detector.get_sentence_context(text, start, end)
            for text, _, start, end in items
        ]
        pairs = [
            (premise.casefold(), f"Do not {keyword.casefold()}.")
            for premise, (_, keyword, _, _) in zip(premises, items)
        ]

        return [
            IntentResult(
                positive=scores.get("entailment", 0.0) < INTENT_NEGATION_THRESHOLD,
                negation_score=scores.get("entailment", 0.0),
                evidence=premise,
            )
            for premise, scores in zip(
                premises, self.detector.analyze_batch(pairs)
            )
        ]
