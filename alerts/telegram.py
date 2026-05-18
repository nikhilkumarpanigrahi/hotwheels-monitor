"""
Telegram alerting via Bot API.

Sends formatted product availability alerts to a configured chat.
"""
import requests
from utils.logger import get_logger

logger = get_logger("alerts.telegram")


class TelegramAlerter:
    """Sends product availability alerts via Telegram Bot API."""

    def __init__(self, token: str, chat_id: str):
        self.token = token
        self.chat_id = chat_id
        self.base_url = f"https://api.telegram.org/bot{token}"

    def send_alert(self, product: dict) -> bool:
        """Send a single product alert.

        Returns True on success, False on failure (logs error).
        """
        pincode = product.get("pincode", "unknown")
        discovered = product.get("discovered_at", "")

        message = (
            "🔥 HOT WHEELS FOUND\n\n"
            f"📍 Store: {product['store']}\n"
            f"🏷️ Name: {product['name']}\n"
            f"💰 Price: {product['price']}\n"
            f"📮 Pincode: {pincode}\n"
            f"🕐 Found: {discovered}\n\n"
            f"Link:\n{product['url']}"
        )

        try:
            resp = requests.post(
                f"{self.base_url}/sendMessage",
                json={
                    "chat_id": self.chat_id,
                    "text": message,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": False,
                },
                timeout=15,
            )
            resp.raise_for_status()
            logger.info(f"Alert sent: {product['name']} (pincode: {pincode})")
            return True
        except Exception as exc:
            logger.error(f"Telegram alert failed for {product['name']}: {exc}")
            return False
