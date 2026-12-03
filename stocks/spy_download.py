"""Download SPY 5-minute bars 2016-01 .. yesterday for card E008. Run on your PC (needs internet):
    py -m stocks.spy_download
Keys from the environment or ./.env (never printed). Read-only. Output: stocks/cache_spy/SPY_5min.json (git-ignored).
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "cache_spy")


def main():
    sys.path.insert(0, ROOT)
    from daily.download import load_keys, get
    keys = load_keys()
    end = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 86400))
    bars, token, pages = [], None, 0
    while True:
        p = {"symbols": "SPY", "timeframe": "5Min", "start": "2016-01-01", "end": end, "adjustment": "all",
             "feed": "sip", "limit": 10000, "sort": "asc"}
        if token:
            p["page_token"] = token
        js = get("/v2/stocks/bars", p, keys)
        bars += [[b["t"], b["o"], b["h"], b["l"], b["c"], b["v"], b.get("vw", b["c"])]
                 for b in js.get("bars", {}).get("SPY", [])]
        token, pages = js.get("next_page_token"), pages + 1
        print(f"page {pages}: {len(bars)} bars, last {bars[-1][0] if bars else '-'}", flush=True)
        if not token:
            break
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "SPY_5min.json"), "w") as f:
        json.dump({"symbol": "SPY", "bars": bars}, f)
    print(f"done: {len(bars)} bars")


if __name__ == "__main__":
    main()
