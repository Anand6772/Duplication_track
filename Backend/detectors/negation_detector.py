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
            # float32 is required: the checkpoint is fp16, which is ~10x
            # slower than fp32 on CPU.
            model = AutoModelForSequenceClassification.from_pretrained(
                NEGATION_MODEL, dtype=torch.float32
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
        """pairs: [(premise, hypothesis)] -> [{label: probability}].

        Identical pairs are scored once; pairs are length-sorted so batches
        carry little padding.
        """
        if not pairs:
            return []

        tokenizer, model = self.load_model()

        unique = list(dict.fromkeys(pairs))
        unique.sort(key=lambda pair: len(pair[0]) + len(pair[1]))
        scored = {}

        for i in range(0, len(unique), BATCH_SIZE):
            chunk = unique[i:i + BATCH_SIZE]
            inputs = tokenizer(
                [p[0] for p in chunk],
                [p[1] for p in chunk],
                return_tensors="pt",
                truncation=True,
                max_length=128,
                padding=True,
            )
            inputs = {k: v.to(DEVICE) for k, v in inputs.items()}

            with torch.inference_mode():
                probs = torch.softmax(model(**inputs).logits, dim=-1)

            for pair, row in zip(chunk, probs):
                scored[pair] = {
                    self.label_mapping.get(j, ""): float(score)
                    for j, score in enumerate(row)
                }

        return [scored[pair] for pair in pairs]


negation_detector = NegationDetector()
