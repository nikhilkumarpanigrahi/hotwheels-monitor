"""
Application configuration loaded from environment variables.

All settings are immutable and validated at startup.
"""
import os
import sys
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _require_env(key: str) -> str:
    """Raise SystemExit if environment variable is missing or empty."""
    value = os.getenv(key, "").strip()
    if not value:
        print(f"ERROR: {key} is required", file=sys.stderr)
        sys.exit(1)
    return value


def _int_env(key: str, default: str) -> int:
    """Parse integer from environment, exiting on invalid input."""
    raw = os.getenv(key, default).strip()
    try:
        return int(raw)
    except ValueError:
        print(f"ERROR: {key} must be an integer, got: {raw!r}", file=sys.stderr)
        sys.exit(1)


def _list_env(key: str, required: bool = False) -> list[str]:
    """Parse comma-separated list from environment."""
    raw = os.getenv(key, "").strip()
    if not raw:
        if required:
            print(f"ERROR: {key} is required", file=sys.stderr)
            sys.exit(1)
        return []
    return [item.strip().lower() for item in raw.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    """Immutable application configuration."""

    TELEGRAM_TOKEN: str
    TELEGRAM_CHAT_ID: str
    TARGET_SITES: list[str]
    BLINKIT_URL: str
    BLINKIT_PINCODES: list[str]
    WATCHLIST: list[str]
    SCRAPE_INTERVAL: int
    PLAYWRIGHT_TIMEOUT: int
    SEEN_EXPIRY_DAYS: int

    @classmethod
    def from_env(cls) -> "Settings":
        """Load and validate settings from environment variables."""
        return cls(
            TELEGRAM_TOKEN=_require_env("TELEGRAM_TOKEN"),
            TELEGRAM_CHAT_ID=_require_env("TELEGRAM_CHAT_ID"),
            TARGET_SITES=_list_env("TARGET_SITES", required=True),
            BLINKIT_URL=os.getenv("BLINKIT_URL", "https://blinkit.com").strip(),
            BLINKIT_PINCODES=_list_env("BLINKIT_PINCODES"),
            WATCHLIST=_list_env("WATCHLIST"),
            SCRAPE_INTERVAL=_int_env("SCRAPE_INTERVAL", "300"),
            PLAYWRIGHT_TIMEOUT=_int_env("PLAYWRIGHT_TIMEOUT", "30000"),
            SEEN_EXPIRY_DAYS=_int_env("SEEN_EXPIRY_DAYS", "7"),
        )
