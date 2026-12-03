"""
Offline study of ONE idea, on two Yahoo back-test trades files: would listing the BIG-VOLUME BREAKOUT DAYS that the quality gate drops have earned more per
trade than the shipped picks?

WHY (2 Dec 2026): the user sent the daily chart of MAHABANK with the first candles after its breakout circled and asked "how can the stocks be caught when they have
broken out and are at a place like in the circle". The scanner had caught that one: the 5 Nov BTST scan listed it (up 7% that day on 2.3 times its usual volume, 2.6%
below its 50-day high, quality 71) with a buy order at 87.70 that triggered on 8 Nov; at the 2 Dec close it stood at 99.60, +13% after costs. Looking for the stocks a
day like that does NOT reach, the saved candles of the 150 BTST stocks showed 14 stocks with such a day in the last 8 sessions: 10 were picked, 4 never were (BRITANNIA,
LINDEINDIA, INDUSINDBK, MARUTI), each within 3% of its 50-day high on its big day. The likely reason is the quality gate (the top half of the day's liquid stocks):
the score marks a stock DOWN for a sudden jump (a big 5-day gain and a stretch above its 21-day average both lower it). That is an inference, not something measured.
The 10-year replay of the shipped picks had already been cut four ways, after the fact, on the signals that PASSED the gate (the shipped file, 11 Nov 2026):
    up 5%+ on the day AND volume 2x+ the 15-day average   322 signals, 260 filled   +0.66R   against +0.36R for the rest   gap +0.30R (98% range -0.14R to +0.76R)
    up 5%+ on the day, any volume                         481 signals, 389 filled   +0.55R   against +0.37R               gap +0.18R (-0.18R to +0.58R)
    volume 2x+ the 15-day average, any gain               1,098 signals, 768 filled +0.47R   against +0.36R               gap +0.11R (-0.13R to +0.36R)
    up 3%+ on the day AND volume 1.5x+                    1,053 signals, 815 filled +0.50R   against +0.35R               gap +0.14R (-0.11R to +0.41R)
and the first cut by part of the history: +0.93R / +0.70R / +0.50R (55 / 93 / 112 filled trades) in 2016-19 / 2020-22 / 2023-26 against +0.23R / +0.34R / +0.45R for the
rest - a gap that shrinks from +0.70R to +0.05R. That table is a LEAD, not a result: it was looked at after the fact, the cut that looks like MAHABANK's day is also the
biggest of the four (so its +0.30R is probably optimistic), and no range of it excludes 0. What it never covered is the other half of the day's signals: the big days the gate DROPS,
which the shipped replay never simulated. This study asks about those. The rule below was written down BEFORE any of its statistics was calculated (the file is
committed to GitHub before the first run).

THE LANE (a family of signals the shipped scanner drops; judged at the close, like every replay signal):
  D1. The shipped setup test passes: the stock is FRESH (a close above its prior 50-day high on volume) or ABOUT TO BREAK OUT (a close within 3% below it), exactly as
      scanner.footprint.detect_setup decides.
  D2. It was a BIG DAY: the day's gain is at least BIG_GAIN (5%) and the day's volume at least BIG_RV (2.0) times the average of the 15 sessions before it (the same
      relative volume, rv15, the shipped rule uses). The two numbers were read off MAHABANK's day (+7% on 2.3 times) and rounded down to whole numbers; the table above is
      the only outcome looked at, and it covers the other half of the signals.
  D3. Its quality score is BELOW the shipped gate (a known score under config.QUALITY_GATE_PCT, the top half of the day's liquid stocks): these are exactly the big days the
      shipped rule drops. A stock with no score is not in the lane (the shipped rule drops those too, for another reason).
  D4. The shipped trade plan, unchanged: a buy-stop at the setup's own trigger (fresh: the day's high x 1.001; about to break out: the 50-day high x 1.002), valid 5 sessions,
      skipped if the stock gaps more than 3% past it, stop 2.5 ATR below the fill, trail 5 ATR below the highest close, 60 sessions at most, 0.35% round-trip costs, the same
      15-session cool-down, one trade per stock at a time, the same order of listing (fresh first, then by quality) and the same cap on picks a day.
  The replay runs the lane on the same bars in the same run and writes it to its own file (reports/output/backtest_swing_bigday_yahoo_<date>_trades.csv), its setups named
  big_fresh and big_primed, next to the shipped one. The lane needs a score BELOW the gate and a shipped pick one AT OR ABOVE it, so no stock-day is in both.

THE TEST (every R is after costs; "filled trade" = a signal whose buy order filled and was sold; the swing replay only):
  * The unit of luck is the calendar month of the signal date: every range below is made by drawing whole months at random with replacement (BOOT resamples, fixed seed) and
    recalculating. A range is the ALPHA (1%) percentile at each end (a 98% range): the big-day cut was picked from a table of four.
  * L1, THE LANE PAYS ON ITS OWN: its filled trades average at least MIN_PAYS (+0.20R) and the LOWER end of the range is above 0.
  * THE LANE AGAINST THE SHIPPED PICKS, lane minus shipped per filled trade. BETTER needs all three:
      G1. at least +MIN_EDGE (+0.10R), and the lower end of the range is above 0;
      G2. the same inside each calendar month (months with at least MONTH_CELL (2) filled trades of both kinds, weighted by n_a n_b / (n_a + n_b)), so the mood of a month
          cannot make it;
      G3. the lane is above the shipped picks in each of 2016-19, 2020-22 and 2023-26, each with at least PART_CELL (40) filled trades of both kinds (a part with fewer
          counts as a no).
    WORSE is the mirror image (G1 at most -0.10R with the UPPER end below 0, G2 the same, G3 below in each part). Neither is UNCLEAR.
  * HOW BIG A LANE. The lane is small: the big days that PASSED the gate were 260 filled trades in ten years, 55 in the smallest part. So the cells that judge a month and a
    part of the history are smaller than the earlier studies' (2 instead of 3, 40 instead of 100): fixed from that count before the run, with no outcome of the lane in
    sight. With fewer than MIN_LANE_FILLED (60) filled trades in all - under six a year - nothing is judged: too few to tell and too few to matter in an account.
  * WHAT CHANGES. L1 met AND BETTER: listing the big-volume days the gate drops is worth adding. It is then PROPOSED to the user as a clearly labelled swing-message section
    with its own buy orders; it is not switched on without his yes, because it changes which orders he places and how much capital they need. Anything else: nothing changes
    in the scanner and the result is reported as it is (WORSE, or L1 missed, means the gate is right to drop them; UNCLEAR means the data cannot say). The BTST scan cannot be
    replayed on daily candles - MAHABANK came through it - so this study says nothing about it.

SHOWN FOR INFORMATION, NOT PART OF THE RULE: the lane year by year, by setup (fresh / about to break out), by quality (under 25 / 25 to the gate), by market regime and by
trend; the shipped picks that WERE big days against the other shipped picks (the lead above, shown again: seen before the rule was written, so not evidence); how many lane
signals the real scan would have blocked because the shipped rule had listed the same stock in the 15 sessions before or still held it; and the matched episodes (the next
shipped listing of the same stock within 60 days, and how much higher its buy price was).

WHAT IT CANNOT DO: (1) the idea came from one chart that worked and a table looked at after the fact; fixing the rule first makes the test honest about what it asks, not
independent of the first look. What IS new is the lane's trades: the signals the gate drops were never simulated before. (2) The replay's universe is today's NIFTY 500:
stocks that jumped on a big day and then collapsed or left the index are missing, which flatters big-day trades more than the shipped picks - a BETTER result is weaker than
it looks, a WORSE one stronger. (3) The quality score is the price-only one (the live score also uses delivery % when it is available), so "below the gate" here is not always
"below the gate" live. (4) Orders are judged on daily candles: what a stock did inside a day cannot be replayed. (5) The lane is replayed on its own, so a stock the shipped
rule has just listed or still holds is not blocked here as it would be in the real scan (counted for information). (6) Yahoo volume may not be split-adjusted.

Usage:   python -m backtest.big_day_study <shipped_trades.csv> <bigday_trades.csv> [--write reports/evidence/big_day_study_<date>.md]
"""
from __future__ import annotations

