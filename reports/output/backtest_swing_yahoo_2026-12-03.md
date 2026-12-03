# Backtest - swing rule, replayed on Yahoo daily bars (2026-12-03)

*Data: Yahoo Finance daily bars, split-adjusted, 2015-06-01 to 2026-12-02; 475 of 501 NIFTY 500 stocks had usable history. The universe is TODAY's NIFTY 500, so stocks that left the index or were delisted are missing (past results look better than they would have at the time). Price-only quality score; yahoo volume may not be split-adjusted.*

475 stocks, 7387 signals: 4468 closed, 100 still open, 17 still waiting for the buy-stop, 2797 never triggered, 5 dropped (suspected split/bonus gap).

**Closed trades:** n=4468, win rate 39%, avg +2.97% per trade after costs (+0.38R), median -4.82%, profit factor 1.67, best +18.1R, worst -2.7R

### By setup

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| fresh | 281 | 37% | +3.63% | +0.44 | 1.71 |
| primed | 4187 | 39% | +2.92% | +0.38 | 1.67 |

### By market regime on the signal day

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| healthy | 3043 | 40% | +3.40% | +0.45 | 1.79 |
| mixed | 965 | 37% | +2.40% | +0.26 | 1.52 |
| weak | 460 | 36% | +1.27% | +0.17 | 1.25 |

### By quality percentile

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| 50-65 | 2392 | 39% | +3.19% | +0.40 | 1.69 |
| 65-80 | 1122 | 40% | +2.63% | +0.37 | 1.60 |
| 80-90 | 537 | 38% | +3.51% | +0.41 | 1.86 |
| 90-100 | 417 | 34% | +1.92% | +0.24 | 1.45 |

### By year

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| 2016 | 158 | 42% | +2.05% | +0.37 | 1.49 |
| 2017 | 376 | 43% | +4.20% | +0.58 | 2.11 |
| 2018 | 238 | 28% | -1.88% | -0.25 | 0.60 |
| 2019 | 258 | 42% | +1.73% | +0.22 | 1.43 |
| 2020 | 419 | 47% | +6.40% | +0.72 | 2.55 |
| 2021 | 490 | 39% | +4.18% | +0.46 | 1.88 |
| 2022 | 412 | 30% | -1.14% | -0.12 | 0.78 |
| 2023 | 647 | 54% | +9.85% | +1.44 | 4.43 |
| 2024 | 571 | 28% | -0.28% | -0.05 | 0.95 |
| 2025 | 511 | 37% | +0.46% | +0.06 | 1.10 |
| 2026 | 388 | 31% | +1.66% | +0.03 | 1.34 |

## Research: does it matter what the stock did before the signal?

z = the stock's 5-day gain before the signal, in standard deviations above the average stock's 5-day gain that day (a fresh breakout's own day is left out).

### Run-up before the signal (z)

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| a) below 0 (weaker than the average stock) | 1466 | 41% | +3.00% | +0.41 | 1.72 |
| b) 0 to 0.5 | 1423 | 38% | +3.12% | +0.39 | 1.73 |
| c) 0.5 to 1 | 924 | 38% | +2.62% | +0.33 | 1.58 |
| d) 1 to 1.5 | 420 | 36% | +2.93% | +0.33 | 1.58 |
| e) 1.5 to 2.5 | 201 | 41% | +3.04% | +0.38 | 1.56 |
| f) 2.5 and up | 34 | 24% | +4.34% | +0.39 | 1.56 |

### The card's warning: gain at least 4% and z at least 1 (current) versus 5% and 1.28 (before)

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| a) flagged by the current cut-offs | 567 | 37% | +3.38% | +0.39 | 1.63 |
| b) not flagged by the current cut-offs | 3901 | 39% | +2.91% | +0.38 | 1.67 |
| c) flagged by the old cut-offs | 327 | 37% | +2.86% | +0.36 | 1.50 |
| d) not flagged by the old cut-offs | 4141 | 39% | +2.98% | +0.38 | 1.69 |

### 200-day trend (change of the 200-day average over 20 sessions; 'rising' = at least 1.0%)

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| a) falling (below 0) | 599 | 39% | +1.74% | +0.20 | 1.47 |
| b) 0 to 0.5% | 276 | 41% | +2.15% | +0.32 | 1.59 |
| c) 0.5% to 1% | 312 | 44% | +2.78% | +0.48 | 1.85 |
| d) 1% to 2% | 629 | 41% | +1.94% | +0.34 | 1.54 |
| e) 2% and up | 2652 | 37% | +3.60% | +0.42 | 1.72 |

