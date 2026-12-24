"""Delete / Do Not Delete classifier: a fine-tuned model, loaded once and reused."""
import unicodedata
from functools import lru_cache

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from config import DELETE_THRESHOLD, MODEL_DIR

BATCH_SIZE = 32
MAX_LENGTH = 48  # engagement names are short


@lru_cache(maxsize=None)
def load_model():
    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
    # float32: the weights are stored as fp16, which is ~10x slower on CPU.
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_DIR, dtype=torch.float32
    ).eval()
    return tokenizer, model, model.config.label2id["Delete"]


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text or "").split()).lower()


def detect_batch(names):
    """list[str] -> list[bool]; True = Delete, False = Do Not Delete."""
    texts = [normalize(name) for name in names]
    tokenizer, model, delete = load_model()
    unique = sorted(set(texts), key=len)  # score duplicates once; less padding
    scores = {}

    for i in range(0, len(unique), BATCH_SIZE):
        chunk = unique[i:i + BATCH_SIZE]
        inputs = tokenizer(chunk, return_tensors="pt", truncation=True,
                           max_length=MAX_LENGTH, padding=True)
        with torch.inference_mode():
            probs = torch.softmax(model(**inputs).logits, dim=-1)[:, delete]
        scores.update(zip(chunk, probs.tolist()))

    return [scores[t] >= DELETE_THRESHOLD for t in texts]
