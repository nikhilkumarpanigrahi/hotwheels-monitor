"""
Scraper registry and factory.

Maps configured site names to scraper classes and instantiates them
with the correct settings.
"""
from typing import Callable
from config.settings import Settings
from scrapers.base import BaseScraper
from scrapers.blinkit import BlinkitScraper
from utils.logger import get_logger

__all__ = ["get_scrapers"]

logger = get_logger("scrapers.registry")

_REGISTRY: dict[str, Callable[[Settings], BaseScraper]] = {
    "blinkit": lambda s: BlinkitScraper(
        s.BLINKIT_URL, s.BLINKIT_PINCODES, s.PLAYWRIGHT_TIMEOUT
    ),
}


def get_scrapers(target_sites: list[str], settings: Settings) -> list[BaseScraper]:
    """Instantiate scrapers for the given target sites.

    Skips unknown sites with a warning.
    """
    scrapers: list[BaseScraper] = []
    for site in target_sites:
        key = site.lower().strip()
        factory = _REGISTRY.get(key)
        if factory is None:
            logger.warning(f"Unknown scraper '{site}'; skipping.")
            continue
        scrapers.append(factory(settings))
        logger.info(f"Registered scraper: {site}")
    return scrapers
