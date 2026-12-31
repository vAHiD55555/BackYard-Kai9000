# BackYard-Kai9000 Configuration

## Required Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `BACKYARD_ADMIN_TOKEN` | Admin API access token (secure random) | Yes |
| `KAI_API_TOKEN` | Kai9000 MCP/REST access token | Yes |
| `MARKET_DATA_TOKEN` | Market data adapter token | Yes |
| `GEMINI_API_KEY` | Google Gemini API key for supervision | No |
| `PORT` | HTTP server port (default: 8090) | No |
| `BACKYARD_DATA_DIR` | Persistent data directory (default: ./var) | No |

## Token Generation

Generate secure tokens:
```bash
# Admin token
export BACKYARD_ADMIN_TOKEN="byt_$(openssl rand -base64 32 | tr -d '/+=' | cut -c1-43)"

# Kai token  
export KAI_API_TOKEN="byt_$(openssl rand -base64 32 | tr -d '/+=' | cut -c1-43)"

# Market data token
export MARKET_DATA_TOKEN="byt_$(openssl rand -base64 32 | tr -d '/+=' | cut -c1-43)"
```

## Token Roles & Permissions

| Token | Role | Endpoints |
|-------|------|-----------|
| `BACKYARD_ADMIN_TOKEN` | admin | `/api/*`, `/api/reports/*`, `/api/positions/close`, `/api/system/unlock` |
| `KAI_API_TOKEN` | kai | `/mcp` (MCP JSON-RPC), `/api/kai/*` (REST fallback) |
| `MARKET_DATA_TOKEN` | market | `/api/market/quotes` (POST) |
| (none) | public | `/healthz` |

## MCP Server (Kai9000)

Connect Kai to: `https://YOUR-DOMAIN/mcp` with header `Authorization: Bearer $KAI_API_TOKEN`

Available tools:
1. `get_status` - System health & balance
2. `place_order` - Place paper trade (symbol, side, qty, stop_loss)
3. `get_positions` - List open positions
4. `close_position` - Close position by ID
5. `get_ledger` - Dual-ledger state
6. `get_recent_logs` - Audit logs
7. `check_quote_freshness` - Verify quote TTL

## Market Data Adapter

Independent service must POST to `/api/market/quotes` with `MARKET_DATA_TOKEN`:

```json
[
  {"symbol": "BTCUSDT", "bid": 97000.0, "ask": 97001.0, "ts": "2026-12-31T12:00:00Z", "source": "binance"},
  {"symbol": "XAUUSD", "bid": 2650.5, "ask": 2650.7, "ts": "2026-12-31T12:00:00Z", "source": "oanda"}
]
```

Quotes expire after 45 seconds (configurable via `QUOTE_TTL_SECONDS`).

## Running

```bash
export BACKYARD_ADMIN_TOKEN=...
export KAI_API_TOKEN=...
export MARKET_DATA_TOKEN=...
export PORT=8090
python run_backyard.py
```

## Data Persistence

SQLite database at `$BACKYARD_DATA_DIR/backyard.db` contains:
- `ledger_state` - Dual-ledger balances
- `positions` - Open/closed positions
- `quotes` - Market quotes with TTL
- `trades` - Executed trade history
- `audit_log` - Full audit trail
- `daily_reports` - Markdown reports
- `training_dataset` - Closed trades for model training
