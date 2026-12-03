# E006: 12-1 month stock momentum
Status: REVIEWED: FAIL (frozen and tested 2026-12-03)   Market: the 100 stocks   Holding: 1 month
## Idea
Stocks that rose most over the past year (skipping the last month) tend to keep outperforming for a few months.
## Sources
- Jegadeesh & Titman (1993), JF: 3-12 month winners beat losers 1965-1989.  - Asness, Moskowitz & Pedersen (2013),
  "Value and Momentum Everywhere", JF.  - Daniel & Moskowitz (2016): momentum crashes after bear markets.
## Rules: at each month end, return from L days ago to 21 days ago; hold the top N equal weight (daily/strategies.py).
## Variants: N in {10, 20} x L in {252, 126}
## Benchmark: all 100 equal weight. Random: N random stocks each month.
## Why it might fail: momentum crashes (2009, 2020 rebounds); 100 large caps is a narrow universe.

## Results (2026-12-03) -> research/results/E006.md
Best mom_n10_l252: +17.9%/yr, Sharpe 0.83 vs 0.98, beats only 65% of random picks. Valid 2022-23 +19.3%/yr (info only).
