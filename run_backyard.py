"""
BackYard Master Runner & Entrypoint
Starts the Dashboard API server, initializes dual-ledger accounting ($100 base),
and boots the harness guardian sentinel.
"""
import sys
import os
from backyard.dashboard_api import run_api_server
from backyard.accounting import DualLedger
from backyard.logger import BackYardLogger

logger = BackYardLogger()

def main():
    logger.log("INFO", "MASTER", "Starting BackYard-Kai9000 Guardian & Harness System...")
    
    # Initialize $100 Dual-Ledger
    ledger = DualLedger(initial_balance=100.0)
    logger.log("INFO", "ACCOUNTING", f"Dual-ledger initialized with $100 base. Trader cash: {ledger.trader_ledger['cash']}, System cash: {ledger.system_ledger['cash']}")

    # Run Dashboard API (default port 8090 or from PORT env)
    port = int(os.environ.get("PORT", 8090))
    logger.log("INFO", "SERVER", f"Launching BackYard API server on port {port}...")
    run_api_server(port)

if __name__ == "__main__":
    main()
