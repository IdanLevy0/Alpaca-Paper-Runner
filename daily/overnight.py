"""E005: overnight hold (buy at the close, sell at the next open), flat during the day. Rules: research/cards/E005-*.md.

Returns for day d are o[d+1] / c[d] - 1 minus costs on both sides (market-on-close buy, market-on-open sell).
Filter "sma200": only hold when SPY's close on day d is above its 200-day average (known at the close).
Random baseline: the same number of held nights, placed on random nights of the train period.
Benchmark: buy and hold the same asset (close to close, no costs).
py -m daily.overnight
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from daily.data import load                                    # noqa: E402
from daily.engine import STOCK_PERIODS, stats, boot_p, by_year  # noqa: E402

COSTS = (0.0, 0.0003, 0.0005)
BASE = 0.0003
VARIANTS = [(a, f) for a in ("SPY", "ALL100") for f in ("none", "sma200")]


def overnight_series(p, asset, filt):
    """Per day d: (held?, gross overnight return, gross close-to-close return) using data known at close d."""
    D = len(p.dates)
    if asset == "SPY":
        i = p.index["SPY"]
        on = p.o[i, 1:] / p.c[i, :-1] - 1
        cc = p.c[i, 1:] / p.c[i, :-1] - 1
    else:
        stocks = [k for k in range(len(p.symbols)) if not p.etf[k]]
        with np.errstate(invalid="ignore", divide="ignore"):
            on = np.nanmean(p.o[stocks, 1:] / p.c[stocks, :-1] - 1, axis=0)
            cc = np.nanmean(p.c[stocks, 1:] / p.c[stocks, :-1] - 1, axis=0)
    held = np.isfinite(on)
    if filt == "sma200":
        c = p.c[p.index["SPY"]]
        sma = np.array([np.nan if d < 199 else c[d - 199:d + 1].mean() for d in range(D)])
        held &= (c[:-1] > sma[:-1])
    return held, np.nan_to_num(on), np.nan_to_num(cc)          # index d = night after day d


def window(p, first, last):
    a = int(np.searchsorted(p.dates, first))
    b = int(np.searchsorted(p.dates, last, side="right")) - 2   # night d ends at open d+1 <= last
    return a, b


def run(p, asset, filt, first, last, cost):
    held, on, _ = overnight_series(p, asset, filt)
    a, b = window(p, first, last)
    r = np.where(held[a:b + 1], (1 + on[a:b + 1]) * (1 - cost) / (1 + cost) - 1, 0.0)
    return p.dates[a:b + 1], r


def main(n_random=200, seed=11):
    p = load("stock")
    (tr0, tr1), (va0, va1) = STOCK_PERIODS["train"], STOCK_PERIODS["valid"]
    if va1 >= STOCK_PERIODS["holdout"][0]:
        raise SystemExit("holdout sealed")
    res = {}
    for asset, filt in VARIANTS:
        name = f"overnight_{asset.lower()}_{filt}"
        res[name] = {"v": (asset, filt), **{c: run(p, asset, filt, tr0, tr1, c) for c in COSTS},
                     "valid": run(p, asset, filt, va0, va1, BASE)}
    best = max(res, key=lambda k: stats(res[k][BASE][1])["sharpe"])
    asset, filt = res[best]["v"]
    real = stats(res[best][BASE][1])["sharpe"]
    held, on, cc = overnight_series(p, asset, filt)
    a, b = window(p, tr0, tr1)
    n_held = int(held[a:b + 1].sum())
    rng, sh = np.random.default_rng(seed), []
    for _ in range(n_random):                                   # same number of nights, random nights
        pick = np.zeros(b - a + 1, dtype=bool)
        pick[rng.choice(b - a + 1, n_held, replace=False)] = True
        r = np.where(pick, (1 + on[a:b + 1]) * (1 - BASE) / (1 + BASE) - 1, 0.0)
        sh.append(stats(r)["sharpe"])
    bench = {}
    for per, (x, y) in (("train", (tr0, tr1)), ("valid", (va0, va1))):
        a2, b2 = window(p, x, y)
        bench[per] = (p.dates[a2:b2 + 1], cc[a2:b2 + 1])
    row = res[best]
    tr, va = stats(row[BASE][1]), stats(row["valid"][1])
    btr, bva = stats(bench["train"][1]), stats(bench["valid"][1])
    pval = boot_p(row[BASE][1])
    rp = float(np.mean([real > s for s in sh]) * 100)
    g1 = tr["mean_bp"] > 0 and pval < 0.05 and tr["sharpe"] >= btr["sharpe"] and rp >= 90
    g2 = g1 and va["mean_bp"] > 0 and va["sharpe"] >= bva["sharpe"] - 0.25
    L = ["# E005 results: train + validation", "", "Overnight hold (buy at close, sell at next open). Base cost 0.03% per "
         "side. Train 2016-04..2021-12, validation 2022-2023, holdout sealed.", "",
         "| Variant | Per year (0%) | Per year (0.03%) | Per year (0.05%) | Sharpe | Volatility | Max drawdown |",
         "|---|---|---|---|---|---|---|"]
    for k, r in res.items():
        s0, s1, s2 = (stats(r[c][1]) for c in COSTS)
        L.append(f"| {k}{' (best)' if k == best else ''} | {s0['cagr_pct']:+.1f}% | {s1['cagr_pct']:+.1f}% | "
                 f"{s2['cagr_pct']:+.1f}% | {s1['sharpe']:.2f} | {s1['vol_pct']:.1f}% | {s1['max_dd_pct']:.1f}% |")
    L += [f"| benchmark: buy and hold {asset} (no costs) | | {btr['cagr_pct']:+.1f}% | | {btr['sharpe']:.2f} | "
          f"{btr['vol_pct']:.1f}% | {btr['max_dd_pct']:.1f}% |", "",
          f"## Gate check: {best}", "",
          f"- Train after costs: {tr['cagr_pct']:+.1f}%/yr, Sharpe {tr['sharpe']:.2f} vs {btr['sharpe']:.2f}, p {pval:.3f}, "
          f"beats {rp:.0f}% of random-night runs (median Sharpe {np.median(sh):.2f}).",
          f"- Gate 1: {'PASS' if g1 else 'FAIL'}.",
          f"- Validation 2022-2023: {va['cagr_pct']:+.1f}%/yr, Sharpe {va['sharpe']:.2f} vs {bva['sharpe']:.2f}.",
          f"- Gate 2: {'PASS' if g2 else 'FAIL' if g1 else 'not reached (information only)'}.", "",
          "| Year | " + " | ".join(by_year(*row[BASE])) + " | " + " | ".join(by_year(*row["valid"])) + " |",
          "|---|" + "---|" * (len(by_year(*row[BASE])) + len(by_year(*row["valid"]))),
          "| Strategy | " + " | ".join(f"{v:+.1f}%" for v in list(by_year(*row[BASE]).values())
                                      + list(by_year(*row["valid"]).values())) + " |"]
    text = "\n".join(L) + "\n"
    open(os.path.join(ROOT, "research", "results", "E005.md"), "w").write(text)
    print(text)


if __name__ == "__main__":
    main()
