"""
BackYard Lightweight JSON API & Dashboard Streamer
Allows remote servers to fetch live events and metrics without external dependencies.
"""
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from backyard.logger import BackYardLogger

logger = BackYardLogger()

class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/logs":
            logs = logger.get_recent_logs(50)
            response = json.dumps({"status": "ok", "logs": logs}, ensure_ascii=False)
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(response.encode("utf-8"))
        elif self.path == "/api/status":
            status = {"status": "online", "system": "BackYard-Kai9000", "mode": "harness-active"}
            response = json.dumps(status, ensure_ascii=False)
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(response.encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        # Silence default stderr logging to keep stdout clean
        return

def run_api_server(port=8090):
    server = HTTPServer(("0.0.0.0", port), DashboardHandler)
    logger.log("INFO", "API", f"Dashboard API started on port {port}")
    server.serve_forever()

if __name__ == "__main__":
    run_api_server()
