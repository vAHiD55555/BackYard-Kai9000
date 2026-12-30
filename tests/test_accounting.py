import unittest
import os
from backyard.accounting import DualLedger

class TestDualLedger(unittest.TestCase):
    def setUp(self):
        self.ledger = DualLedger(initial_balance=100.0, db_path="tests/test_ledger.json")

    def tearDown(self):
        if os.path.exists("tests/test_ledger.json"):
            os.remove("tests/test_ledger.json")

    def test_parallel_accounting_sync(self):
        # Record a winning trade ($5 profit)
        synced = self.ledger.record_trade("BTCUSDT", "BUY", 10.0, pnl=5.0)
        self.assertTrue(synced)
        self.assertEqual(self.ledger.trader_ledger["cash"], 105.0)
        self.assertEqual(self.ledger.system_ledger["cash"], 105.0)

    def test_discrepancy_catch(self):
        # Force a manual discrepancy to test safety catch
        self.ledger.trader_ledger["cash"] = 200.0
        with self.assertRaises(ValueError):
            self.ledger.verify_integrity()

if __name__ == "__main__":
    unittest.main()