import argparse
import math
import os
import sys

import numpy as np
import pandas as pd

import config
from backtest import busy_day_study as bd
from backtest import engine
from backtest import late_pick_study as lp
from backtest import portfolio_study as ps
from scanner import footprint as fp

# the rule and the bars, declared before the run
LANE_PREFIX = "big_"                            # the lane's trades carry the shipped setup's name behind this prefix in the file
SHIPPED_SETUPS = ("fresh", "primed")
LANE_SETUPS = tuple(LANE_PREFIX + s for s in SHIPPED_SETUPS)
BIG_GAIN = 0.05                                 # D2: the day's gain
BIG_RV = 2.0                                    # D2: the day's volume against the average of the 15 sessions before it (rv15)
MIN_PAYS = 0.20                                 # L1: the lane's average R per filled trade
MIN_EDGE = lp.MIN_EDGE                          # G1 / G2: the gap that counts, on either side
ALPHA = bd.ALPHA
BOOT = bd.BOOT
SEED = 20261202
MONTH_CELL = 2                                  # G2: filled trades of EACH kind a month needs to be used (the earlier studies used 3)
PART_CELL = 40                                  # G3: filled trades of EACH kind a part of the history needs to be judged (the earlier studies used 100)
MIN_LANE_FILLED = 60                            # fewer filled lane trades than this in all: nothing is judged
PERIODS = bd.PERIODS
EPISODE_DAYS = 60                               # shown only: how long after a lane signal the shipped rule may list the same stock
QUALITY_SPLIT = 25.0                            # shown only: the lane's quality, under this / from this up to the gate
REGIMES = ("healthy", "mixed", "weak")


