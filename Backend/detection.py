
import re
import unicodedata

from config import (
    KEYWORDS,
    INTENT_NEGATION_THRESHOLD,
    SEMANTIC_THRESHOLD,
)
from models import embed, entailment, load_models


_SENTENCE = re.compile(r".*?(?:[.!?\n]+|$)", re.S)


# ---- Text utilities ------------------------------------------------------

def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text or "").split())


def fold(text):
    """Case- and accent-insensitive form used for comparisons."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


ZERO_WIDTH_JOINERS = "\u200c\u200d"  # ZWNJ, ZWJ


def _in_word(ch):
    # Combining marks (Hindi, Telugu, Malayalam vowel signs, virama...) and
    # the zero-width joiners used in Indic scripts belong to the word;
    # Python's \w would split words at them.
    return ch.isalnum() or unicodedata.category(ch)[0] == "M" or ch in ZERO_WIDTH_JOINERS


def tokenize(text):
    """(word, start, end) for each word."""
    tokens, start = [], None

    for i, ch in enumerate(text + " "):
        if _in_word(ch):
            start = i if start is None else start
        elif start is not None:
            tokens.append((text[start:i], start, i))
            start = None

    return tokens


def ngrams(tokens, max_n):
    """(text, start, end) spans of 1..max_n adjacent words."""
    return [
        (" ".join(t[0] for t in tokens[i:i + n]),
         tokens[i][1], tokens[i + n - 1][2])
        for n in range(1, max_n + 1)
        for i in range(len(tokens) - n + 1)
    ]


def sentence_at(text, position):
    """The sentence containing ``position`` (the premise for negation)."""
    for match in _SENTENCE.finditer(text):
        if match.start() <= position < match.end():
            return match.group().strip()
    return text


# ---- Candidate detectors: each returns {(keyword, start, end)} ------------

def find_exact(tokens):
    """Whole-word matches, ignoring case and accents."""
    found = set()

    for keyword in KEYWORDS:
        target = fold(keyword)
        size = len(target.split())

        for text, start, end in ngrams(tokens, size):
            if len(text.split()) == size and fold(text) == target:
                found.add((keyword, start, end))

    return found


def find_semantic(token_lists):

    size = max(len(k.split()) for k in KEYWORDS)
    spans = [
        (index, span)
        for index, tokens in enumerate(token_lists)
        for span in ngrams(tokens, size)
    ]
    found = [set() for _ in token_lists]

    if not spans:
        return found

    similarity = embed([s[0].casefold() for _, s in spans]) @ embed(KEYWORDS).T
    best = {}

    for (index, span), row in zip(spans, similarity):
        k = int(row.argmax())  # each span votes for its closest keyword
        if row[k] >= SEMANTIC_THRESHOLD and row[k] > best.get((index, k), (0,))[0]:
            best[(index, k)] = (row[k], span)

    for (index, k), (_, span) in best.items():
        found[index].add((KEYWORDS[k], span[1], span[2]))

    return found


# ---- Engine ---------------------------------------------------------------

def warm_up():
    """Load models and cache keyword embeddings (call at startup)."""
    load_models()
    embed(KEYWORDS)


def detect_batch(engagement_names):
    """list[str] -> list[bool]; True = Delete."""
    texts = [normalize(name) for name in engagement_names]
    tokens = [tokenize(text) for text in texts]

    candidates = [
        exact | semantic
        for exact, semantic in zip(
            map(find_exact, tokens), find_semantic(tokens)
        )
    ]

    # Delete negation check: is the candidate's sentence "do not delete"?
    items = [(i, c) for i, found in enumerate(candidates) for c in found]
    pairs = [
        (sentence_at(texts[i], start).casefold(), f"Do not {keyword.casefold()}.")
        for i, (keyword, start, _) in items
    ]
    negated = {
        i for (i, _), score in zip(items, entailment(pairs))
        if score >= INTENT_NEGATION_THRESHOLD
    }

    # Delete = at least one candidate and none of them negated.
    return [bool(found) and i not in negated for i, found in enumerate(candidates)]
