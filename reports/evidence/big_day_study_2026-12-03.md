# Big-day lane study: would listing the big-volume days the quality gate drops have paid more?

Source: `backtest_swing_yahoo_2026-12-03_trades.csv and backtest_swing_bigday_yahoo_2026-12-03_trades.csv`. How to read it: see the top of `backtest/big_day_study.py`.

```
Finished signals: 4107 of the big-day lane and 7265 shipped picks, 2016-06-08 to 2026-12-02 (10.5 years), 126 calendar months.

The question: would listing the BIG-VOLUME DAYS THE QUALITY GATE DROPS (a stock up 5%+ on 2.0x its usual volume that passes the shipped setup test but scores below the gate) have earned more per filled trade than the shipped picks?
The rule (fixed before the run; the full text is at the top of backtest/big_day_study.py):
  L1  the lane pays on its own: its average is +0.20R or more and the lower end of the 98% range is above 0.
  BETTER than the shipped picks needs all of: G1 lane minus shipped is +0.10R or more with the lower end above 0; G2 the same inside each calendar month (months with 2+ filled trades of both kinds);
    G3 the lane is above the shipped picks in each of 2016-19, 2020-22, 2023-26 (with 40+ filled trades of both kinds in it). WORSE is the mirror image.
  With fewer than 60 filled lane trades in all, nothing is judged.
  Lane worth adding = L1 met AND BETTER; it is then proposed to the user, never switched on by itself. Anything else: nothing changes in the scanner.
Ranges: whole calendar months drawn at random 5000 times; each end of a range = the 1% percentile of those draws.

== 1. What each kind of signal did (filled and sold trades, after costs) ==
                                signals   filled      avg R      won  lost money      avg result
big-day lane                       4107     3317      +0.39      38%         62%          +3.69%
shipped picks                      7265     4468      +0.38      39%         61%          +2.97%
(lost money = share of filled trades that ended below their buy price after costs; signals include orders that never filled.)

== 2. Rule L1: does the lane pay on its own? ==
+0.39R (standard error 0.10; 98% range +0.18 to +0.63)
needs +0.20R or more and the lower end above 0: yes

== 3. Rule G1: lane minus shipped picks, every filled trade ==
+0.01R (standard error 0.06; 98% range -0.11 to +0.15)
better side: needs +0.10R or more and the lower end above 0: no;   worse side: no

== 4. Rule G2: the same inside each calendar month ==
124 of 126 months have at least 2 filled trades of both kinds.
+0.02R (standard error 0.05; 98% range -0.09 to +0.13)
better side: no;   worse side: no

== 5. Rule G3: in each part of the history ==
             lane trades   shipped   lane R  shipped R      gap
2016-19              662      1030    +0.09      +0.27    -0.18
2020-22             1163      1321    +0.31      +0.36    -0.05
2023-26             1492      2117    +0.59      +0.45    +0.15
lane above the shipped picks in every part: no;   below in every part: no

== 6. The answer ==
RESULT: The big-day lane averaged +0.39R per filled trade (meeting the +0.20R bar with its range above 0) and +0.01R more than the shipped picks. Neither side is shown (the better-side rule G1, G2 and G3 not met), so nothing changes in the scanner and the data cannot say whether the big-volume days the gate drops would have paid more than the shipped picks.

== 7. For information only (not part of the rule) ==
The lane year by year (shipped picks for comparison):
year      lane signals  lane filled   lane R  shipped filled  shipped R      gap
2016               135          111    -0.20             158      +0.37    -0.57
2017               345          293    +0.52             376      +0.58    -0.05
2018               171          132    -0.63             238      -0.25    -0.38
2019               176          126    +0.10             258      +0.22    -0.13
2020               434          360    +0.35             419      +0.72    -0.36
2021               546          453    +0.39             490      +0.46    -0.07
2022               421          350    +0.17             412      -0.12    +0.28
2023               615          521    +1.43             647      +1.44    -0.01
2024               542          414    +0.23             571      -0.05    +0.28
2025               383          301    +0.07             511      +0.06    +0.01
2026               339          256    +0.08             388      +0.03    +0.05

By setup:
                                signals   filled      avg R      won  lost money      avg result
lane, fresh breakout               2131     1789      +0.31      36%         64%          +2.85%
lane, about to break out           1976     1528      +0.49      40%         60%          +4.67%
shipped, fresh breakout             324      281      +0.44      37%         63%          +3.63%
shipped, about to break out        6941     4187      +0.38      39%         61%          +2.92%

The lane by quality score (the shipped picks all score at the gate or above):
                                signals   filled      avg R      won  lost money      avg result
quality under 25                   2975     2390      +0.38      38%         62%          +3.73%
quality 25 to 50                   1132      927      +0.44      39%         61%          +3.59%

The lane by the market regime of the signal day (shipped picks for comparison):
                                signals   filled      avg R      won  lost money      avg result
lane, healthy                      2978     2436      +0.42      39%         61%          +3.83%
shipped, healthy                   4811     3043      +0.45      40%         60%          +3.40%
lane, mixed                         779      625      +0.36      37%         63%          +3.71%
shipped, mixed                     1646      965      +0.26      37%         63%          +2.40%
lane, weak                          350      256      +0.20      35%         65%          +2.27%
shipped, weak                       808      460      +0.17      36%         64%          +1.27%

The lane by the 200-day trend (strong = the average up 5%+ in 20 sessions, the 💪 tag):
                                signals   filled      avg R      won  lost money      avg result
lane, strong uptrend                700      562      +0.61      40%         60%          +6.84%
lane, other                        3407     2755      +0.35      38%         62%          +3.05%

The shipped picks that WERE big days (up 5%+ on 2.0x volume) against the other shipped picks - the table that was looked at BEFORE the rule was written, so it is not evidence:
                                signals   filled      avg R      won  lost money      avg result
shipped, a big day                  316      262      +0.65      41%         59%          +6.12%
shipped, not a big day             6949     4206      +0.36      39%         61%          +2.77%

Blocked in the real scan: of 4107 lane signals, 838 were on a stock the shipped rule had listed in the 15 sessions before or still held that day, which the real scan would not have listed again. Without them: 2625 filled trades, average +0.39R (all lane trades +0.39R).

Matched episodes: of 4156 lane signals, the shipped rule listed the same stock within 60 calendar days after 1114 (27%); the rest were never listed by it in that time.
For those, the shipped buy price was +6.2% above the lane's (median; mean +10.5%), 22 calendar days later (median).
(Only the stocks that were listed later appear here, so this is the cost of waiting for the shipped listing on those; the lane's own failures are in section 1.)
```
