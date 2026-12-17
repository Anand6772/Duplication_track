"""Detection engine.

Input is a list of ``engagement_name`` strings and nothing else - the engine
has no access to any other spreadsheet data. Output per string is exactly
POSITIVE or NEGATIVE.
"""
from config import INTENT_KEYWORDS
from detectors.fuzzy_detector import detect_with_fuzzy
from detectors.intent_classifier import NliIntentClassifier
from detectors.multilingual_detector import detect_with_multilingual_batch
from detectors.negation_detector import negation_detector
from detectors.regex_detector import detect_with_regex, normalize_text
from detectors.spacy_detector import tokenize
from dictionary_loader import load_keyword_dictionary

POSITIVE = "POSITIVE"
NEGATIVE = "NEGATIVE"

# Loaded once at import/startup; the single source is the dictionary loader.
KEYWORDS = load_keyword_dictionary()

INTENT_CLASSIFIER = NliIntentClassifier(negation_detector)

_METHOD_PRIORITY = {"regex": 0, "fuzzy": 1, "semantic": 2}


def _negative(reason="no keyword candidate"):
    return {
        "classification": NEGATIVE,
        "keyword": None,
        "matched_text": None,
        "method": None,
        "score": 0.0,
        "reason": reason,
    }


def _best_candidates(raw_matches):
    """One candidate per (keyword, span); exact beats fuzzy beats semantic."""
    best = {}
    for match in raw_matches:
        key = (match["keyword"], match["start"], match["end"])
        current = best.get(key)
        if current is None or (
            _METHOD_PRIORITY[match["method"]]
            < _METHOD_PRIORITY[current["method"]]
        ):
            best[key] = match
    return list(best.values())


def detect_batch(engagement_names, keywords=None):
    """engagement_names: list[str] -> list[dict], same order."""
    keywords = KEYWORDS if keywords is None else keywords

    texts = [normalize_text(name) for name in engagement_names]
    token_lists = [tokenize(text) for text in texts]

    semantic = detect_with_multilingual_batch(token_lists, keywords)

    candidates = []
    for text, tokens, sem in zip(texts, token_lists, semantic):
        if not text:
            candidates.append([])
            continue
        candidates.append(_best_candidates(
            detect_with_regex(text, keywords)
            + detect_with_fuzzy(tokens, keywords)
            + sem
        ))

    # Delete-specific intent/negation: only for configured keywords.
    intent_items, intent_refs = [], []
    for index, matches in enumerate(candidates):
        for match in matches:
            if match["keyword"].casefold() in INTENT_KEYWORDS:
                intent_items.append((
                    texts[index], match["keyword"],
                    match["start"], match["end"],
                ))
                intent_refs.append(match)

    for match, intent in zip(
        intent_refs, INTENT_CLASSIFIER.classify_batch(intent_items)
    ):
        match["intent_positive"] = intent.positive
        match["negation_score"] = intent.negation_score

    results = []
    for matches in candidates:
        if not matches:
            results.append(_negative())
            continue

        # Intent keywords that are negated/ambiguous veto the row; other
        # keywords (RF, Backup, Restore) are positive on detection alone.
        vetoed = {
            m["keyword"] for m in matches
            if m["keyword"].casefold() in INTENT_KEYWORDS
            and not m["intent_positive"]
        }
        positives = [
            m for m in matches
            if m["keyword"] not in vetoed
            and (
                m["keyword"].casefold() not in INTENT_KEYWORDS
                or m["intent_positive"]
            )
        ]

        if not positives:
            results.append(_negative("negated or ambiguous instruction"))
            continue

        top = max(
            positives,
            key=lambda m: (-_METHOD_PRIORITY[m["method"]], m["score"]),
        )
        results.append({
            "classification": POSITIVE,
            "keyword": top["keyword"],
            "matched_text": top["matched_text"],
            "method": top["method"],
            "score": top["score"],
            "reason": "positive instruction",
        })

    return results

