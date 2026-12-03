# E007: Dual momentum (global equities momentum)
Status: REVIEWED: FAIL (frozen and tested 2026-12-03)   Market: SPY, EFA, bonds   Holding: 1 month or more
## Idea
Each month: if US stocks beat cash over the lookback, hold whichever of US (SPY) or international (EFA) stocks did
better; otherwise hold bonds. Aim: stock-like returns with smaller crashes.
## Sources: Antonacci (2014), "Dual Momentum Investing"; Antonacci (2012) SSRN "Risk Premia Harvesting Through Dual
Momentum". SHY stands in for T-bills.
## Rules: daily/strategies.py DualMomentum.   ## Variants: L in {252, 126} days x bond in {IEF, TLT}
## Benchmark: SPY buy and hold. Random: rotated holding path.
## Why it might fail: 2016-2021 had few long bear markets, so switching mostly costs return in train.

## Results (2026-12-03) -> research/results/E007.md
Best dualmom_l126_tlt: +10%/yr, Sharpe 0.71 vs SPY 1.08, 23% vs random. Valid 2022-23 -10.9%/yr (bonds fell with stocks in 2022).
