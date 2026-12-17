"""mDeBERTa XNLI wrapper used for Delete intent / negation analysis."""
import re

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from config import BATCH_SIZE, DEVICE, NEGATION_MODEL

_SENTENCE_BOUNDARY = re.compile(r"[.!?\u3002\uff01\uff1f\n]+")


class NegationDetector:

    def __init__(self):
        self.tokenizer = None
        self.model = None
        self.label_mapping = {}

    def load_model(self):
        if self.model is None:
            print(f"Loading intent model: {NEGATION_MODEL} on {DEVICE}")
            self.tokenizer = AutoTokenizer.from_pretrained(NEGATION_MODEL)
            model = AutoModelForSequenceClassification.from_pretrained(
                NEGATION_MODEL
            )
            model.eval()
            model.to(DEVICE)
            self.model = model
            self.label_mapping = {
                int(i): label.lower()
                for i, label in model.config.id2label.items()
            }
            print("Intent model loaded.")

        return self.tokenizer, self.model

    @staticmethod
    def get_sentence_context(text, start, end):
        """The sentence containing the candidate span."""
        sentence_start, sentence_end = 0, len(text)

        for boundary in _SENTENCE_BOUNDARY.finditer(text):
            if boundary.end() <= start:
                sentence_start = boundary.end()
            elif boundary.start() >= end:
                sentence_end = boundary.start()
                break

        return text[sentence_start:sentence_end].strip() or text

    def analyze_batch(self, pairs):
        """pairs: [(premise, hypothesis)] -> [{label: probability}]."""
        if not pairs:
            return []

        tokenizer, model = self.load_model()
        output = []

        for i in range(0, len(pairs), BATCH_SIZE):
            chunk = pairs[i:i + BATCH_SIZE]
            inputs = tokenizer(
                [p[0] for p in chunk],
                [p[1] for p in chunk],
                return_tensors="pt",
                truncation=True,
                max_length=256,
                padding=True,
            )
            inputs = {k: v.to(DEVICE) for k, v in inputs.items()}

            with torch.no_grad():
                probs = torch.softmax(model(**inputs).logits, dim=-1)

            output.extend(
                {
                    self.label_mapping.get(j, ""): float(score)
                    for j, score in enumerate(row)
                }
                for row in probs
            )

        return output


negation_detector = NegationDetector()
