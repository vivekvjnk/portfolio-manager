import os
import sys
import json
import asyncio

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

BUY_GTTS_TO_PLACE = [
    {
        "name": "ICICIBANK Dip Buy GTT",
        "tradingsymbol": "ICICIBANK",
        "exchange": "NSE",
        "last_price": 1388.40,
        "transaction_type": "BUY",
        "product": "CNC",
        "trigger_type": "single",
        "trigger_value": 1350.0,
        "limit_price": 1352.0,
        "quantity": 15
    },
    {
        "name": "TRENT Dip Buy GTT",
        "tradingsymbol": "TRENT",
        "exchange": "NSE",
        "last_price": 4393.45,
        "transaction_type": "BUY",
        "product": "CNC",
        "trigger_type": "single",
        "trigger_value": 4220.0,
        "limit_price": 4225.0,
        "quantity": 5
    }
]

async def run_buy_gtt_execution():
    from mcp.client.stdio import stdio_client, StdioServerParameters
    from mcp import ClientSession

    params = StdioServerParameters(command='npx', args=['-y', 'mcp-remote', 'https://mcp.kite.trade/mcp'])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            print("Requesting login URL / Checking auth from Zerodha Kite MCP Server...", flush=True)
            login_res = await session.call_tool("login", {})
            login_text = "".join([c.text for c in login_res.content if hasattr(c, "text")])
            with open("workspace/login_info.json", "w") as f:
                json.dump({"status": "pending", "mcp_text": login_text}, f, indent=2)
            print("Login info written. Polling for browser authorization...", flush=True)

            is_authenticated = False
            for attempt in range(100): # Poll up to 5 minutes (300s)
                await asyncio.sleep(3)
                prof_res = await session.call_tool("get_profile", {})
                is_err = getattr(prof_res, "isError", False)
                prof_text = "".join([c.text for c in prof_res.content if hasattr(c, "text")])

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
                print("Timed out waiting for authorization.", flush=True)
                return

            print("\n✅ Zerodha Kite Session Verified & Authenticated!", flush=True)
            
            # Place BUY GTT orders
            print("\nPlacing BUY GTT orders...", flush=True)
            results = []
            for gtt in BUY_GTTS_TO_PLACE:
                name = gtt.pop("name")
                print(f"Placing GTT: {name} ({gtt['tradingsymbol']} Qty: {gtt['quantity']} Trigger: ₹{gtt['trigger_value']})...", flush=True)
                res = await session.call_tool("place_gtt_order", gtt)
                res_text = "".join([c.text for c in res.content if hasattr(c, "text")])
                print(f"Response: {res_text}", flush=True)
                results.append({
                    "name": name,
                    "symbol": gtt["tradingsymbol"],
                    "params": gtt,
                    "response": res_text
                })
                await asyncio.sleep(0.5)

            with open("workspace/buy_gtt_results.json", "w") as f:
                json.dump(results, f, indent=2)
            print("\n✅ All BUY GTT placement attempts completed! Saved to workspace/buy_gtt_results.json", flush=True)

if __name__ == "__main__":
    asyncio.run(run_buy_gtt_execution())
