"""
BackYard SQLite Database Layer - Exact Match for BackYard-GPT Production Schema
"""
import sqlite3
import json
import os
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List
from contextlib import contextmanager
from backyard.core.config import config

# Exact production schema from BackYard-GPT
SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

-- Meta: key-value store (k, v)
CREATE TABLE IF NOT EXISTS meta (
    k TEXT PRIMARY KEY,
    v TEXT NOT NULL
);

-- Quotes: current bid/ask (symbol, bid, ask, ts, source)
CREATE TABLE IF NOT EXISTS quotes (
    symbol TEXT PRIMARY KEY,
    bid TEXT NOT NULL,
    ask TEXT NOT NULL,
    ts REAL NOT NULL,
    source TEXT
);

-- Quote ticks: historical tick data
CREATE TABLE IF NOT EXISTS quote_ticks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    symbol TEXT NOT NULL,
    bid TEXT NOT NULL,
    ask TEXT NOT NULL,
    source TEXT
);
CREATE INDEX IF NOT EXISTS idx_quote_ticks_symbol_ts ON quote_ticks(symbol, ts DESC);

-- Equity marks: periodic equity snapshots
CREATE TABLE IF NOT EXISTS equity_marks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    balance TEXT NOT NULL,
    equity TEXT NOT NULL,
    unrealized TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_equity_marks_ts ON equity_marks(ts DESC);

-- Orders: placed orders
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    ts TEXT NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    qty TEXT NOT NULL,
    entry TEXT NOT NULL,
    stop TEXT NOT NULL,
    status TEXT NOT NULL,
    source TEXT
);

-- Positions: open/closed positions
CREATE TABLE IF NOT EXISTS positions (
    id TEXT PRIMARY KEY,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    qty TEXT NOT NULL,
    entry TEXT NOT NULL,
    stop TEXT NOT NULL,
    opened TEXT NOT NULL,
    status TEXT NOT NULL,
    exit TEXT,
    pnl TEXT,
    source TEXT,
    closed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_positions_status ON positions(status);

-- Events: audit log
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    level TEXT NOT NULL,
    kind TEXT NOT NULL,
    actor TEXT NOT NULL,
    payload TEXT
);
CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts DESC);
CREATE INDEX IF NOT EXISTS idx_events_kind ON events(kind);

-- Trader ledger
CREATE TABLE IF NOT EXISTS trader_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    event TEXT NOT NULL,
    amount TEXT NOT NULL,
    balance TEXT NOT NULL,
    hash TEXT
);

-- System ledger
CREATE TABLE IF NOT EXISTS system_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    event TEXT NOT NULL,
    amount TEXT NOT NULL,
    balance TEXT NOT NULL,
    hash TEXT
);

-- Votes: supervision votes
CREATE TABLE IF NOT EXISTS votes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    agent TEXT NOT NULL,
    verdict TEXT NOT NULL,
    rationale TEXT
);

-- Trust: source trust scores
CREATE TABLE IF NOT EXISTS trust (
    source TEXT PRIMARY KEY,
    submitted INTEGER NOT NULL DEFAULT 0,
    accepted INTEGER NOT NULL DEFAULT 0,
    rejected INTEGER NOT NULL DEFAULT 0,
    wins INTEGER NOT NULL DEFAULT 0,
    losses INTEGER NOT NULL DEFAULT 0
);

-- Daily reports
CREATE TABLE IF NOT EXISTS daily_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_date TEXT NOT NULL UNIQUE,
    content_md TEXT NOT NULL,
    generated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Training dataset
