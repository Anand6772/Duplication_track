import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

# --- Application ---------------------------------------------------------
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "32"))
DEVICE = os.getenv("DEVICE", "cpu")

# --- Keyword dictionary --------------------------------------------------
# "json" today; a "servicenow" source can be plugged in later without
# touching the detection engine (see dictionary_loader.py).
KEYWORD_SOURCE = os.getenv("KEYWORD_SOURCE", "json")
DICTIONARY_PATH = BASE_DIR / "data" / "keyword_dictionary.json"

# --- Excel ---------------------------------------------------------------
# The ONLY column that is ever read for detection.
DETECTION_COLUMN = "engagement_name"
PREVIEW_ROW_LIMIT = int(os.getenv("PREVIEW_ROW_LIMIT", "500"))

# --- Detection thresholds ------------------------------------------------
# RapidFuzz similarity (0-100) for minor spelling/typo variations.
FUZZY_THRESHOLD = float(os.getenv("FUZZY_THRESHOLD", "85"))
# Keywords/tokens shorter than this only match exactly (avoids "RF" noise).
FUZZY_MIN_LENGTH = int(os.getenv("FUZZY_MIN_LENGTH", "4"))
# BGE-M3 cosine similarity (0-1) for cross-lingual candidate identification.
SEMANTIC_THRESHOLD = float(os.getenv("SEMANTIC_THRESHOLD", "0.60"))
# Keywords shorter than this are never matched semantically (acronyms).
SEMANTIC_MIN_KEYWORD_LENGTH = int(os.getenv("SEMANTIC_MIN_KEYWORD_LENGTH", "4"))

# --- Delete intent / negation (mDeBERTa XNLI) ----------------------------
# Intent + negation analysis is applied ONLY to these keywords (casefolded).
INTENT_KEYWORDS = {
    item.strip().casefold()
    for item in os.getenv("INTENT_KEYWORDS", "delete").split(",")
    if item.strip()
}
# A Delete candidate is NEGATIVE when the "should not happen" hypothesis is
# entailed with at least this probability; otherwise it is a positive instruction.
INTENT_NEGATION_THRESHOLD = float(os.getenv("INTENT_NEGATION_THRESHOLD", "0.40"))

# Words taken on each side of the candidate for the focused NLI premises
# (left view and right view are scored separately).
INTENT_CONTEXT_WORDS = int(os.getenv("INTENT_CONTEXT_WORDS", "3"))

NEGATION_MODEL = os.getenv(
    "NEGATION_MODEL", "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"
)
EMBEDDING_MODEL = os.getenv("MULTILINGUAL_EMBEDDING_MODEL", "BAAI/bge-m3")

