"""Multilingual tokenization with spaCy.

``spacy.blank("xx")`` gives a language-agnostic rule-based tokenizer with no
model download. No per-language lemmatizer is bundled (the app must handle
arbitrary languages), so ``lemma`` is the folded surface form; inflections
and typos are covered by the fuzzy and BGE-M3 stages.
"""
from dataclasses import dataclass

import spacy

from detectors.regex_detector import fold

_nlp = spacy.blank("xx")


@dataclass(frozen=True)
class Token:
    text: str
    lemma: str
    start: int
    end: int


def tokenize(text: str) -> list:
    return [
        Token(tok.text, fold(tok.text), tok.idx, tok.idx + len(tok.text))
        for tok in _nlp(text)
        if any(ch.isalnum() for ch in tok.text)
    ]


def ngrams(tokens: list, max_n: int = 2) -> list:
    """(text, start, end) spans of 1..max_n adjacent tokens."""
    spans = []
    for n in range(1, max_n + 1):
        for i in range(len(tokens) - n + 1):
            window = tokens[i:i + n]
            spans.append((
                " ".join(t.text for t in window),
                window[0].start,
                window[-1].end,
            ))
    return spans
