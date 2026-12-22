#!/usr/bin/env python3
"""
Zerodha GTT Batch Executor.
Maintains persistent connection to Zerodha Kite MCP Server,
validates tick size (₹0.05) and slippage buffers, places single/OCO GTT orders,
and records execution results to workspace/gtt_placement_results.json.
"""

import os
import sys
import json
import asyncio
import argparse
from decimal import Decimal, ROUND_HALF_UP

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

def round_tick(val):
    """Rounds price to nearest valid NSE/BSE 0.05 tick size."""
    d = Decimal(str(val))
    tick = Decimal("0.05")
    return float((d / tick).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * tick)

def validate_gtt_item(item):
    """Validates and enforces tick precision and slippage buffers."""
    item["trigger_value"] = round_tick(item["trigger_value"])
    item["limit_price"] = round_tick(item["limit_price"])
    item["last_price"] = round_tick(item.get("last_price", item["trigger_value"]))
    item["quantity"] = int(item["quantity"])
    item["exchange"] = item.get("exchange", "NSE").upper()
    item["product"] = item.get("product", "CNC").upper()
    item["trigger_type"] = item.get("trigger_type", "single")

    # Slippage sanity check
    txn = item.get("transaction_type", "SELL").upper()
    item["transaction_type"] = txn
    if txn == "SELL" and item["limit_price"] > item["trigger_value"]:
        print(f"⚠️ Warning: Limit price ({item['limit_price']}) > Trigger ({item['trigger_value']}) for SELL SL. Adjusting to trigger minus buffer.")
        item["limit_price"] = round_tick(item["trigger_value"] * 0.998)
    elif txn == "BUY" and item["limit_price"] < item["trigger_value"]:
        print(f"⚠️ Warning: Limit price ({item['limit_price']}) < Trigger ({item['trigger_value']}) for BUY. Adjusting to trigger plus buffer.")
        item["limit_price"] = round_tick(item["trigger_value"] * 1.002)

    return item

async def execute_gtt_batch(gtt_list, output_file="workspace/gtt_placement_results.json"):
    os.makedirs("workspace", exist_ok=True)
    from mcp.client.stdio import stdio_client, StdioServerParameters
    from mcp import ClientSession

    params = StdioServerParameters(command="npx", args=["-y", "mcp-remote", "https://mcp.kite.trade/mcp"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            print("Checking session authorization with Kite MCP server...", flush=True)
            login_res = await session.call_tool("login", {})
            login_text = "".join([c.text for c in login_res.content if hasattr(c, "text")])
            with open("workspace/login_info.json", "w") as f:
                json.dump({"status": "pending", "mcp_text": login_text}, f, indent=2)

            is_authenticated = False
            for attempt in range(60): # Poll up to 3 minutes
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
                print("❌ Authentication failed or timed out. Please authenticate via login link.", flush=True)
                return False

            print("\n✅ Zerodha Kite Session Verified & Authenticated!", flush=True)

            # Fetch active GTTs before placement
            print("Fetching active GTTs...")
            try:
                gtts_res = await session.call_tool("get_gtts", {})
                gtts_text = "".join([c.text for c in gtts_res.content if hasattr(c, "text")])
                with open("workspace/current_gtts.json", "w") as f:
                    try:
                        json.dump(json.loads(gtts_text), f, indent=2)
                    except Exception:
                        f.write(gtts_text)
            except Exception as e:
                print(f"Notice: get_gtts failed: {e}")

            # Place GTT orders
            results = []
            print(f"\nPlacing {len(gtt_list)} GTT orders...")
            for idx, raw_item in enumerate(gtt_list):
                name = raw_item.pop("name", f"GTT-{idx+1}")
                gtt_item = validate_gtt_item(raw_item)
                
                print(f"[{idx+1}/{len(gtt_list)}] Placing {name} ({gtt_item['tradingsymbol']} | {gtt_item['transaction_type']} | Qty: {gtt_item['quantity']} | Trigger: ₹{gtt_item['trigger_value']})...", flush=True)
                res = await session.call_tool("place_gtt_order", gtt_item)
                res_text = "".join([c.text for c in res.content if hasattr(c, "text")])
                print(f" -> Response: {res_text}")

                results.append({
                    "name": name,
                    "symbol": gtt_item["tradingsymbol"],
                    "params": gtt_item,
                    "response": res_text
                })
                await asyncio.sleep(0.5)

            with open(output_file, "w") as f:
                json.dump(results, f, indent=2)

            print(f"\n✅ All GTT placement attempts completed! Results written to {output_file}")
            return True

def main():
    parser = argparse.ArgumentParser(description="Zerodha GTT Batch Executor")
    parser.add_argument("--file", help="Path to JSON file containing array of GTT order specs")
    parser.add_argument("--output", default="workspace/gtt_placement_results.json", help="Path to save output results")
    args = parser.parse_args()

    if not args.file or not os.path.exists(args.file):
        print(f"Error: Specify a valid JSON file with --file. Example format:")
        print(json.dumps([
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
                "quantity": 50
            }
        ], indent=2))
        sys.exit(1)

    with open(args.file, "r") as f:
        gtt_list = json.load(f)

    asyncio.run(execute_gtt_batch(gtt_list, args.output))

if __name__ == "__main__":
    main()