### Spike and trend together

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| a) rising trend, not spiked | 2776 | 38% | +3.30% | +0.42 | 1.72 |
| b) rising trend, already spiked | 505 | 36% | +3.14% | +0.35 | 1.56 |
| c) trend not rising, not spiked | 1125 | 40% | +1.93% | +0.28 | 1.53 |
| d) trend not rising, already spiked | 62 | 48% | +5.39% | +0.71 | 2.91 |

### Fresh breakout or about to break out, spiked or not

| Group | Trades | Win rate | Avg after costs | Avg R | Profit factor |
| :-- | --: | --: | --: | --: | --: |
| a) fresh, not spiked | 268 | 37% | +3.86% | +0.46 | 1.77 |
| b) fresh, already spiked | 13 | 23% | -1.03% | -0.02 | 0.87 |
| c) about to break, not spiked | 3633 | 39% | +2.84% | +0.37 | 1.67 |
| d) about to break, already spiked | 554 | 38% | +3.49% | +0.40 | 1.66 |

### Waiting for a pull-back, for the stocks the card flags as already spiked

| Entry | Signals | Filled | Avg after costs (filled) | Avg R | Profit factor | Per signal (unfilled = 0) |
| :-- | --: | --: | --: | --: | --: | --: |
| Buy-stop at the trigger (what the cards say) | 833 | 68% | +3.46% | +0.40 | 1.65 | +2.34% |
| Buy-limit 1 ATR below the trigger, live 5 sessions | 833 | 74% | +2.44% | +0.26 | 1.50 | +1.81% |
| Buy-limit 2 ATR below the trigger, live 10 sessions | 833 | 52% | +2.20% | +0.22 | 1.49 | +1.14% |

### Waiting for a pull-back, for the stocks that were not flagged

| Entry | Signals | Filled | Avg after costs (filled) | Avg R | Profit factor | Per signal (unfilled = 0) |
| :-- | --: | --: | --: | --: | --: | --: |
| Buy-stop at the trigger (what the cards say) | 6379 | 61% | +2.94% | +0.38 | 1.68 | +1.79% |
| Buy-limit 1 ATR below the trigger, live 5 sessions | 6379 | 82% | +2.17% | +0.30 | 1.54 | +1.78% |
| Buy-limit 2 ATR below the trigger, live 10 sessions | 6379 | 54% | +1.74% | +0.25 | 1.44 | +0.93% |

### Following the price more or less closely with the stop (the same signals, the same entries, only the stop differs)

| Stop plan | Signals | Filled | Win rate | Avg after costs (filled) | Avg R | Profit factor | Median trade | Per signal (unfilled = 0) |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| Shipped plan: trail 5 ATR below the highest close | 7265 | 62% | 39% | +2.97% | +0.38 | 1.67 | -4.82% | +1.82% |
| Trail 3 ATR below the highest close | 7265 | 62% | 38% | +1.61% | +0.20 | 1.42 | -3.16% | +0.99% |
| Trail 4 ATR below the highest close | 7265 | 62% | 39% | +2.47% | +0.31 | 1.59 | -4.31% | +1.52% |
| Trail 7 ATR below the highest close | 7265 | 62% | 38% | +3.19% | +0.40 | 1.69 | -5.20% | +1.96% |
| Trail 5 ATR below the highest close; once a close is +1R the stop is at least the buy price | 7265 | 62% | 32% | +2.62% | +0.33 | 1.66 | -1.10% | +1.61% |
| Trail 5 ATR below the highest close; once a close is +1R the stop is at least the buy price; once a close is +2R the stop is at least +1R above it | 7265 | 62% | 34% | +2.28% | +0.29 | 1.57 | -0.88% | +1.40% |

---
Entry is a buy-stop at the trigger (valid 5 sessions), stop 2.5 ATR below the fill, trailing stop 5 ATR below the highest close, 60-session time limit, 0.35% round-trip costs. Only decisions available at the signal day's close are used. Daily candles from the broker are not split/bonus adjusted, the quality score here is the 7-factor price-only version, and a rule that worked on a past window is no promise about the next one.
