"""
Persistent deduplication storage with automatic expiry.

Tracks seen products by (url, pincode) pair and removes entries
older than a configurable number of days.
"""
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from utils.logger import get_logger

logger = get_logger("storage.manager")
DATE_FMT = "%Y-%m-%d"


class StorageManager:
    """JSON-backed store for deduplication with expiry."""

    def __init__(self, path: str = "storage/seen.json", expiry_days: int = 7):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.expiry_days = expiry_days
        self.entries: list[dict] = []
        self._load()

    def _load(self) -> None:
        """Restore entries from disk and prune expired records."""
        if not self.path.exists():
            logger.info("No existing seen.json; starting fresh.")
            return

        try:
            with self.path.open("r", encoding="utf-8") as f:
                data = json.load(f)

            raw = data.get("entries", [])
            if isinstance(raw, list):
                self.entries = raw
            else:
                self.entries = []

            # Legacy migration: flat "urls" or "keys" lists
            for legacy_key in ("urls", "keys"):
                legacy = data.get(legacy_key, [])
                if isinstance(legacy, list):
                    today = datetime.now().strftime(DATE_FMT)
                    for item in legacy:
                        if isinstance(item, str) and "|" in item:
                            parts = item.split("|")
                            self.entries.append(
                                {"url": parts[0], "pincode": parts[1], "date": today}
                            )
                        elif isinstance(item, str):
                            self.entries.append(
                                {"url": item, "pincode": "unknown", "date": today}
                            )

            self._prune()
            logger.info(f"Loaded {len(self.entries)} seen entries.")
        except Exception as exc:
            logger.warning(f"Could not load seen.json ({exc}); starting fresh.")
            self.entries = []

    def _save(self) -> None:
        """Atomically write entries back to disk."""
        tmp = self.path.with_suffix(".tmp")
        try:
            with tmp.open("w", encoding="utf-8") as f:
                json.dump({"entries": self.entries}, f, indent=2)
            os.replace(tmp, self.path)
        except Exception as exc:
            logger.error(f"Failed to persist seen.json: {exc}")

    def _prune(self) -> None:
        """Remove entries older than expiry_days."""
        cutoff = datetime.now() - timedelta(days=self.expiry_days)
        before = len(self.entries)
        self.entries = [
            e
            for e in self.entries
            if datetime.strptime(e.get("date", "2000-01-01"), DATE_FMT) >= cutoff
        ]
        after = len(self.entries)
        if before != after:
            logger.info(
                f"Pruned {before - after} expired entries (>{self.expiry_days} days old)."
            )
            self._save()

    def is_new(self, url: str, pincode: str) -> bool:
        """Return True if this (url, pincode) combination has not been seen."""
        self._prune()
        return not any(
            e.get("url") == url and e.get("pincode") == pincode for e in self.entries
        )

    def mark_seen(self, url: str, pincode: str) -> None:
        """Record this (url, pincode) as seen today, overwriting any stale entry."""
        today = datetime.now().strftime(DATE_FMT)
        self.entries = [
            e for e in self.entries if not (e.get("url") == url and e.get("pincode") == pincode)
        ]
        self.entries.append({"url": url, "pincode": pincode, "date": today})
        self._save()
        logger.debug(f"Marked seen: {url} | {pincode} | {today}")
