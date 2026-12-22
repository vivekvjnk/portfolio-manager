import json
import urllib.request

def fetch_nse_quote(symbol):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}.NS?interval=1d&range=1d"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            meta = data["chart"]["result"][0]["meta"]
            return {
                "symbol": symbol,
                "regularMarketPrice": meta.get("regularMarketPrice"),
                "previousClose": meta.get("previousClose") or meta.get("chartPreviousClose"),
                "dayHigh": meta.get("regularMarketDayHigh"),
                "dayLow": meta.get("regularMarketDayLow")
            }
    except Exception as e:
        return {"symbol": symbol, "error": str(e)}

if __name__ == "__main__":
    for s in ["ICICIBANK", "TRENT"]:
        res = fetch_nse_quote(s)
        print(json.dumps(res, indent=2))
