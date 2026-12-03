# E008: SPY intraday momentum (noise-area breakout)
Status: REVIEWED: FAIL (frozen and tested 2026-12-03)   Market: SPY   Holding: minutes to hours, flat by 15:55
## Idea
SPY usually wanders inside a "noise area" around its open. When it breaks well above the area that is normal for that
time of day, it tends to keep going for the rest of the session. Buy the breakout, exit if it falls back.
## Sources
- Zarattini, Aziz & Barbon (2024), "Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)",
  SSRN 4824172: long/short, 2007-2024, strong results with volatility-scaled leverage up to 4x.
- Gao, Han, Li & Zhou (2018), "Market Intraday Momentum", JFE.
## Our version (differences from the paper, decided now): long only, no leverage, no volatility sizing.
Rules in stocks/spy_momentum.py: sigma = 14-day average |close at that time / open - 1|; upper = max(open, prev close)
x (1 + sigma). Checks every 30 or 60 minutes 10:00-15:30; buy next open when close > upper; exit next open when close
< upper ("band") or < max(upper, VWAP) ("vwap"); flat at 15:55 open. 0.03%/side.
## Variants: check {30, 60} min x exit {band, vwap}
## Gates: train mean > 0, p < 0.05, beats >= 90% of random same-length windows on the same days; validation > 0.
## Why it might fail: the paper's returns lean on shorts and leverage; long-only unlevered may be small after costs.

## Results (2026-12-03) -> research/results/E008.md
Best spymom_60m_vwap: +2.7%/yr before costs, -2.4%/yr after; trades on ~28% of days; p 0.95. Long-only and unlevered, the breakout edge is too small for costs. Valid 2022-23 +0.7%/yr.
