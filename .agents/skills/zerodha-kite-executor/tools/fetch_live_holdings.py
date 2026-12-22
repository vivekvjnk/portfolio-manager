#!/usr/bin/env python3
"""
Live Holdings & Account Synchronizer for Zerodha Kite MCP Server.
Maintains a persistent MCP connection, requests login authorization,
polls for browser authorization, and saves profile, holdings, positions,
and GTTs to workspace/.
"""

import os
import sys
import json
import asyncio

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

async def main():
    os.makedirs("workspace", exist_ok=True)
    try:
        from mcp.client.stdio import stdio_client, StdioServerParameters
        from mcp import ClientSession

        params = StdioServerParameters(command="npx", args=["-y", "mcp-remote", "https://mcp.kite.trade/mcp"])
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                # Check session status or login
                try:
                    sess_res = await session.call_tool("session", {"mode": "status"})
                    sess_text = "".join([c.text for c in sess_res.content if hasattr(c, "text")])
                    sess_json = json.loads(sess_text) if sess_text else {}
                    if sess_json.get("authenticated"):
                        print("Session is already authenticated!", flush=True)
                except Exception:
                    pass

                print("Requesting profile/holdings to verify authentication...", flush=True)

                for attempt in range(80): # Poll up to 4 minutes (240s)
                    await asyncio.sleep(3)
                    # Check if profile response is authenticated via portfolio tool or get_profile
                    try:
                        profile_res = await session.call_tool("portfolio", {"mode": "profile"})
                    except Exception:
                        profile_res = await session.call_tool("get_profile", {})
                    
                    is_err = getattr(profile_res, "isError", False)
                    prof_text = "".join([c.text for c in profile_res.content if hasattr(c, "text")])

                    # Check if profile response is authenticated
                    is_authenticated = False
                    if not is_err and "failed" not in prof_text.lower() and "please log in" not in prof_text.lower() and "error" not in prof_text.lower():
                        try:
                            parsed_prof = json.loads(prof_text)
                            if isinstance(parsed_prof, dict) and ("user_id" in parsed_prof or "user_name" in parsed_prof or "data" in parsed_prof):
                                is_authenticated = True
                        except Exception:
                            if len(prof_text) > 20 and "fail" not in prof_text.lower():
                                is_authenticated = True

                    if is_authenticated:
                        print(f"\n✅ Authorization confirmed! Synchronizing account data...", flush=True)
                        
                        # 1. Fetch Profile
                        try:
                            profile_data = json.loads(prof_text)
                            with open("workspace/live_profile.json", "w") as f:
                                json.dump(profile_data, f, indent=2)
                        except Exception:
                            with open("workspace/live_profile.raw.txt", "w") as f:
                                f.write(prof_text)

                        # 2. Fetch Holdings
                        holdings_data = []
                        try:
                            holdings_res = await session.call_tool("portfolio", {"mode": "holdings"})
                        except Exception:
                            holdings_res = await session.call_tool("get_holdings", {})
                        holdings_text = "".join([c.text for c in holdings_res.content if hasattr(c, "text")])
                        try:
                            holdings_data = json.loads(holdings_text)
                            if isinstance(holdings_data, dict) and "data" in holdings_data:
                                holdings_data = holdings_data["data"]
                            with open("workspace/live_holdings.json", "w", encoding="utf-8") as f:
                                json.dump(holdings_data, f, indent=2)
                            print(f"Saved live holdings ({len(holdings_data)} items) to workspace/live_holdings.json", flush=True)
                        except Exception:
                            with open("workspace/live_holdings.raw.txt", "w", encoding="utf-8") as f:
                                f.write(holdings_text)

                        # 3. Fetch Positions
                        try:
                            positions_res = await session.call_tool("portfolio", {"mode": "positions"})
                        except Exception:
                            positions_res = await session.call_tool("get_positions", {})
                        positions_text = "".join([c.text for c in positions_res.content if hasattr(c, "text")])
                        try:
                            pos_data = json.loads(positions_text)
                            if isinstance(pos_data, dict) and "data" in pos_data:
                                pos_data = pos_data["data"]
                            with open("workspace/live_positions.json", "w", encoding="utf-8") as f:
                                json.dump(pos_data, f, indent=2)
                        except Exception:
                            with open("workspace/live_positions.raw.txt", "w", encoding="utf-8") as f:
                                f.write(positions_text)

                        # 4. Fetch Active GTTs
                        try:
                            try:
                                gtt_res = await session.call_tool("gtt", {"mode": "list"})
                            except Exception:
                                gtt_res = await session.call_tool("get_gtts", {})
                            gtt_text = "".join([c.text for c in gtt_res.content if hasattr(c, "text")])
                            try:
                                gtt_data = json.loads(gtt_text)
                                if isinstance(gtt_data, dict) and "data" in gtt_data:
                                    gtt_data = gtt_data["data"]
                                with open("workspace/current_gtts.json", "w", encoding="utf-8") as f:
                                    json.dump(gtt_data, f, indent=2)
                            except Exception:
                                with open("workspace/current_gtts.raw.txt", "w", encoding="utf-8") as f:
                                    f.write(gtt_text)
                        except Exception as e:
                            print(f"Notice: gtt list failed: {e}", flush=True)

                        # Status update
                        with open("workspace/login_info.json", "w") as f:
                            json.dump({
                                "status": "authenticated",
                                "holdings_count": len(holdings_data) if isinstance(holdings_data, list) else 0
                            }, f, indent=2)
                        
                        print("✅ Synchronization completed successfully.", flush=True)
                        return
                
                print("\nTimed out waiting for authorization.", flush=True)
                with open("workspace/login_info.json", "w") as f:
                    json.dump({"status": "timeout"}, f, indent=2)

    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Error in sync process: {e}", flush=True)
        with open("workspace/login_info.json", "w") as f:
            json.dump({"status": "error", "error": str(e), "traceback": traceback.format_exc()}, f, indent=2)

if __name__ == "__main__":
    asyncio.run(main())
