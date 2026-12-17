"""Keyword dictionary loading.

The detection engine only depends on ``load_keyword_dictionary()`` which
returns ``list[str]``. Where the keywords come from is a ``KeywordSource``
implementation, so switching from the JSON file to ServiceNow is a new
source class plus ``KEYWORD_SOURCE=servicenow`` - no detector changes.
"""
import json
from abc import ABC, abstractmethod
from pathlib import Path

from config import DICTIONARY_PATH, KEYWORD_SOURCE


class KeywordSource(ABC):

    @abstractmethod
    def fetch_keywords(self) -> list:
        """Return raw keyword entries (strings or {"name": ...} dicts)."""


class JsonKeywordSource(KeywordSource):

    def __init__(self, path: Path = DICTIONARY_PATH):
        self.path = Path(path)

    def fetch_keywords(self) -> list:
        if not self.path.exists():
            raise FileNotFoundError(
                f"Keyword dictionary not found: {self.path}"
            )

        with open(self.path, "r", encoding="utf-8") as file:
            data = json.load(file)

        keywords = data.get("keywords", [])

        if not isinstance(keywords, list):
            raise ValueError("The dictionary must contain a keywords list.")

        return keywords


class ServiceNowKeywordSource(KeywordSource):
    """Placeholder for the future ServiceNow API integration."""

    def fetch_keywords(self) -> list:
        raise NotImplementedError(
            "ServiceNow keyword retrieval is not implemented yet."
        )


_SOURCES = {
    "json": JsonKeywordSource,
    "servicenow": ServiceNowKeywordSource,
}


def _clean(raw_keywords) -> list:
    cleaned = []
    seen = set()

    for item in raw_keywords:
        value = item.get("name", "") if isinstance(item, dict) else item

        if not isinstance(value, str) or not value.strip():
            continue

        value = " ".join(value.split())

        if value.casefold() not in seen:
            seen.add(value.casefold())
            cleaned.append(value)

    return cleaned


def load_keyword_dictionary(source: KeywordSource | None = None) -> list:

    if source is None:
        source = _SOURCES[KEYWORD_SOURCE]()

    return _clean(source.fetch_keywords())
