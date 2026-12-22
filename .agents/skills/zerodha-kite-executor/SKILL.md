---
name: zerodha-kite-executor
description: >
  Manages Zerodha Kite brokerage operations via the Zerodha Kite remote MCP server, including OAuth session synchronization,
  real-time delivery holdings and positions extraction, market quote retrieval, regular order execution, and automated single/batch
  GTT (Good Till Triggered) downside stop-loss and entry triggers. Use when authenticating Zerodha, inspecting account holdings/orders,
  or placing trade/GTT orders.
---

# Zerodha Kite Executor

## Overview
The **Zerodha Kite Executor** ECP packages the Zerodha Kite remote MCP Server (`https://mcp.kite.trade/mcp`) into a resilient, production-ready brokerage automation capability. It solves the MCP transport subprocess isolation trap using persistent background synchronization, enforces mandatory exchange ₹0.05 tick precision, validates slippage buffers on GTT stop-loss triggers, and synchronizes real-time equity holdings directly into portfolio management workflows.

```text
Zerodha Kite Remote MCP (https://mcp.kite.trade/mcp via mcp-remote)
       │
       ├── fetch_live_holdings.py  ──> Persistent OAuth sync & state dump
       ├── gtt_batch_executor.py   ──> Validated batch GTT orders (SL & Dip-Buys)
       ├── quote_fetcher.py        ──> Real-time LTP and full market depth
       └── kite_cli.py             ──> Unified CLI for inspection and order routing
```

## When to use this skill
- When authenticating with Zerodha Kite to access live account data.
- When inspecting real-time delivery holdings, day positions, orders, or active GTT triggers.
- When placing downside stop-loss GTT orders or dip-buy entry triggers.
- When placing regular market or limit buy/sell orders.
- When fetching live market quotes or LTP for portfolio symbols.

Do **NOT** use this skill for:
- Trend structure analysis or market regime filtering (use `technical-regime-analyzer`).
- Stock screening and momentum candidate selection (use `stock-picker-momentum`).
- Rebalancing calculations and sector exposure caps (use `portfolio-rebalancer`).

## Inputs / Prerequisites
- Active internet connectivity with Node.js `npx` installed (`npx -y mcp-remote https://mcp.kite.trade/mcp`).
- Python 3.10+ with `mcp` SDK installed (`pip install mcp`).
- Active Zerodha trading account credentials for OAuth browser authorization.

---

## 🔑 Critical Architectural Discovery: Persistent MCP Session Lifecycle

The remote MCP server operates over Server-Sent Events (SSE). Each independent process spawns a fresh session UUID on `mcp.kite.trade`.

* **The Subprocess Pitfall**: Spawning short-lived subprocesses (e.g. running `login` in process 1, then exiting and calling `get_holdings` in process 2) results in session isolation where process 2 is unauthenticated.
* **The Persistent Solution**: All authentication-dependent operations must run inside a **persistent Python process** that calls `login`, polls `get_profile` every 3 seconds while keeping the SSE transport alive, and performs data retrieval or batch execution once authorization completes.

For detailed architecture, see [references/session-lifecycle-guide.md](references/session-lifecycle-guide.md).

---

## Workflow

### Step 1 — Morning Authentication & Live State Synchronization

1. **Launch Persistent Sync Process in Background**:
   ```bash
   python3 .agents/skills/zerodha-kite-executor/tools/fetch_live_holdings.py > workspace/auth.log 2>&1 &
   sleep 4
   ```

2. **Present Authorization URL to User**:
   Inspect `workspace/login_info.json` to extract the session-bound OAuth URL and present it to the user with the mandatory AI disclaimer:
   
   > ⚠️ **WARNING: AI systems are non-deterministic. All automated order routing and holdings inspection occur at your own risk.**
   > 
   > Please authorize access via: `<AUTHORIZE_URL_FROM_LOGIN_INFO>`

