"""
BackYard Unified Dashboard Server
Serves the mobile dashboard UI and provides live API endpoints for BackYard-Kai9000.
"""
import os
import json
from http.server import HTTPServer, SimpleHTTPRequestHandler
from backyard.logger import BackYardLogger
from backyard.accounting import DualLedger

logger = BackYardLogger()
ledger = DualLedger(initial_balance=100.0)

class UnifiedHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/status" or self.path == "/api/v1/status":
            self.send_json({
                "status": "online",
                "system": "BackYard-Kai9000",
                "balance": ledger.trader_ledger["cash"],
                "realized_pnl": ledger.trader_ledger["realized_pnl"],
                "total_trades": ledger.trader_ledger["total_trades"],
                "ledger_synced": True
            })
        elif self.path == "/api/logs" or self.path == "/api/v1/logs":
            logs = logger.get_recent_logs(50)
            self.send_json({"status": "ok", "logs": logs})
        elif self.path == "/" or self.path == "/dashboard":
            self.path = "/dashboard_ui/BlackBird_Mobile_Dashboard.html"
            return super().do_GET()
        else:
            # Serve static files from dashboard_ui if requested
            if self.path.startswith("/"):
                local_path = "dashboard_ui" + self.path
                if os.path.exists(local_path):
                    return super().do_GET()
            return super().do_GET()

    def send_json(self, data):
        response = json.dumps(data, ensure_ascii=False)
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(response.encode("utf-8"))

    def log_message(self, format, *args):
        return

def run_unified_server(port=8090):
    server = HTTPServer(("0.0.0.0", port), UnifiedHandler)
    logger.log("INFO", "DASHBOARD", f"Unified Dashboard running on port {port}")
    server.serve_forever()

if __name__ == "__main__":
    run_unified_server()
