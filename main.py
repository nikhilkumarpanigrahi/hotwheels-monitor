"""
Hot Wheels Stock Monitor.

Orchestrates concurrent scraping across multiple sites and pincodes,
filters results against a user-defined watchlist, deduplicates alerts,
and dispatches Telegram notifications.
"""
import argparse
import asyncio
import sys
from datetime import datetime
from typing import cast
from config.settings import Settings
from scrapers import get_scrapers
from storage.manager import StorageManager
from alerts.telegram import TelegramAlerter
from utils.filters import is_hot_wheels, matches_watchlist
from utils.logger import get_logger

logger = get_logger("main")


async def run_monitor(dry_run: bool = False) -> None:
    """Execute one full monitoring cycle."""
    settings = Settings.from_env()

    storage = StorageManager(expiry_days=settings.SEEN_EXPIRY_DAYS)
    alerter = TelegramAlerter(settings.TELEGRAM_TOKEN, settings.TELEGRAM_CHAT_ID)
    scrapers = get_scrapers(settings.TARGET_SITES, settings)

    if not scrapers:
        logger.error("No valid scrapers configured. Exiting.")
        sys.exit(1)

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    logger.info("=" * 60)
    logger.info("Hot Wheels Monitor Started")
    if dry_run:
        logger.info("MODE: DRY RUN (no Telegram alerts will be sent)")
    logger.info(f"Sites: {settings.TARGET_SITES}")
    logger.info(f"Pincodes: Blinkit={settings.BLINKIT_PINCODES}")
    logger.info(f"Watchlist: {settings.WATCHLIST}")
    logger.info(f"Timestamp: {now}")
    logger.info("=" * 60)

    # Run all scrapers concurrently
    results = await asyncio.gather(
        *[scraper.scrape() for scraper in scrapers],
        return_exceptions=True,
    )

    all_products: list[dict] = []
    for idx, raw in enumerate(results):
        scraper_name = scrapers[idx].STORE_NAME
        if isinstance(raw, BaseException):
            logger.error(f"Scraper '{scraper_name}' failed: {raw}")
            continue
        products: list[dict] = cast(list[dict], raw)
        for p in products:
            p["discovered_at"] = now
        all_products.extend(products)
        logger.info(f"Scraper '{scraper_name}' returned {len(products)} products")

    logger.info(f"Total products scraped across all sites: {len(all_products)}")

    # Filter and deduplicate
    filtered_products: list[dict] = []
    for product in all_products:
        name = product.get("name", "")
        url = product.get("url", "")
        pincode = product.get("pincode", "unknown")

        if not name or not url:
            continue

        if not is_hot_wheels(name):
            logger.debug(f"FILTER [not Hot Wheels]: {name}")
            continue

        if not matches_watchlist(name, settings.WATCHLIST):
            logger.debug(f"FILTER [no watchlist match]: {name}")
            continue

        if not storage.is_new(url, pincode):
            logger.debug(f"FILTER [already seen for pincode {pincode}]: {name}")
            continue

        filtered_products.append(product)

    logger.info(f"Products matching filters: {len(filtered_products)}")

    # Alert
    alerts_sent = 0
    for product in filtered_products:
        if dry_run:
            logger.info("\n" + "=" * 40)
            logger.info("[DRY RUN] Would send alert:")
            logger.info(f"Store: {product['store']}")
            logger.info(f"Name: {product['name']}")
            logger.info(f"Price: {product['price']}")
            logger.info(f"Pincode: {product.get('pincode', 'unknown')}")
            logger.info(f"Discovered: {product.get('discovered_at', '')}")
            logger.info(f"URL: {product['url']}")
            logger.info("=" * 40 + "\n")
            storage.mark_seen(product["url"], product.get("pincode", "unknown"))
            alerts_sent += 1
        else:
            if alerter.send_alert(product):
                storage.mark_seen(product["url"], product.get("pincode", "unknown"))
                alerts_sent += 1

    logger.info("=" * 60)
    logger.info(f"Monitor complete. Alerts sent: {alerts_sent}")
    if dry_run:
        logger.info("(Dry run mode - no real alerts were sent)")
    logger.info("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Hot Wheels Stock Monitor")
    parser.add_argument("--dry-run", action="store_true", help="Run without sending Telegram alerts")
    args = parser.parse_args()
    asyncio.run(run_monitor(dry_run=args.dry_run))
