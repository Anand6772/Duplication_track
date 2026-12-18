import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

# --- From .env -----------------------------------------------------------
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
NEGATION_MODEL = os.getenv("NEGATION_MODEL")
EMBEDDING_MODEL = os.getenv("MULTILINGUAL_EMBEDDING_MODEL")

PREVIEW_ROW_LIMIT = 500  

# --- Keywords ------------------------------------------------------------
# Words/phrases (any language) that mean "delete". Add aliases here.
KEYWORDS = ["Delete"]

# --- Excel ---------------------------------------------------------------
DETECTION_COLUMN = "engagement_name"  

# --- Detection thresholds ------------------------------------------------
SEMANTIC_THRESHOLD = 0.60  # BGE-M3 cosine similarity for cross-lingual matches
INTENT_NEGATION_THRESHOLD = 0.40  # "do not delete" entailment => Do Not Delete