CREATE TABLE IF NOT EXISTS training_dataset (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trade_id INTEGER NOT NULL,
    features_json TEXT NOT NULL,
    outcome_json TEXT NOT NULL,
    needs_review BOOLEAN NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

class Database:
    def __init__(self, db_path: Path = None):
        self.db_path = db_path or config.DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def _init_db(self):
        with self._conn() as conn:
            conn.executescript(SCHEMA)
            # Initialize meta if empty
            cur = conn.execute("SELECT COUNT(*) FROM meta")
            if cur.fetchone()[0] == 0:
                today = datetime.utcnow().strftime("%Y-%m-%d")
                init_data = [
                    ("balance", str(config.INITIAL_BALANCE)),
                    ("system_balance", str(config.INITIAL_BALANCE)),
                    ("initial", str(config.INITIAL_BALANCE)),
                    ("day_start", str(config.INITIAL_BALANCE)),
                    ("day_key", today),
                ]
                conn.executemany("INSERT OR IGNORE INTO meta (k, v) VALUES (?, ?)", init_data)
    
    # Meta operations
    def get_meta(self, key: str) -> Optional[str]:
        with self._conn() as conn:
            row = conn.execute("SELECT v FROM meta WHERE k = ?", (key,)).fetchone()
            return row["v"] if row else None
    
    def set_meta(self, key: str, value: str):
        with self._conn() as conn:
            conn.execute("INSERT OR REPLACE INTO meta (k, v) VALUES (?, ?)", (key, value))
    
    def get_balance(self) -> float:
        return float(self.get_meta("balance") or config.INITIAL_BALANCE)
    
    def get_system_balance(self) -> float:
        return float(self.get_meta("system_balance") or config.INITIAL_BALANCE)
    
    # Quotes
    def upsert_quote(self, symbol: str, bid: float, ask: float, ts: str, source: str = None):
        with self._conn() as conn:
            # Convert ts to unix timestamp if it's ISO format
            try:
                if isinstance(ts, str) and 'T' in ts:
                    ts_val = datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
                else:
                    ts_val = float(ts)
            except:
                ts_val = datetime.utcnow().timestamp()
            
            conn.execute("""
                INSERT INTO quotes (symbol, bid, ask, ts, source)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(symbol) DO UPDATE SET
                    bid=excluded.bid, ask=excluded.ask, ts=excluded.ts, source=excluded.source
            """, (symbol, str(bid), str(ask), ts_val, source))
            
            # Also insert tick
            conn.execute("""
                INSERT INTO quote_ticks (ts, symbol, bid, ask, source)
                VALUES (?, ?, ?, ?, ?)
            """, (ts_val, symbol, str(bid), str(ask), source))
    
    def get_quote(self, symbol: str) -> Optional[Dict]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM quotes WHERE symbol = ?", (symbol,)).fetchone()
            if row:
                d = dict(row)
                # Convert ts back to ISO for API compatibility
                d["ts"] = datetime.fromtimestamp(d["ts"]).isoformat() + "Z"
                d["bid"] = float(d["bid"])
                d["ask"] = float(d["ask"])
                return d
            return None
    
    def is_quote_fresh(self, symbol: str) -> bool:
        quote = self.get_quote(symbol)
        if not quote:
            return False
        try:
            quote_time = datetime.fromisoformat(quote["ts"].replace("Z", "+00:00"))
            age = (datetime.utcnow() - quote_time.replace(tzinfo=None)).total_seconds()
            return age <= config.QUOTE_TTL_SECONDS
        except:
            return False
    
    # Orders
    def create_order(self, order_id: str, symbol: str, side: str, qty: float, 
                     stop_loss: float, entry_price: float = None, source: str = None) -> str:
        with self._conn() as conn:
            now = datetime.utcnow().isoformat() + "Z"
            conn.execute("""
                INSERT INTO orders (id, ts, symbol, side, qty, entry, stop, status, source)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'FILLED', ?)
            """, (order_id, now, symbol, side, str(qty), str(entry_price or 0), str(stop_loss), source))
            return order_id
    
    def get_order(self, order_id: str) -> Optional[Dict]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            return dict(row) if row else None
    
    # Positions
    def open_position(self, position_id: str, symbol: str, side: str, qty: float, 
                      entry_price: float, stop_loss: float, opened_at: str = None, source: str = None) -> str:
        with self._conn() as conn:
            now = opened_at or datetime.utcnow().isoformat() + "Z"
            conn.execute("""
                INSERT INTO positions (id, symbol, side, qty, entry, stop, opened, status, source)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'OPEN', ?)
            """, (position_id, symbol, side, str(qty), str(entry_price), str(stop_loss), now, source))
            return position_id
    
    def close_position(self, position_id: str, price: float, realized_pnl: float, reason: str = "CLOSED") -> bool:
        with self._conn() as conn:
            now = datetime.utcnow().isoformat() + "Z"
            status = "STOPPED" if reason == "STOP_LOSS" else "CLOSED"
            conn.execute("""
                UPDATE positions SET status = ?, exit = ?, pnl = ?, closed_at = ? WHERE id = ?
            """, (status, str(price), str(realized_pnl), now, position_id))
            return True
    
    def update_position_price(self, position_id: str, current_price: float, unrealized_pnl: float):
        # Production schema doesn't have current_price column, but we can track via equity_marks
        pass
    
    def get_open_positions(self) -> List[Dict]:
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM positions WHERE status = 'OPEN'").fetchall()
            return [dict(r) for r in rows]
    
    def get_all_positions(self) -> List[Dict]:
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM positions ORDER BY opened DESC").fetchall()
            return [dict(r) for r in rows]
    
    # Ledgers
    def append_ledger(self, table: str, event: str, amount: float, balance: float, hash_val: str = ""):
        with self._conn() as conn:
            now = datetime.utcnow().isoformat() + "Z"
            conn.execute(f"""
                INSERT INTO {table} (ts, event, amount, balance, hash)
                VALUES (?, ?, ?, ?, ?)
            """, (now, event, str(amount), str(balance), hash_val))
    
    def get_latest_ledger(self, table: str) -> Optional[Dict]:
        with self._conn() as conn:
            row = conn.execute(f"SELECT * FROM {table} ORDER BY ts DESC LIMIT 1").fetchone()
            return dict(row) if row else None
    
    def sync_dual_ledger(self, trader_cash: float, system_cash: float, 
                         trader_equity: float, system_equity: float,
                         position_value: float, realized_pnl: float, drawdown_pct: float):
        """Atomically update both ledgers and meta."""
        with self._conn() as conn:
            now = datetime.utcnow().isoformat() + "Z"
            ts_now = datetime.utcnow().timestamp()
            
            # Update meta
            conn.execute("UPDATE meta SET v = ? WHERE k = 'balance'", (str(trader_cash),))
            conn.execute("UPDATE meta SET v = ? WHERE k = 'system_balance'", (str(system_cash),))
            
            # Append to ledgers
            conn.execute("""
                INSERT INTO trader_ledger (ts, event, amount, balance, hash)
                VALUES (?, 'SYNC', ?, ?, '')
            """, (now, str(realized_pnl), str(trader_cash)))
            conn.execute("""
                INSERT INTO system_ledger (ts, event, amount, balance, hash)
                VALUES (?, 'SYNC', ?, ?, '')
            """, (now, str(realized_pnl), str(system_cash)))
            
            # Equity mark
            conn.execute("""
                INSERT INTO equity_marks (ts, balance, equity, unrealized)
                VALUES (?, ?, ?, ?)
            """, (ts_now, str(trader_cash), str(trader_equity), str(position_value)))
            
            # Verify integrity
            if abs(trader_cash - system_cash) > 0.000001:
                raise ValueError(f"CRITICAL: Ledger discrepancy! Trader: {trader_cash}, System: {system_cash}")
    
    # Events
    def log_event(self, level: str, kind: str, actor: str, payload: Dict = None, request_id: str = None):
        with self._conn() as conn:
            now = datetime.utcnow().isoformat() + "Z"
            data = payload or {}
            if request_id:
                data["request_id"] = request_id
            conn.execute("""
                INSERT INTO events (ts, level, kind, actor, payload)
                VALUES (?, ?, ?, ?, ?)
            """, (now, level.upper(), kind, actor, json.dumps(data) if data else None))
    
    def get_recent_events(self, limit: int = 100) -> List[Dict]:
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM events ORDER BY ts DESC LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]
    
    # Trust
    def update_trust(self, source: str, correct: bool):
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM trust WHERE source = ?", (source,)).fetchone()
            if row:
                submitted = row["submitted"] + 1
                accepted = row["accepted"] + (1 if correct else 0)
                rejected = row["rejected"] + (0 if correct else 1)
                wins = row["wins"] + (1 if correct else 0)
                losses = row["losses"] + (0 if correct else 1)
                conn.execute("""
                    UPDATE trust SET submitted = ?, accepted = ?, rejected = ?, wins = ?, losses = ?
                    WHERE source = ?
                """, (submitted, accepted, rejected, wins, losses, source))
            else:
                conn.execute("""
                    INSERT INTO trust (source, submitted, accepted, rejected, wins, losses)
                    VALUES (?, 1, ?, ?, ?, ?)
                """, (source, 1 if correct else 0, 0 if correct else 1, 1 if correct else 0, 0 if correct else 1))
    
    def get_trust(self, source: str) -> Optional[Dict]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM trust WHERE source = ?", (source,)).fetchone()
            return dict(row) if row else None
    
    # Reports
    def save_daily_report(self, report_date: str, content_md: str):
        with self._conn() as conn:
            now = datetime.utcnow().isoformat() + "Z"
            conn.execute("""
                INSERT OR REPLACE INTO daily_reports (report_date, content_md, generated_at)
                VALUES (?, ?, ?)
            """, (report_date, content_md, now))
    
    def get_daily_report(self, report_date: str) -> Optional[str]:
        with self._conn() as conn:
            row = conn.execute("SELECT content_md FROM daily_reports WHERE report_date = ?", (report_date,)).fetchone()
            return row["content_md"] if row else None
    
    # Training
    def add_training_sample(self, trade_id: int, features: Dict, outcome: Dict):
        with self._conn() as conn:
            conn.execute("""
                INSERT INTO training_dataset (trade_id, features_json, outcome_json, needs_review)
                VALUES (?, ?, ?, 1)
            """, (trade_id, json.dumps(features), json.dumps(outcome)))

db = Database()
