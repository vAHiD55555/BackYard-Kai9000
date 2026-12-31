# BackYard Reporting & Training Protocol

## Evidence-First Principle
**Every claim, decision, and outcome must be backed by verifiable evidence from the audit trail, quotes database, or ledger state.**

## Daily Report Generation

### Automatic (UTC Rollover)
- Runs at 00:00 UTC if process is running
- Generates Markdown report in `daily_reports` table
- Includes: ledger summary, open positions, trades, supervision status

### Manual (API)
```
GET /api/reports/daily?date=YYYY-MM-DD     # Generate & return JSON
GET /api/reports/daily/export?date=...     # Download Markdown file
```

### Report Structure
1. **Ledger Summary** - Dual-ledger balances, PnL, trade count, sync status
2. **Open Positions** - Symbol, side, qty, entry, stop-loss, current quote age
3. **Trades Today** - From audit log (ORDER_PLACED, POSITION_CLOSED events)
4. **Supervision Events** - Gemini checks, advisor consultations
5. **System Health** - Quote freshness, API uptime, integrity checks

## Training Dataset Creation

### Source
Closed paper trades with full context:
- Entry/exit prices, qty, side, PnL
- Quote data at entry and exit
- Stop-loss distance, hold duration
- Market conditions (volatility, spread)
- Supervision/advisor signals at time of trade

### Schema (`training_dataset` table)
```sql
trade_id INTEGER REFERENCES trades(id)
features_json TEXT  -- All market/position features at entry
outcome_json TEXT   -- Result: PnL, hold_time, exit_reason
needs_review BOOLEAN DEFAULT 1
created_at TEXT
```

### Export for Training
```
GET /api/training/dataset          # JSON list of candidates
GET /api/training/dataset/export   # Download JSONL for fine-tuning
```

### Review Workflow
1. Human/AI reviews each candidate
2. Labels: `good_entry`, `bad_entry`, `good_exit`, `bad_exit`, `risk_violation`
3. Approved examples moved to training corpus
4. Rejected examples archived with reason

## Model Evaluation Protocol

### Rotation Schedule
- **Weekly**: Retrain/fine-tune on approved dataset
- **Daily**: Evaluate current model on holdout set
- **Per-trade**: Log prediction vs actual for online learning

### Metrics Tracked
- Win rate by symbol/side
- Avg PnL per trade
- Max drawdown adherence
- Stop-loss hit rate vs take-profit
- Quote freshness compliance
- Supervision alignment score

### Evidence Requirements for Model Updates
- Minimum 50 closed trades in dataset
- Statistical significance (p < 0.05) on key metrics
- No increase in max drawdown violations
- Human sign-off on evaluation report

## Supervision Integration (Gemini)

### Continuous Checks
- Pre-trade: Validate setup, risk, quote freshness
- In-trade: Monitor stop-loss proximity, quote staleness
- Post-trade: Grade entry/exit quality

### Supervision API
```
POST /api/supervisor/check
{ "symbol": "BTCUSDT", "proposed_order": {...}, "current_quote": {...} }
Response: { "approved": bool, "reason": "...", "adjustments": {...} }
```

### Stale Supervision Blocking
If Gemini supervision unavailable > 5 minutes → **block new entries** until restored.

## Advisor Integration (Cloudflare)

### On-Demand Only
- Invoked by authorized human via `/api/advisor/consult`
- Cannot execute orders
- Provides second opinion on strategy, risk, market structure

## Audit Trail Requirements
Every system action must log:
- Timestamp (UTC ISO8601)
- Component (MCP_KAI, MARKET, ACCOUNTING, SUPERVISOR, ADVISOR, ADMIN)
- Event type
- Structured data (JSON)
- Request ID for correlation

## Compliance Checklist
- [ ] All trades have fresh quotes at entry
- [ ] All positions have stop-loss
- [ ] Daily drawdown never exceeds 4%
- [ ] Dual-ledger always synced
- [ ] Reports generated daily
- [ ] Training data exported weekly
- [ ] Supervision logs complete
- [ ] Advisor consultations logged
