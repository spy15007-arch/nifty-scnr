"""
Entry point.

WHAT A SCAN DOES (rewritten 2026-10-19/20; the evidence behind every rule is in reports/evidence/):

  1. fetch daily bars from Angel One (a stock's price is NOT a filter - no price cap)
  2. refresh the end-of-day DELIVERY % file from NSE (the best free "institutional footprint")
  3. replay the tracked trades on the completed sessions (the scoreboard, after costs)
  4. rank the stocks:  a SETUP (fresh breakout on volume / about to break out)  AND  a top-half
     QUALITY score (52-week-high proximity, 200-day trend, 12-month return, low volatility,
     liquidity, delivery %)  -> scanner/pipeline.py
  5. every pick gets a full plan: entry (buy now / buy-stop), stop, trailing stop, share count
  6. write the CSV / Markdown files and send the Telegram message

TWO-STAGE BTST (so the BTST message lands within minutes of the 2:45 PM start, in good time before the 3:30 PM close):
  * an evening full-market run (the Swing scan) saves data_cache/btst_watchlist.json - the ~100
    stocks that are close to breaking out - plus the whole market's scoring yardstick;
  * the afternoon BTST run fetches only those ~100 stocks (about 2 minutes, not 10+), scores them
    against the stored yardstick and messages. With no usable watchlist it falls back to the whole
    market and stops fetching at 3:05 PM IST (config.BTST_FETCH_DEADLINE_IST).

RUN SOURCES (env TRADING_RUN_SOURCE, set by the workflows): "schedule" = GitHub's own cron, which
is often hours late - such a run is skipped if it is too late to be useful or has already been done;
"timer" = the external on-time timer; "manual" = a button press or a local run. See scanner/runguard.py.

Index-option strike alerts are not wanted (the strike has moved by the time a scan reports) - the
`options` command remains for manual use only. The overall MARKET DIRECTION is a one-line header on
the scan messages and the `market` command (scanner/market_direction.py); it is display-only.
"""
from __future__ import annotations

import argparse
import json
import logging
import math
import os
import sys
import time
from datetime import date, datetime, timedelta

import pandas as pd

import config
from data import history_cache, nse_eod, snapshots
from reports import notify, summary
from scanner import pipeline as pl
from scanner import runguard, session
from tracking import outcomes

logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")
logger = logging.getLogger(__name__)

SCAN_LOOKBACK = 320                          # bars per stock (the 12-month return needs 253)
WATCHLIST_PATH = "data_cache/btst_watchlist.json"
DB_DIR = "market_data"
MIN_WATCHLIST_SAVE = 150                     # a full-market run must have scored at least this many stocks to save a watchlist
MIN_COMPLETE_SHARE = 0.6                     # a run that loaded less than this share of what it asked for does not count as 'done'


# --------------------------------------------------------------------------- #
# Secrets never reach the logs
# --------------------------------------------------------------------------- #
def _secrets() -> list[str]:
    return [config.ANGEL_API_KEY, config.ANGEL_CLIENT_ID, config.ANGEL_PASSWORD,
            config.ANGEL_TOTP_SECRET, config.TELEGRAM_BOT_TOKEN]


class _ScrubFormatter(logging.Formatter):
    """Masks every credential in everything that is logged (messages and tracebacks alike)."""

    def format(self, record: logging.LogRecord) -> str:
        return notify.scrub(super().format(record), *_secrets())


def _install_log_scrubbing() -> None:
    for h in logging.getLogger().handlers:
        fmt = getattr(h.formatter, "_fmt", None) or "%(levelname)s:%(name)s:%(message)s"
        h.setFormatter(_ScrubFormatter(fmt))


def _safe(text) -> str:
    return notify.scrub(str(text), *_secrets())


def _alert(text: str) -> None:
    """Best-effort short notice to Telegram (e.g. the run could not start). Never raises."""
    try:
        notify.notify_text(config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID, text)
    except Exception:  # noqa: BLE001
        pass


def _login_failed(e: Exception, what: str) -> None:
    """
    Log why the broker login failed and send ONE short notice to Telegram that says which kind of failure it was (26 Dec 2026: a
    time-out - Angel One not answering GitHub's machines at all - was reported as "check the broker secrets / TOTP", which sent the owner
    looking at the wrong thing): the broker never answered, it answered "no", or the login broke before anything was sent.
    """
    from data.brokers.angelone_client import BrokerUnreachable

    logger.error(f"Broker login failed: {_safe(e)}")
    if isinstance(e, BrokerUnreachable):
        _alert(f"⚠️ {what} could not start: Angel One did not answer ({_safe(e.last)}, {e.tries} tries). "
               "This is not a password problem. The next scheduled scan will try again.")
    elif str(e).startswith("Angel One login failed:"):
        why = _safe(str(e).split(":", 1)[1].strip())[:120]
        _alert(f"⚠️ {what} could not start: Angel One refused the login ({why}). Check the broker secrets / TOTP in the repo settings.")
    else:
        _alert(f"⚠️ {what} could not start: the login failed ({type(e).__name__}: {_safe(e)[:120]}). Check the broker secrets / TOTP in the repo settings.")


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #
def _get_store():
    from data.historical import AngelOneHistoricalStore
    return AngelOneHistoricalStore()


def _get_angelone_mapped_symbol(index_tag: str) -> str:
    mapping = {"NIFTY": "Nifty 50", "BANKNIFTY": "Nifty Bank", "FINNIFTY": "Nifty Fin Service"}
    cleaned_tag = index_tag.strip().upper()
    return mapping.get(cleaned_tag, cleaned_tag)


