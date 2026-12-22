#!/usr/bin/env python3
"""
Live Quote & LTP Fetcher for Zerodha Kite MCP Server.
Fetches real-time price quotes and LTP for specified instruments.
"""

import sys
import json
import asyncio
import argparse

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

async def fetch_prices(instruments, ltp_only=False):
    from mcp.client.stdio import stdio_client, StdioServerParameters
    from mcp import ClientSession

    params = StdioServerParameters(command="npx", args=["-y", "mcp-remote", "https://mcp.kite.trade/mcp"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            tool_name = "get_ltp" if ltp_only else "get_quotes"
            res = await session.call_tool(tool_name, {"instruments": instruments})
            text = "".join([c.text for c in res.content if hasattr(c, "text")])
            try:
                parsed = json.loads(text)
                print(json.dumps(parsed, indent=2))
            except Exception:
                print(text)

def main():
    parser = argparse.ArgumentParser(description="Zerodha Quote & LTP Fetcher")
    parser.add_argument("instruments", nargs="+", help="Instrument list with exchange prefix (e.g. NSE:ICICIBANK BSE:MAZDOCK)")
    parser.add_argument("--ltp-only", action="store_true", help="Fetch only LTP instead of full quotes")
    args = parser.parse_args()

    asyncio.run(fetch_prices(args.instruments, args.ltp_only))

if __name__ == "__main__":
    main()
