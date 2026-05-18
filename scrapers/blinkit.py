"""
Blinkit scraper using Playwright.

Navigates Blinkit, sets location by pincode, searches for Hot Wheels,
and extracts product cards from the search results page.
"""
import asyncio
from playwright.async_api import async_playwright, Page
from scrapers.base import BaseScraper, Product
from utils.logger import get_logger

logger = get_logger("scrapers.blinkit")
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


class BlinkitScraper(BaseScraper):
    """Scrape Hot Wheels products from Blinkit."""

    STORE_NAME = "Blinkit"

    def __init__(self, url: str, pincodes: list[str], timeout_ms: int = 30000):
        self.url = url
        self.pincodes = pincodes
        self.timeout_ms = timeout_ms

    async def _set_location(self, page: Page, pincode: str) -> bool:
        """Open Blinkit and set delivery location to the given pincode."""
        try:
            logger.debug(f"Setting Blinkit location for pincode: {pincode}")
            await page.goto(self.url, wait_until="networkidle", timeout=self.timeout_ms)
            await asyncio.sleep(2)

            search_input = page.locator(
                'input.LocationSearchBox__InputSelect-sc-1k8u6a6-0, '
                'input[placeholder*="search delivery location" i]'
            ).first
            await search_input.wait_for(state="visible", timeout=5000)
            await search_input.fill(pincode)
            await asyncio.sleep(1)
            await search_input.press("Enter")
            await asyncio.sleep(2)

            # Accept first suggestion if dropdown appears
            try:
                first = page.locator(
                    '.LocationSearchResults__ResultItem, .LocationSearchResult'
                ).first
                if await first.is_visible(timeout=3000):
                    await first.click()
                    await asyncio.sleep(2)
            except Exception:
                pass

            await page.keyboard.press("Escape")
            await asyncio.sleep(1)

            logger.info(f"Blinkit location set to pincode: {pincode}")
            return True
        except Exception as exc:
            logger.error(f"Failed to set Blinkit location for {pincode}: {exc}")
            return False

    async def _extract_products(self, page: Page, pincode: str) -> list[Product]:
        """Navigate to Hot Wheels search and extract product cards."""
        try:
            logger.debug("Searching for Hot Wheels on Blinkit...")
            await page.goto(
                f"{self.url}/s/?q=hot+wheels",
                wait_until="networkidle",
                timeout=self.timeout_ms,
            )
            await asyncio.sleep(3)

            items: list[Product] = await page.evaluate(
                """
                () => {
                    const products = [];
                    const cards = Array.from(document.querySelectorAll('div[id]'))
                        .filter(div => /^\\d+$/.test(div.id) && div.querySelector('[class*="line-clamp-2"]'));

                    cards.forEach(card => {
                        const nameEl = card.querySelector('.tw-text-300.tw-font-semibold.tw-line-clamp-2, [class*="line-clamp-2"]');
                        const name = nameEl ? nameEl.innerText.trim() : '';

                        const priceEl = card.querySelector('.tw-text-200.tw-font-semibold, [class*="text-200"][class*="font-semibold"]');
                        const price = priceEl ? priceEl.innerText.trim() : '';

                        const addBtn = card.querySelector('[role="button"], .tw-bg-green-050');
                        const stock = !!addBtn && addBtn.innerText.includes('ADD');

                        // Blinkit product cards use JS navigation, not anchor tags.
                        // Construct a search URL from the product name for best UX.
                        const searchUrl = name 
                            ? `https://blinkit.com/s/?q=${encodeURIComponent(name)}`
                            : window.location.href;

                        if (name && name.toLowerCase().includes('hot wheels')) {
                            products.push({ name, price, url: searchUrl, stock });
                        }
                    });
                    return products;
                }
                """
            )

            for item in items:
                item["store"] = f"Blinkit (Pincode: {pincode})"
                item["pincode"] = pincode

            logger.info(f"Extracted {len(items)} products from Blinkit")
            return items
        except Exception as exc:
            logger.error(f"Failed to extract Blinkit products for {pincode}: {exc}")
            return []

    async def scrape(self) -> list[Product]:
        """Iterate over configured pincodes and aggregate products."""
        all_products: list[Product] = []
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            for pincode in self.pincodes:
                context = await browser.new_context(
                    viewport={"width": 1280, "height": 720},
                    user_agent=USER_AGENT,
                )
                page = await context.new_page()
                try:
                    if await self._set_location(page, pincode):
                        products = await self._extract_products(page, pincode)
                        all_products.extend(products)
                        logger.info(
                            f"Blinkit pincode {pincode}: found {len(products)} products"
                        )
                    else:
                        logger.warning(
                            f"Skipping Blinkit pincode {pincode} due to location failure"
                        )
                except Exception as exc:
                    logger.error(f"Blinkit scraper error for pincode {pincode}: {exc}")
                finally:
                    await context.close()
            await browser.close()
        return all_products
