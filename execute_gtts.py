import os
import sys
import json
import asyncio

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

GTT_ORDERS_TO_PLACE = [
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
        "name": "MAZDOCK Stop Loss",
        "tradingsymbol": "MAZDOCK",
        "exchange": "BSE",
        "last_price": 2477.0,
        "transaction_type": "SELL",
        "product": "CNC",
        "trigger_type": "single",
        "trigger_value": 2350.0,
        "limit_price": 2340.0,
        "quantity": 26
    },
    {
        "name": "PFC Stop Loss",
        "tradingsymbol": "PFC",
        "exchange": "BSE",
        "last_price": 355.85,
        "transaction_type": "SELL",
        "product": "CNC",
        "trigger_type": "single",
        "trigger_value": 330.0,
        "limit_price": 328.0,
        "quantity": 50
    },
    {
        "name": "HDFCLIFE Stop Loss",
        "tradingsymbol": "HDFCLIFE",
        "exchange": "NSE",
        "last_price": 546.4,
        "transaction_type": "SELL",
        "product": "CNC",
        "trigger_type": "single",
        "trigger_value": 510.0,
        "limit_price": 508.0,
        "quantity": 8
    },
    {
        "name": "KFINTECH Stop Loss",
        "tradingsymbol": "KFINTECH",
        "exchange": "BSE",
        "last_price": 930.0,
        "transaction_type": "SELL",
        "product": "CNC",
        "trigger_type": "single",
        "trigger_value": 880.0,
        "limit_price": 875.0,
        "quantity": 9
    },
    {
        "name": "JIOFIN Stop Loss",
        "tradingsymbol": "JIOFIN",
        "exchange": "BSE",
        "last_price": 239.85,
        "transaction_type": "SELL",
        "product": "CNC",
        "trigger_type": "single",
        "trigger_value": 220.0,
        "limit_price": 218.0,
        "quantity": 30
    },
    {
        "name": "RVNL Bounce Target Exit",
        "tradingsymbol": "RVNL",
        "exchange": "NSE",
        "last_price": 212.49,
        "transaction_type": "SELL",
        "product": "CNC",
        "trigger_type": "single",
        "trigger_value": 225.0,
        "limit_price": 224.0,
        "quantity": 135
    },
    {
        "name": "RECLTD Bounce Target Exit",
        "tradingsymbol": "RECLTD",
        "exchange": "BSE",
        "last_price": 319.5,
        "transaction_type": "SELL",
        "product": "CNC",
        "trigger_type": "single",
        "trigger_value": 335.0,
        "limit_price": 334.0,
        "quantity": 50
    },
    {
        "name": "TATASTEEL Partial Trim Target",
        "tradingsymbol": "TATASTEEL",
        "exchange": "BSE",
        "last_price": 189.0,
        "transaction_type": "SELL",
        "product": "CNC",
        "trigger_type": "single",
        "trigger_value": 198.0,
        "limit_price": 197.5,
        "quantity": 130
    }
]

async def run_gtt_execution():
    from mcp.client.stdio import stdio_client, StdioServerParameters
    from mcp import ClientSession

    params = StdioServerParameters(command='npx', args=['-y', 'mcp-remote', 'https://mcp.kite.trade/mcp'])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # Check auth / profile or poll for authorization
            print("Requesting login URL / Checking auth from Zerodha Kite MCP Server...", flush=True)
            login_res = await session.call_tool("login", {})
            login_text = "".join([c.text for c in login_res.content if hasattr(c, "text")])
            with open("workspace/login_info.json", "w") as f:
                json.dump({"status": "pending", "mcp_text": login_text}, f, indent=2)
            print("Login info written. Polling for browser authorization...", flush=True)

            is_authenticated = False
            for attempt in range(60): # Poll up to 3 minutes
                await asyncio.sleep(3)
                prof_res = await session.call_tool("get_profile", {})
                is_err = getattr(prof_res, "isError", False)
                prof_text = "".join([c.text for c in prof_res.content if hasattr(c, "text")])
                print(f"[Attempt {attempt+1}] Profile response: {prof_text[:100]}", flush=True)

                if not is_err and "fail" not in prof_text.lower() and "please log in" not in prof_text.lower() and "error" not in prof_text.lower():
                    try:
                        parsed = json.loads(prof_text)
                        if isinstance(parsed, dict) and ("user_id" in parsed or "user_name" in parsed):
                            is_authenticated = True
                            break
                    except Exception:
                        if len(prof_text) > 20:
                            is_authenticated = True
                            break

            if not is_authenticated:
                print("Timed out or not authenticated.")
                return

            print("\n✅ Zerodha Kite Session Verified & Authenticated!", flush=True)
            
            # 1. Check existing GTTs
            print("\n1. Fetching current active GTTs...")
            gtts_res = await session.call_tool("get_gtts", {})
            gtts_text = "".join([c.text for c in gtts_res.content if hasattr(c, "text")])
            try:
                gtts_data = json.loads(gtts_text)
                with open("workspace/current_gtts.json", "w") as f:
                    json.dump(gtts_data, f, indent=2)
                print(f"Current active GTTs found: {len(gtts_data) if isinstance(gtts_data, list) else gtts_text}")
            except Exception:
                with open("workspace/current_gtts.raw.txt", "w") as f:
                    f.write(gtts_text)
                print(f"Current GTTs raw response: {gtts_text}")

            # 2. Place new GTT orders
            print("\n2. Placing reframed GTT orders...")
            results = []
            for gtt in GTT_ORDERS_TO_PLACE:
                name = gtt.pop("name")
                print(f"\nPlacing GTT: {name} ({gtt['tradingsymbol']} Qty: {gtt['quantity']} Trigger: ₹{gtt['trigger_value']})...")
                res = await session.call_tool("place_gtt_order", gtt)
                res_text = "".join([c.text for c in res.content if hasattr(c, "text")])
                print(f"Response: {res_text}")
                results.append({
                    "name": name,
                    "symbol": gtt["tradingsymbol"],
                    "params": gtt,
                    "response": res_text
                })
                await asyncio.sleep(0.5)

            with open("workspace/gtt_placement_results.json", "w") as f:
                json.dump(results, f, indent=2)
            print("\n✅ All GTT placement attempts completed! Saved to workspace/gtt_placement_results.json")

if __name__ == "__main__":
    asyncio.run(run_gtt_execution())
