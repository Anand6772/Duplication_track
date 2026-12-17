"""Text normalization and exact (regex) keyword detection."""
import re
import unicodedata

_WHITESPACE = re.compile(r"\s+")
_PATTERN_CACHE = {}


def normalize_text(text: str) -> str:
    """NFKC-normalize, repair stray whitespace, keep original letters."""
    text = unicodedata.normalize("NFKC", text or "")
    return _WHITESPACE.sub(" ", text).strip()


def fold(text: str) -> str:
    """Case- and accent-insensitive form used for comparisons."""
    decomposed = unicodedata.normalize("NFKD", (text or "").casefold())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def _pattern(keyword: str):
    if keyword not in _PATTERN_CACHE:
        body = r"\s+".join(re.escape(p) for p in fold(keyword).split())
        _PATTERN_CACHE[keyword] = re.compile(
            rf"(?<![^\W_]){body}(?![^\W_])", re.UNICODE
        )
    return _PATTERN_CACHE[keyword]


def detect_with_regex(text: str, keywords: list) -> list:
    """Whole-word exact matches. Offsets refer to the *folded* text, which
    has the same length as the input for all but exotic characters, so they
    are only used for sentence-context lookup."""
    folded = fold(text)
    matches = []

    for keyword in keywords:
        for found in _pattern(keyword).finditer(folded):
            matches.append({
                "keyword": keyword,
                "matched_text": (text if len(text) == len(folded) else folded)[found.start():found.end()],
                "method": "regex",
                "score": 1.0,
                "start": found.start(),
                "end": found.end(),
            })

    return matches

