"""
Product filtering utilities.

Determines if scraped products match Hot Wheels criteria
and user watchlist preferences.
"""


def is_hot_wheels(name: str) -> bool:
    """Check if product name contains 'hot wheels' (case-insensitive)."""
    return bool(name) and "hot wheels" in name.lower()


def matches_watchlist(name: str, watchlist: list[str]) -> bool:
    """Check if any watchlist keyword appears in the product name.

    Returns True if watchlist is empty (no filtering applied).
    """
    if not watchlist:
        return True
    if not name:
        return False
    name_lower = name.lower()
    return any(keyword in name_lower for keyword in watchlist)
