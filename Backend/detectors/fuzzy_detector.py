"""Minor spelling / typographical variation detection with RapidFuzz."""
from rapidfuzz import fuzz

from config import FUZZY_MIN_LENGTH, FUZZY_THRESHOLD
from detectors.regex_detector import fold


def detect_with_fuzzy(tokens: list, keywords: list) -> list:
    matches = []

    for keyword in keywords:
        words = fold(keyword).split()
        n = len(words)
        target = " ".join(words)

        # Short keywords (e.g. "RF") are exact-only: fuzzy would be noise.
        if len(target) < FUZZY_MIN_LENGTH:
            continue

        for i in range(len(tokens) - n + 1):
            window = tokens[i:i + n]
            candidate = " ".join(t.lemma for t in window)

            if candidate == target or len(candidate) < FUZZY_MIN_LENGTH:
                continue

            score = fuzz.ratio(candidate, target)

            if score >= FUZZY_THRESHOLD:
                matches.append({
                    "keyword": keyword,
                    "matched_text": " ".join(t.text for t in window),
                    "method": "fuzzy",
                    "score": round(score / 100, 4),
                    "start": window[0].start,
                    "end": window[-1].end,
                })

    return matches
