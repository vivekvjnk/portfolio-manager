import asyncio
import json

async def check_gtts():
    from mcp.client.stdio import stdio_client, StdioServerParameters
    from mcp import ClientSession

    params = StdioServerParameters(command='npx', args=['-y', 'mcp-remote', 'https://mcp.kite.trade/mcp'])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools_list = await session.list_tools()
            tool_names = [t.name for t in tools_list.tools]
            print(f"Available MCP tools: {tool_names}")
            
            # Check if get_gtts or similar exists
            for candidate in ["get_gtts", "get_orders", "get_triggers", "get_gtt"]:
                if candidate in tool_names:
                    res = await session.call_tool(candidate, {})
                    text = "".join([c.text for c in res.content if hasattr(c, "text")])
                    print(f"\n--- {candidate} result ---")
                    print(text)

if __name__ == "__main__":
    asyncio.run(check_gtts())