def _ensure_report_directories() -> None:
    for folder in ["reports/btst", "reports/swing", "reports/output", "data_cache", "tracking"]:
        os.makedirs(folder, exist_ok=True)


def _load_universe(test_limit=None) -> list[str]:
    from data.universe import load_universe
    universe = load_universe()
    if test_limit:
        universe = universe[: int(test_limit)]
    return universe


def _global_snapshot() -> dict:
    try:
        from scanner.global_cues import fetch_global_snapshot
        return fetch_global_snapshot() or {}
    except Exception as e:  # noqa: BLE001
        logger.warning(f"Global cues fetch failed ({_safe(e)}) - the market line will not count them")
        return {}


def _sector_map() -> dict:
    try:
        from scanner.sectors import fetch_sector_map
        return fetch_sector_map() or {}
    except Exception as e:  # noqa: BLE001
        logger.warning(f"Sector map fetch failed ({_safe(e)}) - sector notes will be skipped this run")
        return {}


def _fetch_benchmark(store, lookback: int, prefer_yahoo: bool = False) -> tuple[pd.DataFrame, bool, str]:
    """
    The Nifty proxy for the one-line market direction: (daily bars, found, source symbol).
    After the close the broker's own candles come first. During market hours (the afternoon BTST) the broker's candle
    endpoint is the unreliable one, so Yahoo Finance's Nifty 50 goes first - the line then rarely says "index data unavailable".
    """
    def from_yahoo():
        from scanner.market_direction import fetch_index_history
        df, symbol = fetch_index_history("Nifty 50", None, lookback_days=lookback)      # store=None: the Yahoo source only
        return (df, symbol) if df is not None and len(df) else (None, "")

    def from_broker():
        df = store.get_bars(_get_angelone_mapped_symbol(config.RS_BENCHMARK), lookback_days=lookback)
        return (df, config.RS_BENCHMARK) if df is not None and len(df) else (None, "")

    for name, fn in (("Yahoo Finance", from_yahoo), ("the broker", from_broker)) if prefer_yahoo else (("the broker", from_broker), ("Yahoo Finance", from_yahoo)):
        try:
            df, symbol = fn()
            if df is not None:
                return df, True, symbol
        except Exception as e:  # noqa: BLE001
            logger.warning(f"Benchmark fetch from {name} failed ({_safe(e)})")
    logger.warning("Benchmark unavailable from every source - the market line will say index data is unavailable")
    return pd.DataFrame(), False, ""


def _market_line(ctx: dict) -> str:
    """One-line market direction for the message header. ANY failure just leaves it out."""
    try:
        from scanner.market_direction import assess_market_direction, format_direction_line
        md = assess_market_direction(
            ctx["benchmark_df"] if ctx.get("benchmark_is_index") else None,
            ctx.get("snapshot") or {},
            bars=None,                       # breadth is shown separately, from the whole liquid universe
            nifty_source=ctx.get("benchmark_source") or config.RS_BENCHMARK,
        )
        return format_direction_line(md)
    except Exception:  # noqa: BLE001
        logger.exception("Market direction header failed - sending the scan message without it")
        return ""


# --------------------------------------------------------------------------- #
# Watchlist (the two-stage BTST hand-over)
# --------------------------------------------------------------------------- #
def _read_watchlist(path: str = WATCHLIST_PATH) -> dict | None:
    try:
        with open(path) as f:
            wl = json.load(f)
    except (OSError, ValueError):
        return None
    return wl if isinstance(wl, dict) else None


def load_watchlist(now: datetime, path: str = WATCHLIST_PATH) -> dict | None:
    """The saved watchlist if it is complete and recent enough, else None."""
    wl = _read_watchlist(path)
    if not wl or wl.get("version") != 1 or not wl.get("symbols"):
        return None
    if not (wl.get("stats") or {}).get("score_q"):
        return None
    try:
        age = (session.ist_date(now) - date.fromisoformat(wl["as_of"])).days
    except (KeyError, ValueError):
        return None
    if age < 0 or age > config.WATCHLIST_MAX_AGE_DAYS:
        logger.info(f"Saved watchlist is {age} days old (limit {config.WATCHLIST_MAX_AGE_DAYS}) - not using it")
        return None
    return wl


def save_watchlist(wl: dict, path: str = WATCHLIST_PATH) -> bool:
    """Atomic write; never replaces a newer watchlist with an older one."""
    try:
        old = _read_watchlist(path)
        if old and str(old.get("as_of", "")) > str(wl.get("as_of", "")):
            return False
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(wl, f, separators=(",", ":"))
        os.replace(tmp, path)
        return True
    except Exception:  # noqa: BLE001
        logger.warning("Could not save the BTST watchlist", exc_info=True)
        return False


# --------------------------------------------------------------------------- #
# Delivery % (end-of-day public data; optional - the scan runs without it)
# --------------------------------------------------------------------------- #
def _delivery(as_of: date | None, fast: bool) -> tuple[pd.Series | None, dict]:
    try:
        nse_eod.update_cache(max_fetches=4 if fast else 14, time_budget_s=20.0 if fast else 100.0)
        return nse_eod.get_dlv20(as_of or session.ist_date())
    except Exception:  # noqa: BLE001
        logger.warning("Delivery-% layer failed - scoring without it", exc_info=True)
        return None, {"reason": "delivery layer error"}


