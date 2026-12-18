"""Cross-lingual candidate identification with BGE-M3 embeddings."""
import numpy as np

from config import SEMANTIC_MIN_KEYWORD_LENGTH, SEMANTIC_THRESHOLD
from detectors.spacy_detector import ngrams
from services.embedding_service import get_embedding_service


def detect_with_multilingual_batch(token_lists: list, keywords: list) -> list:
    """For each tokenized text return its best semantic match per keyword.

    Only short spans (1-2 tokens) are embedded; whole-text embeddings are
    dominated by company names and cause false positives.
    """
    eligible = [
        k for k in keywords if len(k) >= SEMANTIC_MIN_KEYWORD_LENGTH
    ]
    results = [[] for _ in token_lists]

    if not eligible:
        return results

    # Span length = longest keyword, so negators ("no", "ikke") are never
    # embedded together with the keyword; negation is the NLI step's job.
    max_words = max(len(k.split()) for k in eligible)

    spans, owners = [], []
    for index, tokens in enumerate(token_lists):
        for span in ngrams(tokens, max_words):
            spans.append(span)
            owners.append(index)

    if not spans:
        return results

    service = get_embedding_service()
    embeddings = service.generate_embeddings([s[0].casefold() for s in spans])
    keyword_embeddings = service.get_keyword_embeddings(eligible)

    # Embeddings are normalized, so the dot product is cosine similarity.
    similarity = embeddings @ keyword_embeddings.T

    # Each span votes only for its single closest keyword, so "Delete" is
    # never reported as the nearby (antonym) keyword "Restore".
    best_keyword = similarity.argmax(axis=1)

    best = {}  # (text_index, keyword_index) -> (score, span_index)
    for span_index, (owner, k_index) in enumerate(zip(owners, best_keyword)):
        score = float(similarity[span_index, k_index])
        key = (int(owner), int(k_index))
        if score >= SEMANTIC_THRESHOLD and (
            key not in best or score > best[key][0]
        ):
            best[key] = (score, span_index)

    for (text_index, k_index), (score, span_index) in best.items():
        text, start, end = spans[span_index]
        results[text_index].append({
            "keyword": eligible[k_index],
            "matched_text": text,
            "method": "semantic",
            "score": round(score, 4),
            "start": start,
            "end": end,
        })

    return results