# --------------------------------------------------------------------------- #
# the rule
def big_day_flags(gain1d, rv15) -> np.ndarray:
    """D2 on arrays (one entry per stock-day): up at least BIG_GAIN on the day on at least BIG_RV times the average volume of the 15 sessions before it. A missing number is a no."""
    with np.errstate(all="ignore"):
        return (np.asarray(gain1d, float) >= BIG_GAIN) & (np.asarray(rv15, float) >= BIG_RV)


def candidates(ti: int, js, feats: pd.DataFrame, scored: pd.DataFrame, M: dict, syms: list, gate: float) -> list:
    """The lane's signals for session `ti`, in the form backtest.engine.run_backtest(candidates_fn=...) takes: [(rank, -quality, symbol, setup dict), ...].
    D1 (the shipped setup test, through fp.detect_setup), D2 (a big day) and D3 (a known score BELOW the gate); D4 is the engine's own plan."""
    if feats is None or len(feats) == 0:
        return []
    close, piv_incl = feats["close"].to_numpy(float), feats["piv_incl"].to_numpy(float)
    with np.errstate(all="ignore"):
        near = close >= (1.0 - config.PRIMED_NEAR_PCT) * piv_incl                         # the shipped replay's own first cut
    hit = near & big_day_flags(feats["gain1d"].to_numpy(float), feats["rv15"].to_numpy(float))
    out = []
    for r in np.nonzero(hit)[0]:
        q = scored["quality_pct"].iloc[r]
        if not (isinstance(q, (float, np.floating)) and math.isfinite(q)) or q >= gate:
            continue                                                                       # D3: the lane is what the gate drops
        su = fp.detect_setup({k: float(feats[k].iloc[r]) for k in engine._NEED})
        if su["setup"] is None:
            continue
        out.append((0 if su["setup"] == "fresh" else 1, -float(q), feats.index[r], su))   # the shipped order: fresh first, then by quality
    return out


def label(trades: list[dict]) -> list[dict]:
    """Name the lane's trades big_fresh / big_primed (in place) so that the file tells them from the shipped picks. Done AFTER the replay, so that every column the replay
    records for a fresh signal is recorded the same way here."""
    for t in trades:
        if t.get("setup") in SHIPPED_SETUPS:
            t["setup"] = LANE_PREFIX + t["setup"]
    return trades


# --------------------------------------------------------------------------- #
# the test
def load(shipped_path: str, lane_path: str) -> pd.DataFrame:
    """Both trades files as one frame (the setup column tells them apart: fresh / primed = shipped, big_fresh / big_primed = the lane). A replay without a single lane
    signal writes an empty file: the frame then holds the shipped picks only and analyse() says what to run."""
    shipped = ps.load(shipped_path)
    try:
        lane = ps.load(lane_path)
    except pd.errors.EmptyDataError:
        return shipped
    return pd.concat([shipped, lane], ignore_index=True)


def groups(book: ps.Book) -> tuple[np.ndarray, np.ndarray]:
    """(lane, shipped) as flags per signal."""
    return np.isin(book.setup, LANE_SETUPS), np.isin(book.setup, SHIPPED_SETUPS)


