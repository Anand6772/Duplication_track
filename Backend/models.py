"""Local ML models, loaded once and reused for every request."""
from functools import lru_cache

import numpy as np
import torch
from sentence_transformers import SentenceTransformer
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from config import EMBEDDING_MODEL, NEGATION_MODEL

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
BATCH_SIZE = 32


@lru_cache(maxsize=None)
def _embedder():
    return SentenceTransformer(EMBEDDING_MODEL, device=DEVICE)


@lru_cache(maxsize=None)
def _nli():
    tokenizer = AutoTokenizer.from_pretrained(NEGATION_MODEL)
    # float32 is required: the checkpoint is fp16, ~10x slower on CPU.
    model = AutoModelForSequenceClassification.from_pretrained(
        NEGATION_MODEL, dtype=torch.float32
    ).eval().to(DEVICE)
    entailment_index = next(
        int(i) for i, label in model.config.id2label.items()
        if label.lower() == "entailment"
    )
    return tokenizer, model, entailment_index


def load_models():
    _embedder()
    _nli()


_embeddings = {}


def embed(texts):
    """Normalized BGE-M3 embeddings (cached per text), shape (len, dim)."""
    missing = list(dict.fromkeys(t for t in texts if t not in _embeddings))

    if missing:
        vectors = _embedder().encode(
            missing,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
            batch_size=BATCH_SIZE,
        )
        _embeddings.update(zip(missing, vectors))

    return np.array([_embeddings[t] for t in texts])


def entailment(pairs):
    """P(premise entails hypothesis) for each (premise, hypothesis) pair.

    Duplicates are scored once and batches are length-sorted (less padding).
    """
    tokenizer, model, entail = _nli()
    unique = sorted(set(pairs), key=lambda p: len(p[0]) + len(p[1]))
    scores = {}

    for i in range(0, len(unique), BATCH_SIZE):
        chunk = unique[i:i + BATCH_SIZE]
        inputs = tokenizer(
            [p[0] for p in chunk],
            [p[1] for p in chunk],
            return_tensors="pt",
            truncation=True,
            max_length=128,
            padding=True,
        ).to(DEVICE)

        with torch.inference_mode():
            probs = torch.softmax(model(**inputs).logits, dim=-1)[:, entail]

        scores.update(zip(chunk, probs.tolist()))

    return [scores[p] for p in pairs]
