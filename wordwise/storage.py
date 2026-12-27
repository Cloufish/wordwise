"""Small JSON files that survive restarts and add-on updates."""

from __future__ import annotations

import json
from pathlib import Path

# Anki keeps an add-on's user_files folder when it updates the add-on.
FOLDER = Path(__file__).resolve().parent / "user_files"


def read(name: str, default):
    try:
        return json.loads((FOLDER / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write(name: str, data) -> None:
    FOLDER.mkdir(exist_ok=True)
    (FOLDER / name).write_text(json.dumps(data), encoding="utf-8")
