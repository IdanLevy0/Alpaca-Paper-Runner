"""E008: SPY intraday momentum ("noise area" breakout), long only. Rules: research/cards/E008-spy-intraday-momentum.md.

Per day (regular session, 78 five-minute slots, slot 0 = 09:30):
  sigma[t] = mean over the previous 14 valid days of |close(slot t) / open(day) - 1|      (same time of day)
  upper[t] = max(open, previous close) x (1 + sigma[t])
Decision at the close of slot t, for t in the check slots (every 30 or 60 minutes from 10:00 to 15:30):
  flat and close > upper[t]  -> buy at the next bar's open
  long and close < exit level -> sell at the next bar's open; exit level = upper[t] ("band") or max(upper[t], VWAP) ("vwap")
Always flat at the open of the 15:55 bar. 100% of the slice, no leverage, 0.03%/side.
py -m stocks.spy_momentum
"""
import json
import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
NY = ZoneInfo("America/New_York")
SRC = os.path.join(ROOT, "stocks", "cache_spy", "SPY_5min.json")
PERIODS = {"train": ("2016-04-01", "2021-12-31"), "valid": ("2022-01-01", "2023-12-31"), "holdout": "2024-01-01"}
COSTS, BASE = (0.0, 0.0003, 0.0005), 0.0003
VARIANTS = [(every, ex) for every in (30, 60) for ex in ("band", "vwap")]


def load(path=SRC):
    from stocks.data import EARLY
    raw = json.load(open(path))["bars"]
    days = {}
    for t, o, h, l, c, v, vw in raw:
        et = datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(NY)
        slot = (et.hour * 60 + et.minute - 570) // 5
        if 0 <= slot < 78:
            days.setdefault(et.date().isoformat(), {})[slot] = (o, h, l, c, v, vw)
    dates = sorted(d for d, b in days.items() if d not in EARLY and len(b) >= 70 and 0 in b)
    X = np.zeros((len(dates), 78, 6))
    for k, d in enumerate(dates):
        prev = days[d][0][0]
        for s in range(78):
            b = days[d].get(s)
            X[k, s] = b if b else (prev, prev, prev, prev, 0, prev)
            prev = X[k, s, 3]
    return np.array(dates), X


def day_returns(dates, X, every, exit_rule, cost):
    """One return per day (0 on days with no trade). Uses only data up to each decision bar."""
    D = len(dates)
    o, c, v, vw = X[:, 0, 0], X[:, :, 3], X[:, :, 4], X[:, :, 5]
    move = np.abs(c / o[:, None] - 1)
    checks = [s for s in range(5, 72) if ((s + 1) * 5) % every == 0]       # bar closes at 10:00, 10:30 ... 15:30
    out = np.zeros(D)
    for k in range(15, D):
        sigma = move[k - 14:k].mean(axis=0)
        prev_close = X[k - 1, 77, 3]
        upper = max(o[k], prev_close) * (1 + sigma)
        cv = np.cumsum(v[k] * vw[k])
        cvol = np.cumsum(v[k])
        vwap = np.where(cvol > 0, cv / np.maximum(cvol, 1e-9), c[k])
        pos, entry, r = False, 0.0, 1.0
        for s in checks:
            px = c[k, s]
            if not pos and px > upper[s]:
                pos, entry = True, X[k, s + 1, 0]
            elif pos:
                level = upper[s] if exit_rule == "band" else max(upper[s], vwap[s])
                if px < level:
                    r *= X[k, s + 1, 0] * (1 - cost) / (entry * (1 + cost))
                    pos = False
        if pos:
            r *= X[k, 77, 0] * (1 - cost) / (entry * (1 + cost))
        out[k] = r - 1
    return out


