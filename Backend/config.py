import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

# --- From .env -----------------------------------------------------------
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
MODEL_DIR = str(BASE_DIR / os.getenv("MODEL_DIR", "nli_model"))  # folder next to the app

PREVIEW_ROW_LIMIT = 500

# --- Excel ---------------------------------------------------------------
DETECTION_COLUMN = "engagement_name"
REVIEW_NOTES_COLUMN = "Review Notes"
REVIEW_NOTES_FILTER = "delete in file name"

# --- Detection -----------------------------------------------------------
DELETE_THRESHOLD = 0.50  # model probability above which a name is "Delete"
