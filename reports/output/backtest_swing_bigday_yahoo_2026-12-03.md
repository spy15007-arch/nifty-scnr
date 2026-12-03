# Backtest - swing rule, replayed on Yahoo daily bars (2026-12-03)

*Data: Yahoo Finance daily bars, split-adjusted, 2015-06-01 to 2026-12-02; 475 of 501 NIFTY 500 stocks had usable history. The universe is TODAY's NIFTY 500, so stocks that left the index or were delisted are missing (past results look better than they would have at the time). Price-only quality score; yahoo volume may not be split-adjusted.*

475 stocks, 4156 signals: 3317 closed, 44 still open, 3 still waiting for the buy-stop, 790 never triggered, 2 dropped (suspected split/bonus gap).

**Closed trades:** n=3317, win rate 38%, avg +3.69% per trade after costs (+0.39R), median -6.64%, profit factor 1.67, best +23.7R, worst -2.1R

### By setup

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| big_fresh | 1789 | 36% | +2.85% | +0.31 | 1.52 |
| big_primed | 1528 | 40% | +4.67% | +0.49 | 1.85 |

### By market regime on the signal day

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| healthy | 2436 | 39% | +3.83% | +0.42 | 1.71 |
| mixed | 625 | 37% | +3.71% | +0.36 | 1.66 |
| weak | 256 | 35% | +2.27% | +0.20 | 1.36 |

### By quality percentile

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| 50-65 | 3317 | 38% | +3.69% | +0.39 | 1.67 |

### By year

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| 2016 | 111 | 29% | -2.04% | -0.20 | 0.70 |
| 2017 | 293 | 45% | +4.86% | +0.52 | 2.05 |
| 2018 | 132 | 13% | -6.12% | -0.63 | 0.24 |
| 2019 | 126 | 39% | +1.57% | +0.10 | 1.29 |
| 2020 | 360 | 37% | +3.27% | +0.35 | 1.52 |
| 2021 | 453 | 39% | +4.81% | +0.39 | 1.91 |
| 2022 | 350 | 31% | +1.66% | +0.17 | 1.27 |
| 2023 | 521 | 54% | +11.92% | +1.43 | 4.27 |
| 2024 | 414 | 35% | +2.29% | +0.23 | 1.38 |
| 2025 | 301 | 35% | +0.71% | +0.07 | 1.13 |
| 2026 | 256 | 32% | +1.34% | +0.08 | 1.23 |

## Research: does it matter what the stock did before the signal?

z = the stock's 5-day gain before the signal, in standard deviations above the average stock's 5-day gain that day (a fresh breakout's own day is left out).

### Run-up before the signal (z)

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| a) below 0 (weaker than the average stock) | 703 | 37% | +3.65% | +0.42 | 1.69 |
| b) 0 to 0.5 | 523 | 35% | +1.35% | +0.14 | 1.25 |
| c) 0.5 to 1 | 486 | 42% | +4.14% | +0.49 | 1.79 |
| d) 1 to 1.5 | 395 | 37% | +2.85% | +0.34 | 1.53 |
| e) 1.5 to 2.5 | 588 | 38% | +3.67% | +0.38 | 1.66 |
| f) 2.5 and up | 622 | 40% | +5.89% | +0.55 | 1.98 |

### The card's warning: gain at least 4% and z at least 1 (current) versus 5% and 1.28 (before)

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| a) flagged by the current cut-offs | 1564 | 39% | +4.46% | +0.45 | 1.78 |
| b) not flagged by the current cut-offs | 1753 | 37% | +3.00% | +0.34 | 1.56 |
| c) flagged by the old cut-offs | 1350 | 38% | +4.47% | +0.44 | 1.77 |
| d) not flagged by the old cut-offs | 1967 | 38% | +3.15% | +0.36 | 1.60 |

