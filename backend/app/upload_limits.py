"""Persistent upload limit, bounded by the deployment's configured maximum."""
import json
import os
from pathlib import Path
import tempfile


def settings_path() -> Path:
    return Path(os.getenv("UPLOAD_LIMIT_SETTINGS_PATH", "data/upload-limits.json"))


def effective_limit(ceiling: int) -> int:
    try:
        value = json.loads(settings_path().read_text())["max_file_size_mb"]
        if type(value) is int and value > 0:
            return min(value, ceiling)
    except (FileNotFoundError, ValueError, KeyError, TypeError):
        pass
    return ceiling


def save_limit(value: int) -> None:
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # Atomic replacement keeps readers safe during concurrent updates.
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        json.dump({"max_file_size_mb": value}, handle)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
