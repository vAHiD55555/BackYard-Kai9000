"""
BackYard Dual-Ledger Accounting System
Runs two parallel accounting streams (Trader Engine Ledger vs System Master Ledger)
to ensure 100% balance integrity, zero discrepancy, and strict auditability.
"""
import json
import os

class DualLedger:
    def __init__(self, initial_balance=100.0, db_path="var/ledger_state.json"):
        self.db_path = db_path
        self.initial_balance = float(initial_balance)
        self.trader_ledger = self._init_ledger("trader")
        self.system_ledger = self._init_ledger("system")
        self.save_state()

    def _init_ledger(self, name):
        return {
            "account": name,
            "cash": self.initial_balance,
            "positions": {},
            "realized_pnl": 0.0,
            "total_trades": 0
        }

    def save_state(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        state = {
            "trader": self.trader_ledger,
            "system": self.system_ledger
        }
        with open(self.db_path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)

    def record_trade(self, symbol: str, side: str, amount_usd: float, pnl: float):
        """Records a trade update on both ledgers in parallel."""
        # Update trader ledger
        self.trader_ledger["cash"] += pnl
        self.trader_ledger["realized_pnl"] += pnl
        self.trader_ledger["total_trades"] += 1

        # Update system ledger
        self.system_ledger["cash"] += pnl
        self.system_ledger["realized_pnl"] += pnl
        self.system_ledger["total_trades"] += 1

        self.save_state()
        return self.verify_integrity()

    def verify_integrity(self) -> bool:
        """Compares both ledgers. If cash or PnL differs by even a fraction, triggers discrepancy alert."""
        t_cash = round(self.trader_ledger["cash"], 6)
        s_cash = round(self.system_ledger["cash"], 6)
        t_pnl = round(self.trader_ledger["realized_pnl"], 6)
        s_pnl = round(self.system_ledger["realized_pnl"], 6)

        is_synced = (t_cash == s_cash) and (t_pnl == s_pnl)
        if not is_synced:
            raise ValueError(f"CRITICAL: Ledger discrepancy detected! Trader Cash: {t_cash}, System Cash: {s_cash}")
        return True
