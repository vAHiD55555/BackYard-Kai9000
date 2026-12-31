"""
BackYard MCP (Model Context Protocol) Server for Kai9000
Compatible with BackYard-GPT Production Schema
"""
import json
import uuid
from typing import Dict, Any, List, Optional
from backyard.core.database import db
from backyard.core.config import config
from backyard.core.auth import verify_token

class MCPServer:
    def __init__(self):
        self.tools = {
            "get_status": self.get_status,
            "place_order": self.place_order,
            "get_positions": self.get_positions,
            "close_position": self.close_position,
            "get_ledger": self.get_ledger,
            "get_recent_events": self.get_recent_events,
            "check_quote_freshness": self.check_quote_freshness,
        }
    
    def handle_request(self, request: Dict, auth_header: str = None) -> Dict:
        """Handle MCP JSON-RPC request."""
        role = verify_token(auth_header)
        if role != "kai":
            return {"jsonrpc": "2.0", "error": {"code": -32600, "message": "Unauthorized: Kai role required"}, "id": request.get("id")}
        
        method = request.get("method")
        params = request.get("params", {})
        req_id = request.get("id")
        
        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "result": {
                    "tools": [
                        {"name": name, "description": func.__doc__ or "", "inputSchema": {"type": "object", "properties": {}}}
                        for name, func in self.tools.items()
                    ]
                },
                "id": req_id
            }
        
        if method == "tools/call":
            tool_name = params.get("name")
            tool_params = params.get("arguments", {})
            if tool_name not in self.tools:
                return {"jsonrpc": "2.0", "error": {"code": -32601, "message": f"Tool '{tool_name}' not found"}, "id": req_id}
            
            try:
                result = self.tools[tool_name](**tool_params)
                return {"jsonrpc": "2.0", "result": {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]}, "id": req_id}
            except Exception as e:
                return {"jsonrpc": "2.0", "error": {"code": -32603, "message": str(e)}, "id": req_id}
        
        return {"jsonrpc": "2.0", "error": {"code": -32601, "message": f"Method '{method}' not found"}, "id": req_id}
    
    # Tool implementations
    def get_status(self) -> Dict:
        """Get system health and mode."""
        balance = db.get_balance()
        sys_balance = db.get_system_balance()
        positions = db.get_open_positions()
        return {
            "status": "online",
            "system": "BackYard-Kai9000",
            "mode": "paper-trading",
            "balance": balance,
            "system_balance": sys_balance,
            "open_positions": len(positions),
            "ledger_synced": abs(balance - sys_balance) < 0.000001
        }
    
    def place_order(self, symbol: str, side: str, qty: float, stop_loss: float, 
                    source: str = None, client_order_id: str = None) -> Dict:
        """Place a paper trade order (LONG/SHORT). Requires fresh quote."""
        if side not in ("LONG", "SHORT"):
            raise ValueError("side must be LONG or SHORT")
        
        # Verify fresh quote exists
        if not db.is_quote_fresh(symbol):
            raise ValueError(f"No fresh quote for {symbol} (TTL: {config.QUOTE_TTL_SECONDS}s)")
        
        quote = db.get_quote(symbol)
        if not quote:
            raise ValueError(f"No quote found for {symbol}")
        
        entry_price = quote["ask"] if side == "LONG" else quote["bid"]
        
        cid = client_order_id or f"kai_{uuid.uuid4().hex[:12]}"
        
        # Create order
        order_id = db.create_order(cid, symbol, side, qty, stop_loss, entry_price, source)
        
        # Open position
        pos_id = db.open_position(order_id, symbol, side, qty, entry_price, stop_loss)
        
        db.log_event("INFO", "ORDER_PLACED", "MCP_KAI", {
            "position_id": pos_id, "order_id": order_id, "client_order_id": cid,
            "symbol": symbol, "side": side, "qty": qty,
            "entry_price": entry_price, "stop_loss": stop_loss
        })
        
        return {"position_id": pos_id, "order_id": order_id, "client_order_id": cid, "entry_price": entry_price, "status": "OPEN"}
    
    def get_positions(self) -> List[Dict]:
        """Get all open positions."""
        return db.get_open_positions()
    
    def close_position(self, position_id: int) -> Dict:
        """Close a position at current market price."""
        positions = db.get_open_positions()
        pos = next((p for p in positions if p["id"] == position_id), None)
        if not pos:
            raise ValueError(f"Position {position_id} not found or not open")
        
        quote = db.get_quote(pos["symbol"])
        if not quote:
            raise ValueError(f"No quote for {pos['symbol']}")
        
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
        
        db.log_event("INFO", "POSITION_CLOSED", "MCP_KAI", {"position_id": position_id, "price": price, "pnl": pnl})
        
        return {"position_id": position_id, "close_price": price, "pnl": pnl, "status": "CLOSED"}
    
    def get_ledger(self) -> Dict:
        """Get dual-ledger state."""
        trader = db.get_latest_ledger("trader_ledger")
        system = db.get_latest_ledger("system_ledger")
        return {
            "meta": {"balance": db.get_balance(), "system_balance": db.get_system_balance()},
            "trader_latest": trader,
            "system_latest": system
        }
    
    def get_recent_events(self, limit: int = 50) -> List[Dict]:
        """Get recent audit events."""
        return db.get_recent_events(limit)
    
    def check_quote_freshness(self, symbol: str) -> Dict:
        """Check if quote is fresh for a symbol."""
        quote = db.get_quote(symbol)
        if not quote:
            return {"symbol": symbol, "fresh": False, "reason": "No quote found"}
        
        fresh = db.is_quote_fresh(symbol)
        return {
            "symbol": symbol,
            "fresh": fresh,
            "quote_ts": quote["ts"],
            "bid": quote["bid"],
            "ask": quote["ask"]
        }

mcp_server = MCPServer()