### 200-day trend (change of the 200-day average over 20 sessions; 'rising' = at least 1.0%)

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| a) falling (below 0) | 1097 | 37% | +2.11% | +0.25 | 1.38 |
| b) 0 to 0.5% | 191 | 36% | +2.59% | +0.30 | 1.50 |
| c) 0.5% to 1% | 191 | 35% | +0.35% | +0.07 | 1.07 |
| d) 1% to 2% | 378 | 40% | +4.82% | +0.53 | 1.99 |
| e) 2% and up | 1460 | 39% | +5.16% | +0.52 | 1.91 |

### Spike and trend together

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| a) rising trend, not spiked | 912 | 38% | +3.78% | +0.42 | 1.70 |
| b) rising trend, already spiked | 926 | 41% | +6.38% | +0.62 | 2.15 |
| c) trend not rising, not spiked | 841 | 37% | +2.15% | +0.26 | 1.41 |
| d) trend not rising, already spiked | 638 | 35% | +1.68% | +0.20 | 1.28 |

### Waiting for a pull-back, for the stocks the card flags as already spiked

| Entry | Signals | Filled | Avg after costs (filled) | Avg R | Profit factor | Per signal (unfilled = 0) |
| :-- | --: | --: | --: | --: | --: | --: |
| Buy-stop at the trigger (what the cards say) | 1998 | 78% | +4.52% | +0.46 | 1.80 | +3.52% |
| Buy-limit 1 ATR below the trigger, live 5 sessions | 1998 | 72% | +4.36% | +0.45 | 1.79 | +3.15% |
| Buy-limit 2 ATR below the trigger, live 10 sessions | 1998 | 46% | +3.70% | +0.40 | 1.66 | +1.71% |

### Waiting for a pull-back, for the stocks that were not flagged

| Entry | Signals | Filled | Avg after costs (filled) | Avg R | Profit factor | Per signal (unfilled = 0) |
| :-- | --: | --: | --: | --: | --: | --: |
| Buy-stop at the trigger (what the cards say) | 2089 | 84% | +3.01% | +0.34 | 1.57 | +2.53% |
| Buy-limit 1 ATR below the trigger, live 5 sessions | 2089 | 67% | +3.44% | +0.40 | 1.70 | +2.29% |
| Buy-limit 2 ATR below the trigger, live 10 sessions | 2089 | 42% | +3.47% | +0.42 | 1.72 | +1.44% |

### Following the price more or less closely with the stop (the same signals, the same entries, only the stop differs)

| Stop plan | Signals | Filled | Win rate | Avg after costs (filled) | Avg R | Profit factor | Median trade | Per signal (unfilled = 0) |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| Shipped plan: trail 5 ATR below the highest close | 4107 | 81% | 38% | +3.69% | +0.39 | 1.67 | -6.64% | +2.98% |
| Trail 3 ATR below the highest close | 4107 | 81% | 38% | +1.91% | +0.20 | 1.40 | -4.26% | +1.54% |
| Trail 4 ATR below the highest close | 4107 | 81% | 37% | +2.85% | +0.30 | 1.54 | -6.00% | +2.30% |
| Trail 7 ATR below the highest close | 4107 | 81% | 38% | +4.24% | +0.45 | 1.75 | -7.12% | +3.42% |
| Trail 5 ATR below the highest close; once a close is +1R the stop is at least the buy price | 4107 | 81% | 31% | +3.26% | +0.35 | 1.67 | -1.62% | +2.64% |
| Trail 5 ATR below the highest close; once a close is +1R the stop is at least the buy price; once a close is +2R the stop is at least +1R above it | 4107 | 81% | 33% | +2.86% | +0.31 | 1.59 | -1.33% | +2.31% |

---
Entry is a buy-stop at the trigger (valid 5 sessions), stop 2.5 ATR below the fill, trailing stop 5 ATR below the highest close, 60-session time limit, 0.35% round-trip costs. Only decisions available at the signal day's close are used. Daily candles from the broker are not split/bonus adjusted, the quality score here is the 7-factor price-only version, and a rule that worked on a past window is no promise about the next one.