# --------------------------------------------------------------------------- #
# Fetching
# --------------------------------------------------------------------------- #
def _btst_deadline(now: datetime, source: str) -> datetime:
    """When the afternoon BTST fetch must stop (config.BTST_FETCH_DEADLINE_IST, 3:05 PM IST) so the message lands in time to act before the close."""
    h, m = config.BTST_FETCH_DEADLINE_IST
    t = now.astimezone(session.IST)
    deadline = t.replace(hour=h, minute=m, second=0, microsecond=0)
    if (deadline - t).total_seconds() < 90 and source != "schedule":
        deadline = t + timedelta(seconds=240)        # a hand-started run past the deadline still gets a fair chance
    return deadline


FETCH_CAP_S = 4500                           # 75 minutes. A quiet day (or a market holiday) takes ~10-17 minutes, but on a normal weekday evening the broker
#                                              refuses about a third of the requests at random and the run takes 42-48 minutes, so the old 45-minute ceiling
#                                              cut 4 of the 9 trading-day scans of 30 Oct - 12 Nov short. The workflow's own limit is 120 minutes (a test keeps it that way).
PARTIAL_NOTE_MIN = 5                         # a full-market run says so when at least this many stocks the broker lists were not checked (about 1%)


def _fetch(store, symbols: list[str], lookback: int, deadline: datetime | None = None,
           cap_seconds: int = FETCH_CAP_S) -> tuple[dict, dict]:
    """Sequential fetch (the store's own circuit breakers apply) within a time budget."""
    budget = float(cap_seconds)
    if deadline is not None:
        budget = max(0.0, min(budget, (deadline - session.now_ist()).total_seconds()))
    t0 = time.time()
    try:
        bars = store.get_universe_bars(list(symbols), lookback_days=lookback, max_duration_seconds=int(budget))
    except Exception as e:  # noqa: BLE001
        logger.error(f"Universe fetch failed: {_safe(e)}")
        bars = {}
    info = {"requested": len(symbols), "loaded": len(bars), "seconds": round(time.time() - t0), "budget_s": round(budget),
            "via": "candles", "report": dict(getattr(store, "last_report", None) or {})}
    logger.info(f"📥 Fetched {info['loaded']}/{info['requested']} stocks in {info['seconds']}s (budget {info['budget_s']}s)")
    return bars, info


def _unchecked(f: dict) -> int:
    """
    How many stocks a fetch could have loaded but did not get: the ones the broker kept refusing plus the ones the run never reached.
    (Stocks the broker does not list, or has no data for, are not counted - nothing could have been done for them.)
    """
    rep = f.get("report") or {}
    if "refused_n" in rep or "not_reached" in rep:
        return int(rep.get("refused_n") or 0) + int(rep.get("not_reached") or 0)
    gone = int(rep.get("not_found_n") or 0) + int(rep.get("no_data_n") or 0)
    return max(0, int(f.get("requested") or 0) - int(f.get("loaded") or 0) - gone)


def _partial_note(f: dict) -> str:
    """
    A short plain explanation for a scan that loaded fewer stocks than it asked for: how many, why, how many stocks were not
    checked, and the broker's own words when it refused. (No quotes or '#' placeholders - the text is shown as is. Which stocks
    the broker does not know is in reports/output/fetch_report_<scan>.json, not in the message.)
    """
    rep = f.get("report") or {}
    stopped = rep.get("stopped") or ""
    refusing = bool(rep.get("refused_n") or (rep.get("pace") or {}).get("refused"))     # the broker said no to real requests (not just "nothing for this stock")
    missed = _unchecked(f)
    if stopped == "time budget":
        mins = round((f.get("budget_s") or 0) / 60)
        limit = f"the {mins}-minute limit" if mins else "the time limit"
        why = f"the broker kept refusing requests, so {limit} ran out" if refusing else f"{limit} was reached"
    elif stopped:
        why = stopped
    elif rep.get("refused_n"):
        why = "the broker kept refusing some requests"
    else:
        why = "the broker returned no data for the rest"
        missed = 0                                                                        # it was asked and had nothing: no stock was left unchecked
    if f["loaded"]:
        text = f"Partial scan: {f['loaded']} of {f['requested']} stocks loaded - {why}"
        text += f" and {missed} {'stock was' if missed == 1 else 'stocks were'} not checked" if missed else ", so some names may be missing"
    else:
        text = f"None of the {f['requested']} stocks could be loaded - {why}"
    errs = rep.get("errors") or []
    if errs:
        text += f". The broker said: {errs[0][0]}"
    return text


def _priority_order(symbols: list[str], first: list[str]) -> list[str]:
    """`first` (the stocks that matter most) lead, in the order given, then everyone else in the original order. Nothing is added or dropped."""
    have = set(symbols)
    head = [s for s in dict.fromkeys(first) if s in have]
    seen = set(head)
    return head + [s for s in symbols if s not in seen]


def _must_have_symbols() -> list[str]:
    """Stocks to fetch FIRST in a full-market run, so a run cut short still has them: those with an unfinished tracked trade
    (the scoreboard needs their prices) and last evening's watchlist (the likeliest candidates today)."""
    out: list[str] = []
    try:
        led = outcomes.load_ledger()
        out += sorted(set(led.loc[led["status"].isin(outcomes.ACTIVE), "symbol"]))
    except Exception:  # noqa: BLE001
        logger.warning("Could not read the ledger to order the fetch", exc_info=True)
    wl = _read_watchlist()
    if wl and isinstance(wl.get("symbols"), list):
        out += [str(s) for s in wl["symbols"]]
    return out


