import asyncio
import json

async def inspect_and_place():
    from mcp.client.stdio import stdio_client, StdioServerParameters
    from mcp import ClientSession

    params = StdioServerParameters(command='npx', args=['-y', 'mcp-remote', 'https://mcp.kite.trade/mcp'])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            for t in tools.tools:
                if t.name in ["place_gtt_order", "place_order"]:
                    print(f"Tool: {t.name}")
                    print(json.dumps(t.input_schema, indent=2))

if __name__ == "__main__":
    asyncio.run(inspect_and_place())
