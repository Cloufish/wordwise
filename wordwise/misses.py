"""Remembers lookups that found nothing, so that scans don't repeat them for a while."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from . import storage

RETRY_DAYS = 30
_NEVER = "9999-12-31"
_FILE = "misses.json"


def _today() -> date:
    return date.today()


class Misses:
    def __init__(self, search_again: bool = False):
        """With search_again, known misses are looked up once more."""
        self._search_again = search_again
        oldest = (_today() - timedelta(days=RETRY_DAYS)).isoformat()
        # Lookup -> ISO date it was last tried; those compare correctly as text.
        self._days = {key: day for key, day in storage.read(_FILE, {}).items() if day > oldest}

    def is_known(self, key: Optional[str]) -> bool:
        return not self._search_again and key in self._days

    def is_settled(self, key: Optional[str]) -> bool:
        return self._days.get(key) == _NEVER

    def settle(self, key: str) -> None:
        """For answers that won't change, so that scans never repeat the lookup."""
        self._days[key] = _NEVER
        self._save()

    def add(self, key: str) -> None:
        self._days[key] = _today().isoformat()
        self._save()

    def forget(self, key: str) -> None:
        if self._days.pop(key, None):
            self._save()

    def _save(self) -> None:
        try:
            storage.write(_FILE, self._days)
        except OSError:
            pass  # Only means the lookup is repeated next time.
