# Zerodha Kite MCP API Reference

The Zerodha Kite MCP Server (`https://mcp.kite.trade/mcp` accessed via `npx -y mcp-remote https://mcp.kite.trade/mcp`) provides MCP tools to interact with Zerodha Kite trading accounts.

---

## 1. Authentication & Session Tools

### `login`
Initiates OAuth login and returns the authorization URL.
- **Input Schema**: `{}` (No arguments required)
- **Response Format**: Markdown / text containing the authorization URL:
  `https://mcp.kite.trade/authorize?session_id=<UUID>`
- **Behavior**: The session UUID is bound to the active MCP transport stream. Browser authorization must occur while the connection remains open.

### `get_profile`
Fetches authenticated user profile and account metadata.
- **Input Schema**: `{}`
- **Response Fields**:
  - `user_id` (string): Kite Client ID (e.g., `AB1234`).
  - `user_name` (string): Full account holder name.
  - `email` (string): Registered email address.
  - `broker` (string): `"ZERODHA"`
  - `exchanges` (array): Enabled exchanges (`["NSE", "BSE", "NFO", "BFO", "MCX"]`).
  - `products` (array): Permitted product types (`["CNC", "MIS", "NRML"]`).
  - `order_types` (array): Permitted order types (`["MARKET", "LIMIT", "SL", "SL-M"]`).

---

## 2. Portfolio & Account State Tools

### `get_holdings`
Retrieves live delivery holdings (CNC) from the demat/equity account.
- **Input Schema**: `{}`
- **Holding Item Fields**:
  - `tradingsymbol` (string): Instrument symbol (e.g. `"TATAPOWER"`).
  - `exchange` (string): Exchange (`"NSE"` or `"BSE"`).
  - `isin` (string): ISIN identifier.
  - `quantity` (integer): Quantity settled in Demat.
  - `t1_quantity` (integer): Quantity in T+1 settlement cycle.
  - `average_price` (float): Average acquisition cost price in ₹.
  - `last_price` (float): Real-time Last Traded Price (LTP) in ₹.
  - `close_price` (float): Previous trading session close price.
  - `pnl` (float): Total unrealized profit/loss in ₹.
  - `day_change` (float): Percentage change for current session.
  - `day_change_percentage` (float): Daily percentage movement.

### `get_positions`
Retrieves day positions and open intraday/derivative positions.
- **Input Schema**: `{}`
- **Position Item Fields**:
  - `tradingsymbol`, `exchange`, `product` (`"MIS"` / `"NRML"` / `"CNC"`).
  - `quantity`, `buy_quantity`, `sell_quantity`.
  - `buy_price`, `sell_price`, `m2m`, `unrealised`, `realised`.

---

## 3. Order Management Tools

### `place_order`
Places regular market, limit, or stop-loss orders.
- **Input Schema**:
  | Parameter | Type | Required | Description | Example |
  |---|---|---|---|---|
  | `tradingsymbol` | string | Yes | Instrument trading symbol | `"BEL"` |
  | `exchange` | string | Yes | `"NSE"` or `"BSE"` | `"NSE"` |
  | `transaction_type`| string | Yes | `"BUY"` or `"SELL"` | `"BUY"` |
  | `quantity` | integer | Yes | Quantity of shares | `50` |
  | `product` | string | Yes | `"CNC"` (Equity Delivery) or `"MIS"` (Intraday) | `"CNC"` |
  | `order_type` | string | Yes | `"MARKET"`, `"LIMIT"`, `"SL"`, `"SL-M"` | `"LIMIT"` |
  | `price` | number | Optional | Limit execution price (required if LIMIT or SL) | `405.00` |
  | `trigger_price` | number | Optional | Stop trigger price (required if SL or SL-M) | `402.00` |
  | `validity` | string | Optional | `"DAY"` or `"IOC"` (Default: `"DAY"`) | `"DAY"` |
  | `disclosed_quantity`| integer| Optional | Disclosed quantity (must be ≥ 10% of qty) | `0` |

### `get_orders`
Fetches all open, executed, and cancelled orders for the current trading day.
- **Input Schema**: `{}`

### `cancel_order`
Cancels an open order by Order ID.
- **Input Schema**:
  - `order_id` (string, required): Zerodha Order ID.
  - `variety` (string, optional): `"regular"`, `"amo"`.

---

## 4. GTT (Good Till Triggered) Trigger Tools

### `get_gtts`
Fetches all active, triggered, or disabled GTT orders.
- **Input Schema**: `{}`
- **GTT Item Fields**:
  - `id` (integer): Unique GTT trigger ID.
  - `status` (string): `"active"`, `"triggered"`, `"disabled"`, `"rejected"`.
  - `condition`: `{ "exchange": "NSE", "tradingsymbol": "BEL", "trigger_values": [380.0], "last_price": 405.35 }`
  - `orders`: Array of child orders released when trigger condition matches.

### `place_gtt_order`
Registers a new GTT single-trigger or OCO trigger order.
- **Input Schema**:
  | Parameter | Type | Required | Description | Example |
  |---|---|---|---|---|
  | `tradingsymbol` | string | Yes | Trading symbol | `"MAZDOCK"` |
  | `exchange` | string | Yes | Exchange (`"NSE"` or `"BSE"`) | `"BSE"` |
  | `last_price` | number | Yes | Current LTP (used as baseline) | `2477.0` |
  | `transaction_type` | string | Yes | `"BUY"` or `"SELL"` | `"SELL"` |
  | `product` | string | Yes | `"CNC"` or `"MIS"` | `"CNC"` |
  | `trigger_type` | string | Yes | `"single"` or `"two-leg"` (OCO) | `"single"` |
  | `trigger_value` | number | Yes | Primary price to trigger order | `2350.0` |
  | `limit_price` | number | Yes | Limit order price sent on trigger | `2340.0` |
  | `quantity` | integer | Yes | Quantity of shares | `26` |

### `cancel_gtt_order`
Cancels an active GTT order.
- **Input Schema**:
  - `trigger_id` (integer, required): GTT Trigger ID to cancel.

---

## 5. Market Quotes & LTP Tools

### `get_ltp`
Fetches latest traded prices for multiple instruments.
- **Input Schema**:
  - `instruments` (array of strings, required): Array of exchange-prefixed symbols (e.g. `["NSE:ICICIBANK", "NSE:TRENT", "BSE:MAZDOCK"]`).

### `get_quotes`
Fetches full market depth (bids/offers), OHLC, volume, and open interest.
- **Input Schema**:
  - `instruments` (array of strings, required): Array of exchange-prefixed symbols (e.g. `["NSE:ICICIBANK", "NSE:TRENT"]`).
