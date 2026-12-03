# H006: H001 with a market check
Status: REVIEWED: FAIL (frozen and tested 2026-12-03)   Market: the 100 stocks, intraday   Holding: 2 hours, flat by 15:55
## Idea
H001's worst live days (Oct 9, Nov 5, Nov 17 2026) were market-wide selloffs: it bought many stocks that were falling
because everything was falling, and they kept falling. Either skip buying when the whole market is dropping, or measure
each stock's drop relative to the market so only stock-specific overreactions are bought.
## Sources: H001 live results (state/stocks/days.csv); Nagel (2012) on reversal as liquidity provision; Da, Liu &
Schaumburg (2014), "A Closer Look at the Short-Term Return Reversal" (reversal is in the stock-specific part).
## Rules (stocks/strategies.py ReversalMarket): market = equal-weight average last-60-minute return of valid stocks.
"skip M": no buys at that check if market <= -M. "relative": z = (stock 60-min return - market) / sigma60.
Everything else as H001 (checks 10:30-14:30, hold H bars, stop 2 sigma, K=5, 0.03%/side).
## Variants: skip 0.3% Z3 H24; skip 0.5% Z3 H24; relative Z3 H24; relative Z2 H24
## Gates: stocks/PROTOCOL.md. Note: the Oct-Nov 2026 replay and live days are inside the holdout and were seen.

## Results (2026-12-03) -> research/results/H006.md
Every variant worse than H001: skipping market selloffs lowered the before-cost edge (+1.1bp -> -0.8/-0.5bp/day), so H001 makes its money mostly ON market-wide drops. Best (relative z3) -3.4bp/day after costs.