def single_estimate(book: ps.Book, mask: np.ndarray, ids: np.ndarray, n: int, c: np.ndarray) -> dict | None:
    """The average R per filled trade of one group, with its standard error and the ends of its range (whole months drawn at random)."""
    s, k = bd._sums(book, mask, ids, n)
    return bd.estimate(lambda cc: bd._ratio(cc @ s, cc @ k), c, ALPHA)


def pays_ok(est: dict | None) -> bool:
    """Rule L1: the lane averages at least MIN_PAYS and the lower end of its range is above 0."""
    return est is not None and est["point"] >= MIN_PAYS and est["lo"] > 0.0


def verdict(l1: dict | None, t1: dict | None, t2: dict | None, parts: list[dict]) -> dict:
    """The whole rule. `pays` = L1; `outcome` = 'better' / 'worse' / 'unclear' for the lane against the shipped picks; `add` = L1 and better."""
    v = lp.verdict(t1, t2, parts)
    pays = pays_ok(l1)
    return {"pays": pays, "worse": v["worse"], "better": v["better"], "outcome": v["outcome"], "add": bool(pays and v["outcome"] == "better")}


def result_text(v: dict, l1: dict | None, t1: dict | None) -> str:
    """The one-line outcome of the rule, given verdict()'s answer."""
    if l1 is None or t1 is None:
        return "RESULT: the big-day lane or the shipped picks have too few filled trades to compare, so nothing changes in the scanner."
    own = f"The big-day lane averaged {l1['point']:+.2f}R per filled trade ({'meeting' if v['pays'] else 'missing'} the {MIN_PAYS:+.2f}R bar with its range above 0)"
    gap = f"and {'-' if t1['point'] < 0 else '+'}{abs(t1['point']):.2f}R {'less' if t1['point'] < 0 else 'more'} than the shipped picks."
    if v["add"]:
        return (f"RESULT: {own} {gap} Every part of the BETTER rule is met: listing the big-volume days the quality gate drops is worth adding. It is PROPOSED to the user "
                f"(a labelled swing section with its own buy orders); nothing is switched on without his yes. The replay is flattered by survivors, so this is no promise.")
    if v["outcome"] == "worse":
        return (f"RESULT: {own} {gap} Every part of the WORSE rule is met: the big-volume days the gate drops earned clearly less than the shipped picks, so the gate is right "
                f"to drop them. Nothing changes in the scanner.")
    if v["outcome"] == "better":
        return f"RESULT: {own} {gap} The lane beat the shipped picks on every part of the BETTER rule but its own bar was missed, so nothing changes in the scanner."
    lean = "worse" if t1["point"] < 0 else "better"
    missed = [str(i) for i, k in enumerate(("rule1", "rule2", "rule3"), start=1) if not v[lean][k]]
    which = "G" + missed[0] if len(missed) == 1 else "G" + ", G".join(missed[:-1]) + " and G" + missed[-1]
    return (f"RESULT: {own} {gap} Neither side is shown (the {lean}-side rule {which} not met), so nothing changes in the scanner and the data cannot say whether the "
            f"big-volume days the gate drops would have paid more than the shipped picks.")


def blocked(book: ps.Book, lane: np.ndarray, shipped: np.ndarray, cooldown: int | None = None) -> np.ndarray:
    """Shown only. For every signal of the book: True for a lane signal on a stock the shipped rule had listed in the `cooldown` sessions before it, or still held that day
    (the real scan would not list such a stock again; the lane is replayed on its own and does not know)."""
    cooldown = config.COOLDOWN_SESSIONS if cooldown is None else cooldown
    by_symbol: dict = {}
    for j in np.nonzero(shipped)[0]:
        by_symbol.setdefault(book.symbol[j], []).append(int(j))
    out = np.zeros(book.n, dtype=bool)
    for i in np.nonzero(lane)[0]:
        for j in by_symbol.get(book.symbol[i], ()):
            if book.sig[j] >= book.sig[i]:
                continue
            held = bool(book.closed[j]) and book.exit[j] >= book.sig[i]
            if held or int(np.busday_count(book.sig[j], book.sig[i])) < cooldown:
                out[i] = True
                break
    return out


