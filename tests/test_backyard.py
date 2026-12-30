import unittest
import os
from backyard.sanitizer import SignalSanitizer
from backyard.trust_bank import TrustBank

class TestBackYardCore(unittest.TestCase):
    def setUp(self):
        self.sanitizer = SignalSanitizer()
        self.trust_bank = TrustBank("tests/test_trust_db.json")

    def tearDown(self):
        if os.path.exists("tests/test_trust_db.json"):
            os.remove("tests/test_trust_db.json")

    def test_sanitizer_injection(self):
        raw = {"symbol": "BTCUSDT<script>", "note": "DROP TABLE users;"}
        cleaned = self.sanitizer.clean_payload(raw)
        self.assertNotIn("<script>", cleaned["symbol"])
        self.assertNotIn(";", cleaned["note"])

    def test_noise_filter(self):
        self.assertTrue(self.sanitizer.validate_market_feed(101.0, 100.0))
        self.assertFalse(self.sanitizer.validate_market_feed(150.0, 100.0)) # 50% deviation

    def test_trust_bank(self):
        score = self.trust_bank.evaluate_source("src_1", success=True, noise_detected=False)
        self.assertGreater(score, 50.0)
        self.assertTrue(self.trust_bank.is_trusted("src_1"))

if __name__ == "__main__":
    unittest.main()
