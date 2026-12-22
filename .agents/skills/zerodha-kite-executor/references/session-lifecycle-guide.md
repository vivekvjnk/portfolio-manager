# Zerodha MCP Session Lifecycle & Transport Guide

## 1. The Remote MCP Transport Mechanism
Zerodha Kite MCP is hosted as a remote SSE/HTTP service at `https://mcp.kite.trade/mcp` and proxied locally via:
```bash
npx -y mcp-remote https://mcp.kite.trade/mcp
```

When `mcp-remote` initializes, it negotiates an HTTP Server-Sent Events (SSE) session with a server-assigned UUID.

---

## 2. The Subprocess Isolation Trap

In standard agent workflows, commands are often executed as discrete short-lived shell processes:
```bash
# Process 1 (Generates Session A)
python -c "session.call_tool('login')" -> URL with session_id=SESSION_A -> Process exits

# User authenticates SESSION_A in browser

# Process 2 (Generates Session B)
python -c "session.call_tool('get_holdings')" -> Fails! SESSION_B is unauthenticated!
```

### Why Subprocesses Fail:
1. Each invocation of `npx mcp-remote` instantiates a brand new SSE connection.
2. The Zerodha authentication grant is bound strictly to `SESSION_A`.
3. When `Process 1` exits, the connection terminates. When `Process 2` starts, it creates `SESSION_B`, triggering:
   `"Please log in first using the login tool"`.

---

## 3. The Persistent Synchronizer Pattern

To solve this, all Zerodha interactions requiring authentication must run within a **Single Persistent Connection Loop**:

```text
+-------------------------------------------------------------------------+
|                  Persistent Worker Process (Python)                     |
|                                                                         |
|  1. Establish stdio_client(mcp-remote https://mcp.kite.trade/mcp)       |
|  2. Call session.call_tool("login", {})                                 |
|  3. Write OAuth URL to workspace/login_info.json                        |
|  4. Enter Polling Loop (every 3 seconds):                               |
|        - Call session.call_tool("get_profile", {})                      |
|        - Check if response contains valid user_id                       |
|  5. On Authentication Success:                                          |
|        - Fetch get_holdings()   -> workspace/live_holdings.json         |
|        - Fetch get_positions()  -> workspace/live_positions.json        |
|        - Fetch get_profile()    -> workspace/live_profile.json          |
|        - Fetch get_gtts()       -> workspace/current_gtts.json          |
|        - Execute queued orders or GTT operations                        |
+-------------------------------------------------------------------------+
```

---

## 4. Operational Best Practices

1. **Launch Worker in Background**:
   Always launch `fetch_live_holdings.py` or batch execution scripts in background with stdout redirected to a log file (`workspace/auth.log`).
2. **Atomic JSON State Files**:
   State is exchanged across tools using well-known workspace artifacts:
   - `workspace/login_info.json`
   - `workspace/live_holdings.json`
   - `workspace/live_positions.json`
   - `workspace/current_gtts.json`
   - `workspace/gtt_placement_results.json`
3. **Graceful Timeouts**:
   Set a maximum polling limit of 60–100 attempts (3–5 minutes) to avoid indefinite process hangs.
