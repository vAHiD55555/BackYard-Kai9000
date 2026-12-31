#!/usr/bin/env python3
"""
BackYard-Kai9000 Master Runner & Entrypoint
Starts the complete Guardian & Harness System with:
- Dual-Ledger Accounting ($100 base) - Production Schema
- SQLite Persistence (backyard.sqlite3)
- Bearer Token Auth (Admin, Kai, Market)
- MCP Server for Kai9000
- Market Data Adapter Endpoint
- Admin API & Reporting
"""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backyard.core.config import config
from backyard.core.database import db
from backyard.dashboard_api import run_api_server
from backyard.accounting import DualLedger
from backyard.logger import BackYardLogger

logger = BackYardLogger()

def main():
    logger.log("INFO", "SYSTEM_START", "MASTER", "Starting BackYard-Kai9000 Guardian & Harness System...")
    
    # Validate configuration
    if not config.validate():
        logger.log("ERROR", "CONFIG", "MASTER", "Required environment variables missing. Set BACKYARD_ADMIN_TOKEN, KAI_API_TOKEN, MARKET_DATA_TOKEN")
        print("\nRequired environment variables:")
        print("  export BACKYARD_ADMIN_TOKEN='your-admin-token'")
        print("  export KAI_API_TOKEN='your-kai-token'")
        print("  export MARKET_DATA_TOKEN='your-market-token'")
        print("  export GEMINI_API_KEY='your-gemini-key'  # optional")
        print("  export PORT=8090                         # optional")
        print("  export BACKYARD_DATA_DIR=/path/to/data   # optional")
        sys.exit(1)
    
    # Initialize $100 Dual-Ledger
    ledger = DualLedger(initial_balance=config.INITIAL_BALANCE)
    balance = db.get_balance()
    sys_balance = db.get_system_balance()
    logger.log("INFO", "ACCOUNTING", "MASTER", f"Dual-ledger initialized with ${config.INITIAL_BALANCE} base. Trader: {balance}, System: {sys_balance}")
    
    # Verify integrity on startup
    try:
        ledger.verify_integrity()
        logger.log("INFO", "ACCOUNTING", "MASTER", "Ledger integrity verified: SYNCED")
    except ValueError as e:
        logger.log("CRITICAL", "ACCOUNTING", "MASTER", str(e))
        sys.exit(1)
    
    # Run Dashboard API
    logger.log("INFO", "SERVER", "MASTER", f"Launching BackYard API server on {config.HOST}:{config.PORT}...")
    logger.log("INFO", "SERVER", "MASTER", "Endpoints: /healthz (public), /api/* (admin), /mcp (kai), /api/market/quotes (market)")
    run_api_server(config.PORT)

if __name__ == "__main__":
    main()