def episodes(df: pd.DataFrame, days: int = EPISODE_DAYS) -> dict:
    """Shown only. For each lane signal, the next shipped signal on the same stock within `days` calendar days (the stock was listed by the shipped rule after all)."""
    need = ["symbol", "signal_date", "trigger"]
    t = df[df["setup"].isin(LANE_SETUPS)][need].rename(columns={"signal_date": "t_date", "trigger": "t_trigger"})
    s = df[df["setup"].isin(SHIPPED_SETUPS)][need].rename(columns={"signal_date": "s_date", "trigger": "s_trigger"})
    out = {"n": int(len(t)), "listed": 0, "share": float("nan"), "median_premium": float("nan"), "mean_premium": float("nan"), "median_days": float("nan")}
    if t.empty or s.empty:
        return out
    m = pd.merge_asof(t.sort_values("t_date"), s.sort_values("s_date"), left_on="t_date", right_on="s_date", by="symbol", direction="forward",
                      allow_exact_matches=False, tolerance=pd.Timedelta(days=days))
    found = m["s_date"].notna()
    out["listed"] = int(found.sum())
    out["share"] = float(found.mean()) if len(m) else float("nan")
    if found.any():
        prem = (m.loc[found, "s_trigger"] / m.loc[found, "t_trigger"] - 1.0).to_numpy(float)
        out["median_premium"], out["mean_premium"] = float(np.median(prem)), float(prem.mean())
        out["median_days"] = float(np.median((m.loc[found, "s_date"] - m.loc[found, "t_date"]).dt.days))
    return out


# --------------------------------------------------------------------------- #
def _num(x: float, fmt: str) -> str:
    return format(x, fmt) if np.isfinite(x) else "-"


def _yn(flag: bool) -> str:
    return "yes" if flag else "no"


def _stats(book: ps.Book, mask: np.ndarray) -> dict:
    filled = book.closed & mask
    return {"signals": int(mask.sum()), "filled": int(filled.sum()), "R": lp._mean(book.R[filled]), "win": float((book.net[filled] > 0).mean()) if filled.any() else float("nan"),
            "net": lp._mean(book.net[filled]), "stopped": float((book.R[filled] < 0).mean()) if filled.any() else float("nan")}


STAT_HEAD = f"{'':<30}{'signals':>9}{'filled':>9}{'avg R':>11}{'won':>9}{'lost money':>12}{'avg result':>16}"


def _stat_line(name: str, s: dict) -> str:
    return f"{name:<30}{s['signals']:>9}{s['filled']:>9}{_num(s['R'], '+.2f'):>11}{_num(s['win'], '.0%'):>9}{_num(s['stopped'], '.0%'):>12}{_num(s['net'], '+.2%'):>16}"