def main(n_random=200, seed=11):
    from daily.engine import stats, boot_p, by_year
    dates, X = load()
    def win(a, b):
        return (dates >= a) & (dates <= b)
    tr, va = win(*PERIODS["train"]), win(*PERIODS["valid"])
    res = {}
    for every, ex in VARIANTS:
        name = f"spymom_{every}m_{ex}"
        res[name] = {"v": (every, ex), **{cst: day_returns(dates, X, every, ex, cst) for cst in COSTS}}
    best = max(res, key=lambda k: stats(res[k][BASE][tr])["sharpe"])
    r = res[best][BASE]
    real = stats(r[tr])["sharpe"]
    # random baseline: same days traded, a random same-length holding window inside the session on each traded day
    rng, sh = np.random.default_rng(seed), []
    gross = res[best][0.0]
    traded = np.where(tr & (gross != 0))[0]
    o = X[:, :, 0]
    for _ in range(n_random):
        rr = np.zeros(len(dates))
        for k in traded:
            a = int(rng.integers(6, 76)); b = int(rng.integers(a + 1, 78))
            rr[k] = o[k, b] * (1 - BASE) / (o[k, a] * (1 + BASE)) - 1
        sh.append(stats(rr[tr])["sharpe"])
    bh = np.zeros(len(dates))
    bh[1:] = X[1:, 77, 3] / X[:-1, 77, 3] - 1
    s_tr, s_va, b_tr, b_va = stats(r[tr]), stats(r[va]), stats(bh[tr]), stats(bh[va])
    p = boot_p(r[tr])
    rp = float(np.mean([real > s for s in sh]) * 100)
    g1 = s_tr["mean_bp"] > 0 and p < 0.05 and rp >= 90
    g2 = g1 and s_va["mean_bp"] > 0
    L = ["# E008 results: train + validation", "", "SPY intraday momentum (noise-area breakout), long only, flat by 15:55, "
         "0.03%/side. Train 2016-04..2021-12, validation 2022-2023, holdout sealed.", "",
         "| Variant | Per year (0%) | Per year (0.03%) | Per year (0.05%) | Sharpe | Volatility | Max drawdown | Days traded |",
         "|---|---|---|---|---|---|---|---|"]
    for k, row in res.items():
        a0, a1, a2 = (stats(row[cst][tr]) for cst in COSTS)
        L.append(f"| {k}{' (best)' if k == best else ''} | {a0['cagr_pct']:+.1f}% | {a1['cagr_pct']:+.1f}% | "
                 f"{a2['cagr_pct']:+.1f}% | {a1['sharpe']:.2f} | {a1['vol_pct']:.1f}% | {a1['max_dd_pct']:.1f}% | "
                 f"{np.mean(row[0.0][tr] != 0) * 100:.0f}% |")
    L += [f"| SPY buy and hold (close to close) | | {b_tr['cagr_pct']:+.1f}% | | {b_tr['sharpe']:.2f} | "
          f"{b_tr['vol_pct']:.1f}% | {b_tr['max_dd_pct']:.1f}% | 100% |", "",
          f"## Gate check: {best}", "",
          f"- Train after costs: {s_tr['cagr_pct']:+.1f}%/yr, Sharpe {s_tr['sharpe']:.2f}, p {p:.3f}, beats {rp:.0f}% of "
          f"random same-day windows (median Sharpe {np.median(sh):.2f}).",
          f"- Gate 1: {'PASS' if g1 else 'FAIL'}.",
          f"- Validation 2022-2023: {s_va['cagr_pct']:+.1f}%/yr, Sharpe {s_va['sharpe']:.2f} (SPY {b_va['sharpe']:.2f}).",
          f"- Gate 2: {'PASS' if g2 else 'FAIL' if g1 else 'not reached (information only)'}.", "",
          "| Year | " + " | ".join(by_year(dates[tr | va], r[tr | va])) + " |",
          "|---|" + "---|" * len(by_year(dates[tr | va], r[tr | va])),
          "| Strategy | " + " | ".join(f"{x:+.1f}%" for x in by_year(dates[tr | va], r[tr | va]).values()) + " |"]
    text = "\n".join(L) + "\n"
    open(os.path.join(ROOT, "research", "results", "E008.md"), "w").write(text)
    print(text)


if __name__ == "__main__":
    main()