def _watchlist_bars(store, wl: dict, symbols: list[str], now: datetime, deadline: datetime | None) -> tuple[dict, dict]:
    """
    Bars for the afternoon BTST check. CHEAP ROUTE FIRST: yesterday's candles saved by the evening run + live quotes
    (50 stocks per call), merged only where the quote's previous close matches the saved close. Whatever that route
    cannot cover - or all of it, if it fails - is fetched the normal slow way within the deadline.
    """
    t0 = time.time()
    bars: dict = {}
    via = "candles"
    quote_note = ""
    try:
        hist, hist_as_of = history_cache.load()
        usable = {sym: hist[sym] for sym in symbols if sym in hist}
        if not hist or hist_as_of != wl.get("as_of"):
            quote_note = "no saved candles for this watchlist"
        elif len(usable) < 0.8 * len(symbols):
            quote_note = f"saved candles cover only {len(usable)} of {len(symbols)} stocks"
        else:
            quotes = store.get_quotes(list(usable))
            merged, mrep = history_cache.merge_live(usable, quotes, session.ist_date(now))
            logger.info(f"⚡ Live quotes: {len(quotes)} received, {mrep['merged']} merged, {len(mrep['no_quote'])} without a quote, "
                        f"{len(mrep['mismatch'])} whose previous close did not match the saved candles")
            if len(merged) >= 0.8 * len(symbols):
                bars, via = merged, "quotes"
            else:
                quote_note = f"quotes matched only {len(merged)} of {len(symbols)} stocks"
    except Exception as e:  # noqa: BLE001 - any failure of the cheap route falls back to the normal fetch
        quote_note = f"quote route failed ({_safe(e)})"
        bars = {}
    if quote_note:
        logger.warning(f"Live-quote route not used: {quote_note} - fetching candles instead")

    pending = [sym for sym in symbols if sym not in bars]
    report: dict = {}
    einfo: dict = {}
    if pending:
        extra, einfo = _fetch(store, pending, SCAN_LOOKBACK, deadline)
        bars.update(extra)
        report = einfo.get("report") or {}
    info = {"requested": len(symbols), "loaded": len(bars), "seconds": round(time.time() - t0),
            "budget_s": (einfo.get("budget_s", 0) if pending else 0),
            "via": via, "report": report, "quote_note": quote_note}
    logger.info(f"📥 Watchlist ready: {len(bars)}/{len(symbols)} stocks via {'live quotes' if via == 'quotes' else 'candles'} "
                f"in {info['seconds']}s")
    return bars, info


def fetch_phase(store, modes: list[str], test_limit, source: str, now: datetime) -> dict:
    """Everything a scan needs from the outside world, gathered once (run_all shares it between both scans)."""
    state = session.session_state(now)
    live_btst = modes == ["btst"] and state == "open"
    wl = load_watchlist(now) if (live_btst and not test_limit) else None

    if wl:
        symbols = list(wl["symbols"])[: config.WATCHLIST_SIZE]
        kind = "watchlist"
        logger.info(f"⚡ Fast BTST check: {len(symbols)} watchlist stocks (built from the close of {wl['as_of']})")
    else:
        symbols = _load_universe(test_limit)
        kind = "universe"
        if not test_limit:
            symbols = _priority_order(symbols, _must_have_symbols())      # a run cut short still has the stocks that matter most
        if live_btst:
            logger.info("No usable BTST watchlist - scanning the whole market, the fetch stops at %02d:%02d IST" % config.BTST_FETCH_DEADLINE_IST)
    deadline = _btst_deadline(now, source) if live_btst else None

    if wl:
        bars, info = _watchlist_bars(store, wl, symbols, now, deadline)
    else:
        bars, info = _fetch(store, symbols, SCAN_LOOKBACK, deadline)
    ctx = {"kind": kind, "watchlist": wl, "bars": bars, "track_bars": bars, "fetch": info,
           "benchmark_df": pd.DataFrame(), "benchmark_is_index": False, "benchmark_source": "", "snapshot": {}, "sector_map": {}}
    if not bars:
        return ctx

    # tracked trades whose stock is no longer in this run's bars (e.g. it left the index) still need prices
    if kind == "universe" and not test_limit:
        try:
            led = outcomes.load_ledger()
            active = set(led.loc[led["status"].isin(outcomes.ACTIVE), "symbol"])
            missing = sorted(active - set(bars))[:40]
            if missing:
                extra, _ = _fetch(store, missing, SCAN_LOOKBACK, None, cap_seconds=120)
                ctx["track_bars"] = {**bars, **extra}
        except Exception:  # noqa: BLE001
            logger.warning("Could not fetch prices for tracked trades outside the universe", exc_info=True)

    ctx["benchmark_df"], ctx["benchmark_is_index"], ctx["benchmark_source"] = _fetch_benchmark(store, SCAN_LOOKBACK, prefer_yahoo=live_btst)
    ctx["snapshot"] = _global_snapshot()
    ctx["sector_map"] = _sector_map()
    return ctx


