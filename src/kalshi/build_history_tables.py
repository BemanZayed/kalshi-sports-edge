import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "kalshi" / "history"
OUT = ROOT / "data" / "processed" / "history"

SPORT = {s: "football" for s in [
    "KXEPLGAME", "KXEFLCHAMPIONSHIPGAME", "KXBUNDESLIGAGAME",
    "KXLALIGAGAME", "KXSERIEAGAME", "KXLIGUE1GAME"]}
SPORT.update({"KXATPMATCH": "tennis", "KXWTAMATCH": "tennis"})
KEEP_FROM = {"football": "2025-07-01T00:00:00Z", "tennis": "2026-01-01T00:00:00Z"}
MONTHS = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}

MARKET_COLS = [
    "event_ticker", "market_ticker", "series_ticker", "sport", "tier", "outcome_role",
    "outcome_name", "game_title", "kickoff_utc", "kickoff_source",
    "open_time_utc", "close_time_utc", "result"]
HOURLY_COLS = [
    "market_ticker", "end_period_utc", "yes_bid_close", "yes_ask_close", "price_close",
    "volume", "open_interest", "spread", "mid", "has_quote",
    "minutes_to_kickoff", "pre_kickoff"]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def parse_dt(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def num(block, name):
    if not block:
        return None
    value = block.get(f"{name}_dollars", block.get(name))
    return None if value in (None, "") else float(value)


def ticker_date(event_ticker):
    part = event_ticker.split("-")[1]
    return datetime(2000 + int(part[:2]), MONTHS[part[2:5]], int(part[5:7])).date()


def load_markets():
    markets = {}
    for path in sorted((RAW / "markets").glob("*.json")):
        series, tier, _ = path.stem.rsplit("_", 2)
        sport = SPORT.get(series)
        if not sport:
            continue
        for m in read(path)["payload"].get("markets") or []:
            if m.get("result") not in ("yes", "no"):
                continue
            if not m.get("event_ticker", "").startswith(series):
                continue
            if m["close_time"] < KEEP_FROM[sport]:
                continue
            markets[m["ticker"]] = (m, series, sport, tier)
    return markets


def find_milestone(event_ticker):
    path = RAW / "milestones" / f"{event_ticker}.json"
    if not path.exists():
        return None
    part = event_ticker.split("-")[1]
    ticker_date = datetime(2000 + int(part[:2]), MONTHS[part[2:5]], int(part[5:7])).date()
    candidates = []
    for ms in read(path)["payload"].get("milestones") or []:
        details = ms.get("details") or {}
        tickers = (ms.get("primary_event_tickers") or []) + (ms.get("related_event_tickers") or [])
        if event_ticker not in tickers and details.get("main_game_event_ticker") != event_ticker:
            continue
        start = ms.get("start_date")
        if not start:
            continue
        gap = abs((parse_dt(start).date() - ticker_date).days)
        candidates.append((gap, start, ms))
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0])
    return candidates[0][2]


def outcome_role(sport, market, ms):
    details = (ms or {}).get("details") or {}
    strike = market.get("custom_strike") or {}
    if sport == "football":
        cid = strike.get("soccer_team")
        pairs = [("home", details.get("home_team_id")),
                 ("away", details.get("away_team_id")),
                 ("draw", details.get("tie_id"))]
    else:
        cid = strike.get("tennis_competitor")
        pairs = [("player_1", details.get("first_competitor_id")),
                 ("player_2", details.get("second_competitor_id"))]
    for role, ident in pairs:
        if cid and cid == ident:
            return role
    return "unmapped"


def kickoff(sport, event_ticker, ms):
    if not ms:
        return "", "missing"
    start = ms.get("start_date")
    if not start:
        return "", "missing"
    part = event_ticker.split("-")[1]
    ticker_date = datetime(2000 + int(part[:2]), MONTHS[part[2:5]], int(part[5:7])).date()
    gap = abs((parse_dt(start).date() - ticker_date).days)
    if gap > 1:
        return start, "milestone_rescheduled"
    return start, "milestone"


