import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("BOT_TOKEN", "123456:TEST_TOKEN")
os.environ.setdefault("GROUP_ID", "-1001234567890")
os.environ.setdefault("ADMIN_IDS", "123456789")

from app.buy_alerts import BuyEvent, format_buy_alert
from app.moderation import contains_untrusted_link
import app.storage as storage


class BuyAlertTests(unittest.TestCase):
    def test_formats_rep_buy(self):
        signature = "5" * 64
        event = BuyEvent(
            token_symbol="REP",
            buyer="Wallet123",
            token_amount="1,000",
            signature=signature,
            solscan_url=f"https://solscan.io/tx/{signature}",
        )
        text = format_buy_alert(event)
        self.assertIn("REP BUY", text)
        self.assertIn("Wallet123", text)
        self.assertIn(signature, text)

    def test_rejects_non_solscan_link(self):
        signature = "5" * 64
        event = BuyEvent("DEM", "Wallet123", "10", signature, f"https://evil.example/tx/{signature}")
        with self.assertRaises(ValueError):
            format_buy_alert(event)

    def test_rejects_signature_link_mismatch(self):
        event = BuyEvent("DEM", "Wallet123", "10", "abc", "https://solscan.io/tx/different")
        with self.assertRaises(ValueError):
            format_buy_alert(event)


class ModerationTests(unittest.TestCase):
    def test_allows_official_link(self):
        self.assertFalse(contains_untrusted_link("Official link https://t.me/example"))

    def test_rejects_untrusted_link(self):
        self.assertTrue(contains_untrusted_link("Visit https://phishing.example/login"))

    def test_ignores_plain_text_without_link(self):
        self.assertFalse(contains_untrusted_link("Welcome to REP vs DEM"))


class SavedFilterTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        storage.DB_PATH = Path(self.temp_dir.name) / "filters.sqlite3"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_filter_add_get_and_remove(self):
        storage.add_filter("Website Hours", "Official site is available 24/7")
        self.assertEqual(storage.get_filter("WEBSITE HOURS"), "Official site is available 24/7")
        self.assertTrue(storage.remove_filter("website hours"))
        self.assertIsNone(storage.get_filter("website hours"))


if __name__ == "__main__":
    unittest.main()
