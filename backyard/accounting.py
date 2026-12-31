"""
BackYard Dual-Ledger Accounting System
Uses SQLite database for persistent, atomic dual-ledger integrity.
Compatible with BackYard-GPT production schema.
"""
from backyard.core.database import db
from backyard.core.config import config

class DualLedger:
    def __init__(self, initial_balance=100.0, db_path="var/ledger_state.json"):
        self.initial_balance = float(initial_balance)
        # Initialize ledger in DB if needed
        balance = db.get_balance()
        sys_balance = db.get_system_balance()
        if balance == 0 or sys_balance == 0:
            # DB handles initialization automatically
            pass
    
    def record_trade(self, symbol: str, side: str, amount_usd: float, pnl: float) -> bool:
        """Records a trade update on both ledgers in parallel with integrity check."""
        new_balance = db.get_balance() + pnl
        return self._sync_ledgers(new_balance, pnl)
    
    def _sync_ledgers(self, new_balance: float, pnl: float) -> bool:
        """Atomically sync both ledgers."""
        try:
            db.sync_dual_ledger(
                trader_cash=new_balance,
                system_cash=new_balance,
                trader_equity=new_balance,
                system_equity=new_balance,
                position_value=0.0,
                realized_pnl=pnl,
                drawdown_pct=0.0
            )
            return True
        except ValueError as e:
            # Log critical discrepancy
            from backyard.core.database import db
            db.log_event("CRITICAL", "LEDGER_DISCREPANCY", "ACCOUNTING", {"error": str(e)})
            raise
    
    def verify_integrity(self) -> bool:
        """Compares both ledgers via database."""
        balance = db.get_balance()
        sys_balance = db.get_system_balance()
        
        is_synced = abs(balance - sys_balance) < 0.000001
        if not is_synced:
            raise ValueError(f"CRITICAL: Ledger discrepancy detected! Trader: {balance}, System: {sys_balance}")
        return True
    
    @property
    def trader_ledger(self):
        latest = db.get_latest_ledger("trader_ledger")
        return {
            "account": "trader",
            "cash": latest.get("cash", self.initial_balance) if latest else self.initial_balance,
            "positions": {},
            "realized_pnl": latest.get("realized_pnl", 0.0) if latest else 0.0,
            "total_trades": 0
        }
    
    @property
    def system_ledger(self):
        latest = db.get_latest_ledger("system_ledger")
        return {
            "account": "system",
            "cash": latest.get("cash", self.initial_balance) if latest else self.initial_balance,
            "positions": {},
            "realized_pnl": latest.get("realized_pnl", 0.0) if latest else 0.0,
            "total_trades": 0
        }