def write_sport(sport, markets, stats):
    kick_sources, roles_by_event, kick_cache = {}, {}, {}
    suffix = "football" if sport == "football" else "tennis"
    events = {}
    for ticker, (m, series, sp, tier) in markets.items():
        if sp != sport:
            continue
        events.setdefault(m["event_ticker"], []).append(ticker)

    valid_events, excluded = [], 0
    for ev, tickers in events.items():
        ms = find_milestone(ev)
        kick_utc, kick_src = kickoff(sport, ev, ms) if ms else ("", "missing")
        roles = [outcome_role(sport, markets[t][0], ms) for t in tickers]
        if kick_src == "missing" or "unmapped" in roles:
            excluded += 1
            continue
        valid_events.append((ev, tickers, ms, kick_utc, kick_src))
        kick_sources[kick_src] = kick_sources.get(kick_src, 0) + 1
    stats[sport]["events_excluded"] = excluded

    with open(OUT / f"kalshi_markets_{suffix}.csv", "w", newline="", encoding="utf-8") as fm, \
         open(OUT / f"kalshi_hourly_{suffix}.csv", "w", newline="", encoding="utf-8") as fh:
        wm, wh = csv.writer(fm), csv.writer(fh)
        wm.writerow(MARKET_COLS)
        wh.writerow(HOURLY_COLS)
        for ev, tickers, ms, kick_utc, kick_src in sorted(valid_events):
            for t in tickers:
                m, series, sp, tier = markets[t]
                candle_path = RAW / "candles" / f"{t}.json"
                if not candle_path.exists():
                    stats[sport]["no_candle_file"] += 1
                    continue
                role = outcome_role(sport, m, ms)
                roles_by_event.setdefault(ev, []).append(role)
                wm.writerow([ev, t, series, sp, tier, role,
                             m.get("yes_sub_title", ""), (ms or {}).get("title", ""),
                             kick_utc, kick_src, m["open_time"], m["close_time"], m["result"]])
                stats[sport]["markets_written"] += 1
                kick_dt = parse_dt(kick_utc) if kick_utc else None
                candles = read(candle_path)["payload"].get("candlesticks") or []
                if not candles:
                    stats[sport]["no_candles"] += 1
                seen = set()
                for c in sorted(candles, key=lambda x: x["end_period_ts"]):
                    ts = c["end_period_ts"]
                    if ts in seen:
                        stats[sport]["duplicate_rows"] += 1
                        continue
                    seen.add(ts)
                    bid, ask = num(c.get("yes_bid"), "close"), num(c.get("yes_ask"), "close")
                    price = num(c.get("price"), "close")
                    volume = c.get("volume_fp", c.get("volume"))
                    oi = c.get("open_interest_fp", c.get("open_interest"))
                    has_quote = bid is not None and ask is not None and 0 < bid <= ask < 1
                    if bid is not None and ask is not None and bid > ask:
                        stats[sport]["bid_above_ask"] += 1
                    if not has_quote:
                        stats[sport]["rows_without_quote"] += 1
                    spread = round(ask - bid, 4) if bid is not None and ask is not None else ""
                    mid = round((ask + bid) / 2, 4) if bid is not None and ask is not None else ""
                    end_dt = datetime.fromtimestamp(ts, timezone.utc)
                    mtk = round((kick_dt - end_dt).total_seconds() / 60) if kick_dt else ""
                    pre = (end_dt <= kick_dt) if kick_dt else ""
                    wh.writerow([t, iso(ts), "" if bid is None else bid,
                                 "" if ask is None else ask, "" if price is None else price,
                                 volume, oi, spread, mid, has_quote, mtk, pre])
                    stats[sport]["rows"] += 1
    expected = ["home", "away", "draw"] if sport == "football" else ["player_1", "player_2"]
    bad = [e for e, r in roles_by_event.items() if sorted(r) != sorted(expected)]
    unmapped = sum(r.count("unmapped") for r in roles_by_event.values())
    print(f"\n{sport.upper()} STATS", json.dumps(stats[sport], indent=2))
    print(f"{sport} kickoff sources:", kick_sources)
    print(f"{sport} events excluded (missing kickoff or unmapped role):", excluded)
    print(f"{sport} events without exactly {expected}:", len(bad))
    print(f"{sport} unmapped roles:", unmapped)
    return len(bad) + unmapped

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    markets = load_markets()
    print("Settled markets in window:", len(markets))
    stats = {s: {"markets_written": 0, "no_candle_file": 0, "no_candles": 0, "rows": 0,
                 "duplicate_rows": 0, "bid_above_ask": 0, "rows_without_quote": 0}
             for s in ("football", "tennis")}
    problems = 0
    for sport in ("football", "tennis"):
        problems += write_sport(sport, markets, stats)
    print("\nVALIDATION", "PASSED" if problems == 0 else f"NEEDS REVIEW ({problems} issues)")
    sys.exit(0 if problems == 0 else 1)


if __name__ == "__main__":
    main()