def analyse(df: pd.DataFrame, boot: int = BOOT) -> list[str]:
    """The study as printable lines (df = load(): both trades files in one frame)."""
    book = ps.Book(df)
    lane, shipped = groups(book)
    if not lane.any() or not shipped.any():
        return ["One of the two files has no finished signals (the big-day lane or the shipped picks): run the Backtest & Calibrate workflow (backtest, swing, data_source=yahoo) and try again."]
    out: list[str] = []
    add = out.append
    ids, n_months = bd.month_blocks(book.sig)
    c = bd.resamples(n_months, boot, SEED)
    years = (book.end - book.start).astype(int) / 365.25
    n_filled = int((book.closed & lane).sum())
    add(f"Finished signals: {int(lane.sum())} of the big-day lane and {int(shipped.sum())} shipped picks, {pd.Timestamp(book.start).date()} to {pd.Timestamp(book.end).date()} "
        f"({years:.1f} years), {n_months} calendar months.")
    add(f"\nThe question: would listing the BIG-VOLUME DAYS THE QUALITY GATE DROPS (a stock up {BIG_GAIN:.0%}+ on {BIG_RV:.1f}x its usual volume that passes the shipped setup test "
        f"but scores below the gate) have earned more per filled trade than the shipped picks?")
    add("The rule (fixed before the run; the full text is at the top of backtest/big_day_study.py):")
    add(f"  L1  the lane pays on its own: its average is {MIN_PAYS:+.2f}R or more and the lower end of the {1 - 2 * ALPHA:.0%} range is above 0.")
    add(f"  BETTER than the shipped picks needs all of: G1 lane minus shipped is {MIN_EDGE:+.2f}R or more with the lower end above 0; G2 the same inside each calendar month "
        f"(months with {MONTH_CELL}+ filled trades of both kinds);")
    add(f"    G3 the lane is above the shipped picks in each of {', '.join(f'{lo}-{str(hi)[2:]}' for lo, hi in PERIODS)} (with {PART_CELL}+ filled trades of both kinds in it). WORSE is the mirror image.")
    add(f"  With fewer than {MIN_LANE_FILLED} filled lane trades in all, nothing is judged.")
    add("  Lane worth adding = L1 met AND BETTER; it is then proposed to the user, never switched on by itself. Anything else: nothing changes in the scanner.")
    add(f"Ranges: whole calendar months drawn at random {boot} times; each end of a range = the {ALPHA:.0%} percentile of those draws.")

    add("\n== 1. What each kind of signal did (filled and sold trades, after costs) ==")
    add(STAT_HEAD)
    add(_stat_line("big-day lane", _stats(book, lane)))
    add(_stat_line("shipped picks", _stats(book, shipped)))
    add("(lost money = share of filled trades that ended below their buy price after costs; signals include orders that never filled.)")

    if n_filled < MIN_LANE_FILLED:
        add("\n== 2. The answer ==")
        add(f"RESULT: the big-day lane has only {n_filled} filled trades in all (fewer than {MIN_LANE_FILLED}): too few to judge and too few to matter in an account, "
            f"so nothing changes in the scanner.")
        return out

    l1 = single_estimate(book, lane, ids, n_months, c)
    cells = bd.Cells(book, lane, shipped, ids, n_months)
    t1, t2 = bd.estimate(cells.pooled, c, ALPHA), bd.estimate(lambda cc: cells.within(cc, MONTH_CELL), c, ALPHA)
    parts = lp.part_rows(book, lane, shipped, min_cell=PART_CELL)
    v = verdict(l1, t1, t2, parts)

    add("\n== 2. Rule L1: does the lane pay on its own? ==")
    add(lp._gap_text(l1))
    add(f"needs {MIN_PAYS:+.2f}R or more and the lower end above 0: {_yn(v['pays'])}")
    add("\n== 3. Rule G1: lane minus shipped picks, every filled trade ==")
    add(lp._gap_text(t1))
    add(f"better side: needs {MIN_EDGE:+.2f}R or more and the lower end above 0: {_yn(lp.better_ok(t1))};   worse side: {_yn(lp.worse_ok(t1))}")
    used = cells.eligible(MONTH_CELL)
    add("\n== 4. Rule G2: the same inside each calendar month ==")
    add(f"{int(used.sum())} of {n_months} months have at least {MONTH_CELL} filled trades of both kinds.")
    add(lp._gap_text(t2))
    add(f"better side: {_yn(lp.better_ok(t2))};   worse side: {_yn(lp.worse_ok(t2))}")
    add("\n== 5. Rule G3: in each part of the history ==")
    add(f"{'':<12}{'lane trades':>12}{'shipped':>10}{'lane R':>9}{'shipped R':>11}{'gap':>9}")
    for p in parts:
        add(f"{p['label']:<12}{p['n_ext']:>12}{p['n_other']:>10}{_num(p['mean_ext'], '+.2f'):>9}{_num(p['mean_other'], '+.2f'):>11}{_num(p['gap'], '+.2f'):>9}"
            + ("" if p["enough"] else "   (too few trades to judge)"))
    add(f"lane above the shipped picks in every part: {_yn(bool(parts) and all(p['better'] for p in parts))};   below in every part: {_yn(bool(parts) and all(p['worse'] for p in parts))}")

    add("\n== 6. The answer ==")
    add(result_text(v, l1, t1))

    add("\n== 7. For information only (not part of the rule) ==")
    add("The lane year by year (shipped picks for comparison):")
    add(f"{'year':<8}{'lane signals':>14}{'lane filled':>13}{'lane R':>9}{'shipped filled':>16}{'shipped R':>11}{'gap':>9}")
    year = book.sig.astype("datetime64[Y]").astype(int) + 1970
    for y in np.unique(year):
        inside = year == y
        a, b = _stats(book, lane & inside), _stats(book, shipped & inside)
        gap = a["R"] - b["R"] if a["filled"] and b["filled"] else float("nan")
        add(f"{int(y):<8}{a['signals']:>14}{a['filled']:>13}{_num(a['R'], '+.2f'):>9}{b['filled']:>16}{_num(b['R'], '+.2f'):>11}{_num(gap, '+.2f'):>9}")

    add("\nBy setup:")
    add(STAT_HEAD)
    for name, mask in (("lane, fresh breakout", book.setup == "big_fresh"), ("lane, about to break out", book.setup == "big_primed"),
                       ("shipped, fresh breakout", book.setup == "fresh"), ("shipped, about to break out", book.setup == "primed")):
        add(_stat_line(name, _stats(book, mask)))

    gate = float(config.QUALITY_GATE_PCT)
    add("\nThe lane by quality score (the shipped picks all score at the gate or above):")
    add(STAT_HEAD)
    for name, mask in ((f"quality under {QUALITY_SPLIT:.0f}", lane & (book.q < QUALITY_SPLIT)), (f"quality {QUALITY_SPLIT:.0f} to {gate:.0f}", lane & (book.q >= QUALITY_SPLIT))):
        add(_stat_line(name, _stats(book, mask)))

    add("\nThe lane by the market regime of the signal day (shipped picks for comparison):")
    add(STAT_HEAD)
    for regime in REGIMES:
        add(_stat_line(f"lane, {regime}", _stats(book, lane & (book.regime == regime))))
        add(_stat_line(f"shipped, {regime}", _stats(book, shipped & (book.regime == regime))))

    add("\nThe lane by the 200-day trend (strong = the average up 5%+ in 20 sessions, the 💪 tag):")
    add(STAT_HEAD)
    add(_stat_line("lane, strong uptrend", _stats(book, lane & book.strong)))
    add(_stat_line("lane, other", _stats(book, lane & ~book.strong)))

    big = shipped & big_day_flags(book.gain1d, book.rv15)
    if np.isfinite(book.gain1d).any() and big.any():
        add(f"\nThe shipped picks that WERE big days (up {BIG_GAIN:.0%}+ on {BIG_RV:.1f}x volume) against the other shipped picks - the table that was looked at BEFORE the rule was written, "
            f"so it is not evidence:")
        add(STAT_HEAD)
        add(_stat_line("shipped, a big day", _stats(book, big)))
        add(_stat_line("shipped, not a big day", _stats(book, shipped & ~big)))

    blk = blocked(book, lane, shipped)
    kept = lane & ~blk
    add(f"\nBlocked in the real scan: of {int(lane.sum())} lane signals, {int((lane & blk).sum())} were on a stock the shipped rule had listed in the {config.COOLDOWN_SESSIONS} sessions before "
        f"or still held that day, which the real scan would not have listed again. Without them: {int((book.closed & kept).sum())} filled trades, average "
        f"{_num(lp._mean(book.R[book.closed & kept]), '+.2f')}R (all lane trades {_num(_stats(book, lane)['R'], '+.2f')}R).")

    ep = episodes(df)
    add(f"\nMatched episodes: of {ep['n']} lane signals, the shipped rule listed the same stock within {EPISODE_DAYS} calendar days after {ep['listed']} ({_num(ep['share'], '.0%')}); "
        f"the rest were never listed by it in that time.")
    if ep["listed"]:
        add(f"For those, the shipped buy price was {ep['median_premium']:+.1%} above the lane's (median; mean {ep['mean_premium']:+.1%}), {ep['median_days']:.0f} calendar days later (median).")
        add("(Only the stocks that were listed later appear here, so this is the cost of waiting for the shipped listing on those; the lane's own failures are in section 1.)")
    return out


# --------------------------------------------------------------------------- #
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("trades", nargs=2, help="the shipped *_trades.csv and the big-day *_trades.csv written by the Yahoo back-test (in that order)")
    ap.add_argument("--write", default="", help="also save the study to this markdown file")
    args = ap.parse_args(argv)
    lines = analyse(load(*args.trades))
    head = "# Big-day lane study: would listing the big-volume days the quality gate drops have paid more?"
    src = " and ".join(os.path.basename(p) for p in args.trades)
    print("\n".join(lines))
    if args.write:
        os.makedirs(os.path.dirname(args.write) or ".", exist_ok=True)
        with open(args.write, "w", encoding="utf-8") as f:
            f.write(f"{head}\n\nSource: `{src}`. How to read it: see the top of `backtest/big_day_study.py`.\n\n```\n" + "\n".join(lines) + "\n```\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
