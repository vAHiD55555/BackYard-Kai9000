"""
BackYard Complete API Server - Compatible with BackYard-GPT Production
- Admin API (Bearer: BACKYARD_ADMIN_TOKEN)
- Kai MCP (Bearer: KAI_API_TOKEN) 
- Market Data Adapter (Bearer: MARKET_DATA_TOKEN)
- Public Health Check (/healthz)
"""
import json
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from backyard.core.config import config
from backyard.core.database import db
from backyard.core.auth import verify_token
from backyard.core.mcp import mcp_server

config.ensure_dirs()

class BackYardHandler(BaseHTTPRequestHandler):
    def _parse_body(self):
        content_length = int(self.headers.get("Content-Length", 0))
        if content_length:
            return json.loads(self.read(content_length).decode("utf-8"))
        return {}
    
    def send_json(self, status: int, data: dict):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.end_headers()
    
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        
        # Public health check
        if path == "/healthz":
            self.send_json(200, {"status": "healthy", "system": "BackYard-Kai9000", "db": str(config.DB_PATH)})
            return
        
        # Check auth for all other endpoints
        auth = self.headers.get("Authorization")
        role = verify_token(auth)
        
        # Admin API endpoints
        if path == "/api/status":
            if role != "admin":
                self.send_json(401, {"error": "Admin token required"})
                return
            self._admin_status()
        elif path == "/api/logs" or path == "/api/events":
            if role != "admin":
                self.send_json(401, {"error": "Admin token required"})
                return
            self._admin_logs(parsed)
        elif path == "/api/ledger":
            if role != "admin":
                self.send_json(401, {"error": "Admin token required"})
                return
            self._admin_ledger()
        elif path == "/api/positions":
            if role != "admin":
                self.send_json(401, {"error": "Admin token required"})
                return
            self._admin_positions()
        elif path.startswith("/api/reports/daily"):
            if role != "admin":
                self.send_json(401, {"error": "Admin token required"})
                return
            self._admin_reports(parsed)
        elif path == "/api/trust":
            if role != "admin":
                self.send_json(401, {"error": "Admin token required"})
                return
            self._admin_trust()
        elif path == "/api/equity":
            if role != "admin":
                self.send_json(401, {"error": "Admin token required"})
                return
            self._admin_equity()
        else:
            self.send_json(404, {"error": "Not found"})
    
    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        body = self._parse_body()
        auth = self.headers.get("Authorization")
        
        # Kai MCP endpoint
        if path == "/mcp":
            role = verify_token(auth)
            if role != "kai":
                self.send_json(401, {"error": "Kai token required"})
                return
            result = mcp_server.handle_request(body, auth)
            self.send_json(200, result)
            return
        
        # Market Data Adapter
        if path == "/api/market/quotes":
            role = verify_token(auth)
            if role != "market":
                self.send_json(401, {"error": "Market data token required"})
                return
            self._market_quotes(body)
            return
        
        # Admin POST endpoints
        if role != "admin":
            self.send_json(401, {"error": "Admin token required"})
            return
            
        if path == "/api/supervisor/check":
            self._admin_supervisor_check(body)
        elif path == "/api/advisor/consult":
            self._admin_advisor_consult(body)
        elif path == "/api/positions/close":
            self._admin_close_position(body)
        elif path == "/api/system/unlock":
            self._admin_unlock()
        elif path == "/api/orders":
            self._admin_create_order(body)
        else:
            self.send_json(404, {"error": "Not found"})
    
    # Admin endpoints
    def _admin_status(self):
        balance = db.get_balance()
        sys_balance = db.get_system_balance()
        positions = db.get_open_positions()
        trader_ledger = db.get_latest_ledger("trader_ledger")
        system_ledger = db.get_latest_ledger("system_ledger")
        
        equity = balance
        if trader_ledger:
            equity = float(trader_ledger.get("equity", balance))
        
        drawdown = 0.0
        if equity > 0:
            day_start = float(db.get_meta("day_start") or config.INITIAL_BALANCE)
            drawdown = ((day_start - equity) / day_start) * 100
        
        self.send_json(200, {
            "status": "online",
            "system": "BackYard-Kai9000",
            "mode": "paper-trading",
            "balance": balance,
            "system_balance": sys_balance,
            "equity": equity,
            "drawdown_pct": round(drawdown, 2),
            "open_positions": len(positions),
            "ledger_synced": abs(balance - sys_balance) < 0.000001
        })
    
    def _admin_logs(self, parsed):
        limit = 100
        try:
            params = parse_qs(parsed.query)
            limit = int(params.get("limit", ["100"])[0])
        except:
            pass
        events = db.get_recent_events(limit)
        self.send_json(200, {"status": "ok", "events": events})
    
    def _admin_ledger(self):
        trader = db.get_latest_ledger("trader_ledger")
        system = db.get_latest_ledger("system_ledger")
        meta_balance = db.get_balance()
        meta_sys = db.get_system_balance()
        self.send_json(200, {
            "status": "ok",
            "meta": {"balance": meta_balance, "system_balance": meta_sys},
            "trader_ledger_latest": trader,
            "system_ledger_latest": system
        })
    
    def _admin_positions(self):
        positions = db.get_all_positions()
        self.send_json(200, {"status": "ok", "positions": positions})
    
    def _admin_trust(self):
        with db._conn() as conn:
            rows = conn.execute("SELECT * FROM trust ORDER BY score DESC").fetchall()
            self.send_json(200, {"status": "ok", "trust": [dict(r) for r in rows]})
    
    def _admin_equity(self):
        with db._conn() as conn:
            rows = conn.execute("SELECT * FROM equity_marks ORDER BY ts DESC LIMIT 100").fetchall()
            self.send_json(200, {"status": "ok", "equity_marks": [dict(r) for r in rows]})
    
    def _admin_reports(self, parsed):
        params = parse_qs(parsed.query)
        date = params.get("date", [None])[0]
        if not date:
            from datetime import datetime
            date = datetime.utcnow().strftime("%Y-%m-%d")
        
        if parsed.path.endswith("/export"):
            content = db.get_daily_report(date)
            if content:
                self.send_response(200)
                self.send_header("Content-Type", "text/markdown; charset=utf-8")
                self.send_header("Content-Disposition", f'attachment; filename="report_{date}.md"')
                self.end_headers()
                self.wfile.write(content.encode("utf-8"))
            else:
                self.send_json(404, {"error": "Report not found"})
        else:
            content = self._generate_daily_report(date)
            db.save_daily_report(date, content)
            self.send_json(200, {"date": date, "report": content})
    
    def _generate_daily_report(self, date: str) -> str:
        balance = db.get_balance()
        sys_balance = db.get_system_balance()
        positions = db.get_open_positions()
        events = db.get_recent_events(200)
        
        trades_today = [e for e in events if e["event_type"] in ("ORDER_PLACED", "POSITION_CLOSED", "STOP_LOSS_HIT") and e["timestamp"].startswith(date)]
        
        md = f"""# BackYard Daily Report - {date}

## Ledger Summary
- **Trader Balance**: ${balance:.2f}
- **System Balance**: ${sys_balance:.2f}
- **Synced**: {'✅' if abs(balance - sys_balance) < 0.000001 else '❌'}
- **Open Positions**: {len(positions)}

## Open Positions
"""
        for p in positions:
            md += f"- {p['symbol']} {p['side']} {p['qty']} @ {p['entry_price']} (SL: {p['stop_loss']}, Status: {p['status']})\n"
        
        md += f"\n## Events Today ({len(trades_today)})\n"
        for e in trades_today:
            md += f"- [{e['timestamp']}] {e['event_type']}: {e['data']}\n"
        
        md += "\n---\n*Generated by BackYard-Kai9000 Guardian System*"
        return md
    
    def _admin_supervisor_check(self, body):
        self.send_json(200, {"status": "ok", "supervision": "active", "message": "Gemini supervision endpoint ready"})
    
    def _admin_advisor_consult(self, body):
        self.send_json(200, {"status": "ok", "advisor": "consulted", "message": "Cloudflare advisor endpoint ready"})
    
    def _admin_close_position(self, body):
        position_id = body.get("position_id")
        if not position_id:
            self.send_json(400, {"error": "position_id required"})
            return
        
        positions = db.get_open_positions()
        pos = next((p for p in positions if p["id"] == position_id), None)
        if not pos:
            self.send_json(404, {"error": "Position not found or not open"})
            return
        
        quote = db.get_quote(pos["symbol"])
        if not quote:
            self.send_json(400, {"error": "No quote available"})
            return
        
        price = quote["bid"] if pos["side"] == "LONG" else quote["ask"]
        entry = pos["entry_price"]
        qty = pos["qty"]
        
        if pos["side"] == "LONG":
            pnl = (price - entry) * qty
        else:
            pnl = (entry - price) * qty
        
        db.close_position(position_id, price, pnl, "CLOSED")
        
        # Update ledgers
        new_balance = db.get_balance() + pnl
        db.sync_dual_ledger(new_balance, new_balance, new_balance, new_balance, 0, pnl, 0)
        
        self.send_json(200, {"position_id": position_id, "close_price": price, "pnl": pnl, "status": "CLOSED"})
    
    def _admin_unlock(self):
        self.send_json(200, {"status": "unlocked", "message": "System unlocked by admin"})
    
    def _admin_create_order(self, body):
        # Manual order creation by admin
        self.send_json(200, {"status": "ok", "message": "Order creation endpoint ready"})
    
    # Market Data endpoint
    def _market_quotes(self, body):
        quotes = body if isinstance(body, list) else [body]
        count = 0
        for q in quotes:
            symbol = q.get("symbol")
            bid = q.get("bid")
            ask = q.get("ask")
            ts = q.get("ts")
            source = q.get("source", "adapter")
            
            if not all([symbol, bid is not None, ask is not None, ts]):
                continue
            
            db.upsert_quote(symbol, float(bid), float(ask), ts, source)
            db.log_event("INFO", "QUOTE_RECEIVED", "MARKET", {"symbol": symbol, "bid": bid, "ask": ask, "source": source})
            count += 1
        
        self.send_json(200, {"status": "ok", "received": count})

    def log_message(self, format, *args):
        return

def run_api_server(port: int = None):
    port = port or config.PORT
    server = HTTPServer((config.HOST, port), BackYardHandler)
    db.log_event("INFO", "SYSTEM_START", "API", {"port": port, "host": config.HOST})
    server.serve_forever()

if __name__ == "__main__":
    run_api_server()
