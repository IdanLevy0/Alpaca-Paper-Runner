# E005: Overnight hold
Status: REVIEWED: FAIL (frozen and tested 2026-12-03)   Market: SPY or the 100 stocks   Holding: one night at a time
## Idea
Most of the US stock market's long-run return has come overnight (close to next open), not during the day. Our own
H003 check showed the same for the 100 stocks. Buy at the close, sell at the next open, flat during the day.
## Sources
- Cliff, Cooper & Gulen (2008), "Return differences between trading and non-trading hours": US equity premium earned
  overnight 1993-2006.  - Kelly & Clark (2011); Lou, Polk & Skouras (2019), "A tug of war: overnight versus intraday".
## Rules (daily/overnight.py)
Night d return = open(d+1)/close(d) - 1, minus 0.03% at the close buy and 0.03% at the open sell. Filter "sma200":
hold only when SPY's close on day d is above its 200-day average.
## Variants: asset {SPY, the 100 stocks equal weight} x filter {none, sma200}
## Benchmark: buy and hold the same asset. Random: same number of held nights on random nights.
## Why it might fail: 0.06% a day is ~15% a year in costs; the overnight edge may be smaller than that.

## Results (2026-12-03) -> research/results/E005.md
Best overnight_all100_sma200: +17.3%/yr before costs but +3.7% after 0.06%/night; Sharpe 0.48 vs 0.92, p 0.12 (98% vs random nights). Valid 2022-23 -9.7%/yr. Costs eat the overnight edge.