# --------------------------------------------------------------------------- #
# One scan: analyse -> track -> write -> message
# --------------------------------------------------------------------------- #
def _write_fetch_report(scan_mode: str, ctx: dict, now: datetime, result) -> None:
    """
    reports/output/fetch_report_<scan>.json - what this run's data fetch did, in numbers (route, stocks asked for and loaded,
    seconds, cool-downs, the broker's replies, how the calls were paced). Committed with the run, so a slow or partial scan
    can be explained without digging through the run log.
    """
    try:
        f = ctx["fetch"]
        doc = {
            "scan": scan_mode,
            "at": now.astimezone(session.IST).strftime("%Y-%m-%d %H:%M IST"),
            "kind": ctx["kind"],
            "route": f.get("via"),
            "requested": f.get("requested"), "loaded": f.get("loaded"),
            "seconds": f.get("seconds"), "budget_s": f.get("budget_s"),
            "quote_note": f.get("quote_note", ""),
            "market_line_source": ctx.get("benchmark_source") or "none",
            "scored": (result.funnel or {}).get("scored") if result is not None else None,
            "store": f.get("report") or {},
        }
        os.makedirs("reports/output", exist_ok=True)
        with open(f"reports/output/fetch_report_{scan_mode}.json", "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=1, sort_keys=True, default=str)
            fh.write("\n")
    except Exception:  # noqa: BLE001 - diagnostics must never break a scan
        logger.warning("Could not write the fetch report", exc_info=True)


def analyse(scan_mode: str, ctx: dict, source: str) -> int:
    """Returns a process exit code (0 = fine, 1 = no data at all)."""
    _ensure_report_directories()
    bars = ctx["bars"]
    now = session.now_ist()                  # AFTER the fetch: the volume projection must match the data's age
    run_notes: list[str] = []
    fetch = ctx["fetch"]
    if ctx["kind"] == "watchlist":
        wl = ctx["watchlist"]
        source_txt = "live quotes" if fetch.get("via") == "quotes" else "live prices"
        try:
            as_of = date.fromisoformat(wl["as_of"]).strftime("%d %b").lstrip("0")
        except (KeyError, ValueError):
            as_of = str(wl.get("as_of", "last"))
        run_notes.append(f"Quick check of last night's {len(bars)}-stock watchlist ({as_of} close) with {source_txt}; "
                         f"breadth is as of that close")
        if fetch.get("via") != "quotes" and fetch.get("quote_note"):
            run_notes.append(f"Live quotes not used ({fetch['quote_note']}); candles were fetched one by one instead")
    # say so when a tenth is missing (any run) - or, in a full-market run, as soon as 5+ stocks the broker lists were not checked
    # (before 12 Nov 2026 only the tenth counted, so the scans of 4, 5 and 11 Nov that missed 17-31 stocks said nothing)
    if fetch.get("requested") and (fetch["loaded"] < 0.9 * fetch["requested"]
                                   or (ctx["kind"] == "universe" and _unchecked(fetch) >= PARTIAL_NOTE_MIN)):
        run_notes.append(_partial_note(fetch))

    # --- 1. the scoreboard: replay tracked trades on completed sessions -------------------------
    report = {"checked": 0, "events": []}
    try:
        if ctx["track_bars"]:
            report = outcomes.update_trades(ctx["track_bars"], now)
    except Exception:  # noqa: BLE001
        logger.exception("Scoreboard: could not update the tracked trades - ledger left as it was")

    # --- 2. delivery % ----------------------------------------------------------------------------
    ref = pl.reference_date(bars)
    # while the market is open nothing new is published (the day's file appears ~6-7 PM), and a BTST message is on a clock:
    # keep the refresh short there; the evening full-market run does the thorough catch-up
    dlv20, dmeta = _delivery(ref, fast=ctx["kind"] == "watchlist" or session.session_state(now) == "open")
    if dlv20 is None and ctx["kind"] == "watchlist":
        saved = (ctx["watchlist"] or {}).get("dlv20") or {}
        if saved:
            dlv20 = pd.Series(saved, dtype=float)        # last evening's values, better than none
    if dlv20 is not None:
        logger.info(f"📦 Delivery %: {dmeta.get('symbols', len(dlv20))} stocks, newest day {dmeta.get('newest', 'n/a')}")
    else:
        logger.info(f"📦 Delivery %: not used this run ({dmeta.get('reason', 'unavailable')})")

    # --- 3. selection ---------------------------------------------------------------------------------
    try:
        exclude = outcomes.active_symbols(today=session.ist_date(now))
    except Exception:  # noqa: BLE001
        logger.exception("Scoreboard: could not read the ledger for repeats")
        exclude = set()
    wl = ctx["watchlist"]
    result = pl.select_picks(
        scan_mode, bars, now=now, dlv20=dlv20, sector_map=ctx["sector_map"],
        stats=(wl["stats"] if wl else None), exclude=exclude,
        skip_symbols={config.RS_BENCHMARK}, breadth_hint=(wl["breadth"] if wl else None),
    )
    if dlv20 is None and result.used_delivery:
        result.used_delivery = False
    if session.session_state(now) == "open" and result.ref_date and result.ref_date < session.ist_date(now):
        run_notes.append(f"No price bar for today yet (market holiday?) - based on the {result.ref_date.strftime('%a %d %b')} close")
    f = result.funnel
    b50 = (result.breadth or {}).get("breadth50")
    b50_text = f"{b50:.0%}" if isinstance(b50, (int, float)) and math.isfinite(b50) else "n/a"
    logger.info(f"🔎 [{scan_mode.upper()}] funnel: {f['loaded']} loaded -> {f['scored']} scored -> {f['fresh']} fresh + "
                f"{f['primed']} primed setups -> {f['passed_quality']} in the top half by quality -> "
                f"{f['repeats']} already on the list -> {f['picks']} picks | breadth {b50_text} ({result.regime})")

    # --- the BTST snapshot log (data/snapshots.py, research only - nothing reads it back into a scan): the live afternoon run saves what each watchlist stock
    # showed and what the scan assumed about the day's volume; any later run on completed days fills in how those days really ended
    try:
        if scan_mode == "btst" and result.live:
            n_snap = snapshots.record(bars, now, result.vol_fraction, result.picks, via=str(fetch.get("via") or ""))
            logger.info(f"📸 Snapshot log: {n_snap} stocks saved at {now:%H:%M} IST (the scan assumed {result.vol_fraction:.0%} of the day's volume had traded)")
        elif not result.live and result.ref_date:
            n_snap = snapshots.complete(bars, result.ref_date)
            if n_snap:
                logger.info(f"📸 Snapshot log: {n_snap} saved snapshots completed with how their day ended")
    except Exception:  # noqa: BLE001 - a research log must never cost the scan
        logger.exception("Snapshot log: could not update it")

    # --- 4. messages and files -----------------------------------------------------------------------------
    led = None
    try:
        led = outcomes.load_ledger()
        open_rows = outcomes.open_positions(led).to_dict("records")
        # the stop list is the evening message's job: stops only change after a completed session, so in the afternoon it would repeat last night.
        # Since 2026-11-25 (at the user's request: "not required") it is the written report's job only: the Telegram message gets the same block
        # without the stop-loss list and without the record lines, and carries no footnote (the dashboard has all of it)
        tracked_block = notify.format_tracked_block(report["events"], open_rows, snapshot=(scan_mode == "swing"))
        tracked_message = notify.format_tracked_block(report["events"], open_rows, snapshot=(scan_mode == "swing"), stops=False)
        scoreboard_line = outcomes.format_scoreboard_line(led)
    except Exception:  # noqa: BLE001
        logger.exception("Scoreboard: could not summarise the ledger")
        tracked_block, tracked_message, scoreboard_line = "", "", ""

    # earlier picks whose buy-stop order is still waiting and that still rank above today's new picks (a reminder only: nothing is re-picked)
    earlier: list = []
    try:
        earlier = pl.earlier_picks(result, led)
        if earlier:
            logger.info("⭐ Earlier picks still strong: " + ", ".join(f"{e.symbol} ({e.quality_pct:.0f})" for e in earlier))
    except Exception:  # noqa: BLE001 - a reminder must never cost the scan
        logger.exception("Could not work out which earlier picks are still strong")

    # strong stocks building up just below the "about to break out" band: a watch list for the swing message (no order, nothing logged)
    building: list = []
    if scan_mode == "swing":
        try:
            building = pl.building_up(result, exclude)
            if building:
                logger.info("🔭 Building up near a breakout: " + ", ".join(f"{b.symbol} ({b.gap_pct:.1%} below)" for b in building[:10])
                            + (f" ... {len(building)} in all" if len(building) > 10 else ""))
        except Exception:  # noqa: BLE001 - a watch list must never cost the scan
            logger.exception("Could not work out which strong stocks are building up")

    try:
        outcomes.log_new_picks(result.picks, now, regime=result.regime)
    except Exception:  # noqa: BLE001
        logger.exception("Scoreboard: could not log the new picks")

    # what the whole list - today's picks included - would need of one account's capital: it is only logged now (the message's footer sentence was
    # taken out on 2026-11-25 at the user's request); the dashboard's Capital plan shows the same number
    try:
        import capital_plan                      # a plain pandas calculator at the repository root
        list_load = capital_plan.list_load(outcomes.load_ledger(), config.RISK_PER_TRADE_PCT)
        if list_load > 1.0:
            logger.info(f"💼 The whole list (bought + waiting) would need about {list_load:.0%} of one account's capital at "
                        f"{config.RISK_PER_TRADE_PCT:g}% risk per trade (half in a weak market)")
    except Exception:  # noqa: BLE001 - a log line must never cost the scan
        logger.exception("Could not work out how much capital the whole list needs")

    market_line = _market_line(ctx)
    _write_fetch_report(scan_mode, ctx, now, result)
    try:
        summary.write_scan_outputs(scan_mode, result, now, market_line=market_line, tracked_text=tracked_block,
                                   scoreboard_line=scoreboard_line, notes=run_notes, earlier=earlier, building=building)
    except Exception:  # noqa: BLE001
        logger.exception("Could not write the report files")

    # the next afternoon's BTST watchlist: only from a full-market run on a COMPLETED session
    if ctx["kind"] == "universe" and not result.live and len(result.feats) >= MIN_WATCHLIST_SAVE:
        try:
            new_wl = pl.build_watchlist(result, dlv20)
            if new_wl and save_watchlist(new_wl):
                logger.info(f"📝 Saved BTST watchlist for the next session: {len(new_wl['symbols'])} stocks (as of {new_wl['as_of']})")
                n_saved = history_cache.save(bars, new_wl["symbols"], keep=SCAN_LOOKBACK)
                logger.info(f"📝 Saved the daily candles of {n_saved} watchlist stocks for the next BTST's live-quote route")
        except Exception:  # noqa: BLE001
            logger.exception("Could not build the BTST watchlist")

    sent = notify.notify_scan(result, scan_mode, config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID, now=now,
                              market_line=market_line, tracked_block=tracked_message, notes=run_notes, earlier=earlier, building=building,
                              save_to=f"reports/output/last_message_{scan_mode}.txt")
    if not sent:
        logger.warning("The scan message was not delivered to Telegram (not configured, or the send failed) - the files have the full result")

    # the run guard only treats a run as 'done' when it actually saw most of its stocks: a scan starved by the broker
    # (the 11-of-501 case) must not stop the next scheduled or timer run from trying again
    got_most = not fetch.get("requested") or fetch["loaded"] >= MIN_COMPLETE_SHARE * fetch["requested"]
    runguard.record_run(scan_mode, now, source, len(result.picks), ok=bool(bars) and got_most, live=bool(result.live))
    return 0 if bars else 1


# --------------------------------------------------------------------------- #
# Commands
# --------------------------------------------------------------------------- #
def cmd_scan(scan_mode: str, test_limit=None, source: str | None = None) -> int:
    source = source or runguard.run_source()
    now0 = session.now_ist()
    skip, why = runguard.should_skip(scan_mode, source, now0)
    if skip:
        logger.info(f"⏭️  Skipping this {scan_mode} run: {why}")
        return 0
    try:
        store = _get_store()
    except Exception as e:  # noqa: BLE001
        _login_failed(e, f"The {scan_mode.upper()} scan")
        return 1
    ctx = fetch_phase(store, [scan_mode], test_limit, source, now0)
    return analyse(scan_mode, ctx, source)


def cmd_run_all(test_limit=None, source: str | None = None) -> int:
    source = source or runguard.run_source()
    now0 = session.now_ist()
    modes = []
    for m in ("btst", "swing"):
        skip, why = runguard.should_skip(m, source, now0)
        if skip:
            logger.info(f"⏭️  Skipping the {m} part: {why}")
        else:
            modes.append(m)
    if not modes:
        return 0
    try:
        store = _get_store()
    except Exception as e:  # noqa: BLE001
        _login_failed(e, "The scans")
        return 1
    logger.info("⚡ Central data lake: downloading the market once for both scans...")
    ctx = fetch_phase(store, ["all"] if len(modes) > 1 else modes, test_limit, source, now0)
    code = 0
    for m in modes:
        code = max(code, analyse(m, ctx, source))
    return code


def cmd_market(args=None) -> int:
    """
    On-demand market-direction readout (the "Market Direction (Manual)" workflow). No stock scan and no
    option strikes - just which way the market is leaning, sent to Telegram and printed in the run log.
    """
    from scanner.market_direction import (
        assess_market_direction, format_direction_message, fetch_index_history, to_plain_text,
    )
    try:
        store = _get_store()
    except Exception as e:  # noqa: BLE001
        logger.warning(f"Angel One login failed ({_safe(e)}) - index data will come from Yahoo Finance only")
        store = None

    nifty_df, nifty_source = fetch_index_history("Nifty 50", store)
    bank_df, bank_source = fetch_index_history("Bank Nifty", store)
    snapshot = _global_snapshot()
    direction = assess_market_direction(nifty_df, snapshot, bank_df=bank_df, nifty_source=nifty_source, bank_source=bank_source)
    message = format_direction_message(direction)
    logger.info("🧭 Market direction readout:\n" + to_plain_text(message))
    if not notify.send_telegram_message(config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID, message):
        logger.warning("The readout was not delivered to Telegram (not configured, or the send failed) - the log above has the full text")
    return 0


def cmd_options(args=None, shared_store=None) -> int:
    """Index option setups (manual only; not part of the automated run)."""
    from ai.features import build_features
    from reports.generator import daily_options_report
    from scanner.index_options import recommend_index_options

    store = shared_store if shared_store else _get_store()
    plans, checked, fetch_failures = [], 0, 0
    for index_symbol in config.INDEX_UNIVERSE:
        checked += 1
        raw_symbol = index_symbol.strip().upper()
        try:
            df = store.get_bars(_get_angelone_mapped_symbol(raw_symbol), lookback_days=250)
        except Exception:  # noqa: BLE001
            fetch_failures += 1
            continue
        if df is None or df.empty or len(df) < 100:
            continue
        plans.extend(recommend_index_options(raw_symbol, df, build_features(df, df)))

    daily_options_report(plans)
    logger.info(f"🔎 [OPTIONS] funnel: {checked} indices checked ({fetch_failures} fetch failures) -> {len(plans)} setup(s) found")
    diagnostic = ""
    if not plans:
        diagnostic = (f"Checked {checked} index(es) ({', '.join(config.INDEX_UNIVERSE)}); {fetch_failures} failed to fetch. "
                      + ("All fetches failed - check the broker connection/logs." if fetch_failures == checked and checked > 0
                         else "Data came through fine; no valid option setup met the criteria today."))
    notify.notify_option_results(plans, config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID, diagnostic=diagnostic)
    return 0


def cmd_calibrate(scan_mode: str = "swing") -> int:
    """
    Live calibration: do higher-quality picks really do better in the tracked trades? Reads the ledger only
    (no broker needed) and writes reports/output/live_scoreboard.md.
    """
    from backtest.engine import live_scoreboard_report
    path, text = live_scoreboard_report(outcomes.load_ledger(), scan_mode=None)
    logger.info("Live scoreboard report written to " + path + "\n" + text)
    return 0


def cmd_backtest(scan_mode: str = "swing", test_days: int | None = None) -> int:
    """
    Replays today's selection rule over the past on daily bars, with the same trade simulator the live scoreboard uses.
    (Price-only quality score: delivery history is not available here.)

    Settings come from the environment (the Backtest & Calibrate workflow sets them):
      TRADING_BACKTEST_SOURCE   "broker" (default: Angel One, about 3 years, not split-adjusted) or "yahoo" (Yahoo Finance, 10+ years,
                                split-adjusted, no broker needed - it never touches the broker, so it cannot disturb a scan)
      TRADING_BACKTEST_DAYS     how many of the latest sessions to replay (default 250; the Yahoo run replays everything it has)
      TRADING_BACKTEST_LOOKBACK bars to fetch per stock from the broker (default 700)
    """
    from backtest.engine import run_backtest, summarize_backtest, write_backtest_report
    source = (os.getenv("TRADING_BACKTEST_SOURCE") or "broker").strip().lower()
    test_days = int(test_days or os.getenv("TRADING_BACKTEST_DAYS") or (4000 if source == "yahoo" else 250))
    universe = _load_universe()
    note = ""
    if source == "yahoo":
        from data.yahoo_bars import fetch_yahoo_bars
        bars, rep = fetch_yahoo_bars(universe, start=os.getenv("TRADING_BACKTEST_START") or "2015-06-01")
        _ensure_report_directories()
        with open("reports/output/research_fetch_yahoo.json", "w", encoding="utf-8") as f:
            json.dump(rep, f, indent=1, ensure_ascii=False)
        note = (f"*Data: Yahoo Finance daily bars, split-adjusted, {rep.get('first_bar', '')} to {rep.get('last_bar', '')}; "
                f"{rep.get('usable', 0)} of {rep.get('asked', 0)} NIFTY 500 stocks had usable history. The universe is TODAY's NIFTY 500, "
                f"so stocks that left the index or were delisted are missing (past results look better than they would have at the time). "
                f"Price-only quality score; yahoo volume may not be split-adjusted.*")
        tag = "yahoo"
    else:
        lookback = int(os.getenv("TRADING_BACKTEST_LOOKBACK") or 700)
        store = _get_store()
        bars, info = _fetch(store, universe, lookback, None, cap_seconds=5400)
        tag = ""
    if not bars:
        logger.error("No price data was loaded - nothing to backtest")
        return 1
    trades = run_backtest(bars, scan_mode=scan_mode, test_days=test_days)
    stats = summarize_backtest(trades)
    path = write_backtest_report(trades, stats, scan_mode, n_stocks=len(bars), tag=tag, data_note=note)
    logger.info(f"Backtest report written to {path}")
    logger.info(f"Summary: {stats}")
    if source == "yahoo":
        _early_turn_up_lane(bars, scan_mode, test_days, note)
        _big_day_lane(bars, scan_mode, test_days, note)
    return 0


def _early_turn_up_lane(bars: dict, scan_mode: str, test_days: int, note: str) -> None:
    """RESEARCH (9 Nov 2026, backtest/turn_up_study.py): the early turn-up lane replayed on the same bars with the same trade plan, written to its own file
    (backtest_<mode>_turnup_yahoo_<date>_trades.csv), so the shipped file and every study made on it stay exactly as they were. A failure here is logged and
    never fails the run: the shipped replay above is already saved."""
    try:
        from backtest import turn_up_study
        from backtest.engine import run_backtest, summarize_backtest, write_backtest_report
        lane = run_backtest(bars, scan_mode=scan_mode, test_days=test_days, candidates_fn=turn_up_study.candidates)
        path = write_backtest_report(lane, summarize_backtest(lane), scan_mode, n_stocks=len(bars), tag="turnup_yahoo", data_note=note)
        logger.info(f"Early turn-up lane report written to {path}")
    except Exception:  # noqa: BLE001 - research only
        logger.warning("The early turn-up lane could not be replayed", exc_info=True)


def _big_day_lane(bars: dict, scan_mode: str, test_days: int, note: str) -> None:
    """RESEARCH (2 Dec 2026, backtest/big_day_study.py): the big-volume days the quality gate drops, replayed on the same bars with the same trade plan and written to their
    own file (backtest_<mode>_bigday_yahoo_<date>_trades.csv, setups named big_fresh / big_primed), so the shipped file and every study made on it stay exactly as they were.
    A failure here is logged and never fails the run: the shipped replay above is already saved."""
    try:
        from backtest import big_day_study
        from backtest.engine import run_backtest, summarize_backtest, write_backtest_report
        lane = big_day_study.label(run_backtest(bars, scan_mode=scan_mode, test_days=test_days, candidates_fn=big_day_study.candidates))
        path = write_backtest_report(lane, summarize_backtest(lane), scan_mode, n_stocks=len(bars), tag="bigday_yahoo", data_note=note)
        logger.info(f"Big-day lane report written to {path}")
    except Exception:  # noqa: BLE001 - research only
        logger.warning("The big-day lane could not be replayed", exc_info=True)


# --------------------------------------------------------------------------- #
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["scan_btst", "scan_swing", "market", "options", "run_all", "calibrate", "backtest"])
    parser.add_argument("--test-limit", dest="test_limit", default=os.getenv("TRADING_TEST_LIMIT") or None,
                        help="Limit scan to N symbols for testing")
    parser.add_argument("--calibrate-mode", dest="calibrate_mode", default="swing", choices=["btst", "swing"],
                        help="Which scan mode's history to calibrate/backtest")
    parser.add_argument("--source", default=None, choices=["schedule", "timer", "manual"],
                        help="Where this run came from (default: env TRADING_RUN_SOURCE, else manual)")
    args = parser.parse_args(argv)
    _install_log_scrubbing()

    try:
        if args.command == "scan_btst":
            return cmd_scan("btst", args.test_limit, args.source)
        if args.command == "scan_swing":
            return cmd_scan("swing", args.test_limit, args.source)
        if args.command == "run_all":
            return cmd_run_all(args.test_limit, args.source)
        if args.command == "market":
            return cmd_market(args)
        if args.command == "options":
            return cmd_options(args)
        if args.command == "calibrate":
            return cmd_calibrate(args.calibrate_mode)
        if args.command == "backtest":
            return cmd_backtest(args.calibrate_mode)
    except Exception as e:  # noqa: BLE001 - the last line of defence: say so, loudly, instead of failing silently
        logger.exception(f"{args.command} failed")
        if args.command in ("scan_btst", "scan_swing", "run_all"):
            _alert(f"⚠️ The {args.command.replace('scan_', '').upper()} scan failed: {type(e).__name__}: {_safe(e)[:300]}. "
                   f"See the run log in GitHub Actions.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
