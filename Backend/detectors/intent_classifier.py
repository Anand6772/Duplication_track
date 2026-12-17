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
        whether the instruction is prohibited ("do not delete").
        """
        premises = [
            self.detector.get_sentence_context(text, start, end)
            for text, _, start, end in items
        ]
        pairs = [
            (premise, f"The text says that {keyword} should not happen.")
            for premise, (_, keyword, _, _) in zip(premises, items)
        ]

        results = []
        for premise, scores in zip(premises, self.detector.analyze_batch(pairs)):
            negated = scores.get("entailment", 0.0)
            results.append(IntentResult(
                positive=negated < INTENT_NEGATION_THRESHOLD,
                negation_score=negated,
                evidence=premise,
            ))

        return results
