#!/usr/bin/env python3
"""
Zerodha Kite Integration CLI Tool (Kite MCP Server Client)
Provides command-line interface for interacting with the Zerodha Kite MCP Server.
"""

import os
import sys
import json
import argparse
import asyncio
from decimal import Decimal, ROUND_HALF_UP

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SESSION_FILE = os.path.expanduser("~/.kite_session.json")

def format_decimal_price(price):
    d = Decimal(str(price))
    tick = Decimal("0.05")
    rounded = (d / tick).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * tick
    return float(rounded)

def format_decimal_qty(qty):
    d = Decimal(str(qty))
    return int(d.quantize(Decimal("1"), rounding=ROUND_HALF_UP))

async def call_mcp_tool(tool_name, tool_args=None):
    """Executes a tool call on the Zerodha Kite MCP Server via stdio proxy."""
    if tool_args is None:
        tool_args = {}
    try:
        from mcp.client.stdio import stdio_client, StdioServerParameters
        from mcp import ClientSession

        params = StdioServerParameters(command="npx", args=["-y", "mcp-remote", "https://mcp.kite.trade/mcp"])
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(tool_name, tool_args)
                output_texts = []
                for content in result.content:
                    if hasattr(content, "text"):
                        output_texts.append(content.text)
                return "\n".join(output_texts)
    except Exception as e:
        return f"Error connecting to Kite MCP server: {str(e)}"

def run_mcp_tool(tool_name, tool_args=None):
    """Synchronous wrapper for running MCP tool calls."""
    return asyncio.run(call_mcp_tool(tool_name, tool_args))

def check_auth():
    """Checks authentication status or returns fresh login URL."""
    login_output = run_mcp_tool("login", {})
    return {
        "mcp_output": login_output
    }

def get_profile():
    return run_mcp_tool("get_profile", {})

def get_holdings():
    return run_mcp_tool("get_holdings", {})

def get_positions():
    return run_mcp_tool("get_positions", {})

def get_gtts():
    return run_mcp_tool("get_gtts", {})

def get_orders():
    return run_mcp_tool("get_orders", {})

def place_order(symbol, side, quantity, price=None, order_type="MARKET", product="CNC", exchange="NSE"):
    params = {
        "tradingsymbol": symbol.upper(),
        "exchange": exchange.upper(),
        "transaction_type": side.upper(),
        "quantity": format_decimal_qty(quantity),
        "product": product.upper(),
        "order_type": order_type.upper(),
        "validity": "DAY"
    }
    if price is not None and order_type.upper() in ["LIMIT", "SL"]:
        params["price"] = format_decimal_price(price)

    return run_mcp_tool("place_order", params)

def place_gtt(symbol, last_price, trigger_price, limit_price, quantity, side="SELL", product="CNC", exchange="NSE", trigger_type="single"):
    params = {
        "tradingsymbol": symbol.upper(),
        "exchange": exchange.upper(),
        "last_price": format_decimal_price(last_price),
        "transaction_type": side.upper(),
        "product": product.upper(),
        "trigger_type": trigger_type,
        "trigger_value": format_decimal_price(trigger_price),
        "limit_price": format_decimal_price(limit_price),
        "quantity": format_decimal_qty(quantity)
    }
    return run_mcp_tool("place_gtt_order", params)

def cancel_gtt(trigger_id):
    return run_mcp_tool("cancel_gtt_order", {"trigger_id": int(trigger_id)})

def main():
    parser = argparse.ArgumentParser(description="Zerodha Kite CLI Manager (Kite MCP Client)")
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # auth
    subparsers.add_parser("auth-status", help="Check Kite MCP authentication URL")
    subparsers.add_parser("login", help="Generate login URL")
    subparsers.add_parser("profile", help="Get account profile")
    subparsers.add_parser("holdings", help="Get live delivery holdings")
    subparsers.add_parser("positions", help="Get live positions")
    subparsers.add_parser("orders", help="Get daily orders")
    subparsers.add_parser("gtts", help="Get active GTT orders")

    # place-order
    po_parser = subparsers.add_parser("place-order", help="Place regular order")
    po_parser.add_argument("--symbol", required=True, help="Trading symbol (e.g. BEL)")
    po_parser.add_argument("--side", required=True, choices=["BUY", "SELL"], help="BUY or SELL")
    po_parser.add_argument("--quantity", type=int, required=True, help="Quantity")
    po_parser.add_argument("--price", type=float, help="Limit price")
    po_parser.add_argument("--order-type", default="MARKET", choices=["MARKET", "LIMIT", "SL", "SL-M"])
    po_parser.add_argument("--product", default="CNC", choices=["CNC", "MIS", "NRML"])
    po_parser.add_argument("--exchange", default="NSE", choices=["NSE", "BSE"])

    # place-gtt
    gtt_parser = subparsers.add_parser("place-gtt", help="Place GTT trigger order")
    gtt_parser.add_argument("--symbol", required=True, help="Trading symbol")
    gtt_parser.add_argument("--last-price", type=float, required=True, help="Current LTP")
    gtt_parser.add_argument("--trigger-price", type=float, required=True, help="Trigger price")
    gtt_parser.add_argument("--limit-price", type=float, required=True, help="Limit order price")
    gtt_parser.add_argument("--quantity", type=int, required=True, help="Quantity")
    gtt_parser.add_argument("--side", default="SELL", choices=["BUY", "SELL"])
    gtt_parser.add_argument("--product", default="CNC", choices=["CNC", "MIS"])
    gtt_parser.add_argument("--exchange", default="NSE", choices=["NSE", "BSE"])

    # cancel-gtt
    cg_parser = subparsers.add_parser("cancel-gtt", help="Cancel GTT trigger order")
    cg_parser.add_argument("--trigger-id", type=int, required=True, help="Trigger ID")

    # quotes
    q_parser = subparsers.add_parser("quotes", help="Fetch quotes")
    q_parser.add_argument("instruments", nargs="+", help="Instruments (e.g. NSE:BEL)")

    args = parser.parse_args()

    if args.command == "auth-status" or args.command == "login":
        res = check_auth()
        print(json.dumps(res, indent=2))
    elif args.command == "profile":
        print(get_profile())
    elif args.command == "holdings":
        print(get_holdings())
    elif args.command == "positions":
        print(get_positions())
    elif args.command == "orders":
        print(get_orders())
    elif args.command == "gtts":
        print(get_gtts())
    elif args.command == "place-order":
        print(place_order(args.symbol, args.side, args.quantity, args.price, args.order_type, args.product, args.exchange))
    elif args.command == "place-gtt":
        print(place_gtt(args.symbol, args.last_price, args.trigger_price, args.limit_price, args.quantity, args.side, args.product, args.exchange))
    elif args.command == "cancel-gtt":
        print(cancel_gtt(args.trigger_id))
    elif args.command == "quotes":
        print(run_mcp_tool("get_quotes", {"instruments": args.instruments}))
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