3. **Verify Synchronization**:
   Once the user approves the prompt in their browser, the background worker automatically updates:
   - `workspace/live_profile.json` — Account info & broker status.
   - `workspace/live_holdings.json` — Live delivery holdings.
   - `workspace/live_positions.json` — Intraday & derivative positions.
   - `workspace/current_gtts.json` — Active GTT orders.
   - `workspace/login_info.json` — Status changed to `"authenticated"`.

---

### Step 2 — Real-Time Quotes & LTP Inspection

Fetch live quotes and market depth before placing orders:
```bash
python3 .agents/skills/zerodha-kite-executor/tools/quote_fetcher.py NSE:BEL NSE:MAZDOCK NSE:ICICIBANK
```
For LTP only:
```bash
python3 .agents/skills/zerodha-kite-executor/tools/quote_fetcher.py NSE:BEL NSE:MAZDOCK --ltp-only
```

---

### Step 3 — Batch GTT Downside SL & Entry Placement

Define trade targets and stop-losses in a JSON definition file (e.g., `workspace/gtt_queue.json`), adhering to [references/gtt-order-specs.md](references/gtt-order-specs.md):

```json
[
  {
    "name": "BEL Stop Loss",
    "tradingsymbol": "BEL",
    "exchange": "NSE",
    "last_price": 405.35,
    "transaction_type": "SELL",
    "product": "CNC",
    "trigger_type": "single",
    "trigger_value": 380.0,
    "limit_price": 378.0,
    "quantity": 130
  },
  {
    "name": "ICICIBANK Dip Buy",
    "tradingsymbol": "ICICIBANK",
    "exchange": "NSE",
    "last_price": 1388.40,
    "transaction_type": "BUY",
    "product": "CNC",
    "trigger_type": "single",
    "trigger_value": 1350.0,
    "limit_price": 1352.0,
    "quantity": 15
  }
]
```

Execute batch placement with automated tick size verification:
```bash
python3 .agents/skills/zerodha-kite-executor/tools/gtt_batch_executor.py --file workspace/gtt_queue.json
```
Results and trigger IDs are logged to `workspace/gtt_placement_results.json`.

---

### Step 4 — Direct Order Execution (CLI)

For single ad-hoc regular or GTT orders:

- **Place Regular Limit Order**:
  ```bash
  python3 .agents/skills/zerodha-kite-executor/tools/kite_cli.py place-order --symbol BEL --side BUY --quantity 50 --price 402.50 --order-type LIMIT
  ```

- **Place Single GTT Stop-Loss Order**:
  ```bash
  python3 .agents/skills/zerodha-kite-executor/tools/kite_cli.py place-gtt --symbol MAZDOCK --last-price 2477.0 --trigger-price 2350.0 --limit-price 2340.0 --quantity 26 --side SELL --exchange BSE
  ```

- **Cancel Existing GTT Order**:
  ```bash
  python3 .agents/skills/zerodha-kite-executor/tools/kite_cli.py cancel-gtt --trigger-id <TRIGGER_ID>
  ```

---

## Verification & Health Checklist
Confirm every operation adheres to the following criteria:
- [ ] Active MCP connection verified via `workspace/live_profile.json`.
- [ ] Holdings data refreshed and available at `workspace/live_holdings.json`.
- [ ] Prices strictly rounded to ₹0.05 tick size.
- [ ] For SELL SL GTTs, limit price is $0.1\%-0.2\%$ below trigger price to ensure fills.
- [ ] For BUY entry GTTs, limit price is slightly above trigger price to capture breakouts.
- [ ] Output trigger IDs saved in `workspace/gtt_placement_results.json`.

---

## References
- [references/kite-mcp-api-reference.md](references/kite-mcp-api-reference.md) — Full MCP tool schema, parameter constraints, and API methods.
- [references/gtt-order-specs.md](references/gtt-order-specs.md) — GTT order specifications, slippage buffer rules, and precision calculations.
- [references/session-lifecycle-guide.md](references/session-lifecycle-guide.md) — Remote MCP SSE transport architecture and persistent polling guide.
