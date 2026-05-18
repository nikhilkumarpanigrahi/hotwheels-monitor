"""
Abstract base class for all product scrapers.

Every scraper must inherit from BaseScraper and implement scrape().
"""
from abc import ABC, abstractmethod
from typing import TypedDict


class Product(TypedDict, total=False):
    """Standard shape for a scraped product record."""

    name: str
    price: str
    url: str
    stock: bool
    store: str
    pincode: str
    discovered_at: str


class BaseScraper(ABC):
    """Abstract base for store-specific scrapers."""

    STORE_NAME: str = ""

    @abstractmethod
    async def scrape(self) -> list[Product]:
        """Scrape products from the store.

        Returns a list of product dicts conforming to Product.
        """
        raise NotImplementedError
