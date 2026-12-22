import asyncio
import json

async def fetch_quotes():
    from mcp.client.stdio import stdio_client, StdioServerParameters
    from mcp import ClientSession

    params = StdioServerParameters(command='npx', args=['-y', 'mcp-remote', 'https://mcp.kite.trade/mcp'])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # Check LTP tool
            for symbol_list in [["NSE:ICICIBANK", "NSE:TRENT"], ["ICICIBANK", "TRENT"]]:
                try:
                    res = await session.call_tool("get_ltp", {"instruments": symbol_list})
                    text = "".join([c.text for c in res.content if hasattr(c, "text")])
                    print(f"get_ltp result for {symbol_list}:")
                    print(text)
                except Exception as e:
                    print(f"Error calling get_ltp: {e}")

            try:
                res2 = await session.call_tool("get_quotes", {"instruments": ["NSE:ICICIBANK", "NSE:TRENT"]})
                text2 = "".join([c.text for c in res2.content if hasattr(c, "text")])
                print("\nget_quotes result:")
                print(text2)
            except Exception as e:
                print(f"Error calling get_quotes: {e}")

if __name__ == "__main__":
    asyncio.run(fetch_quotes())
