import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "kalshi" / "history"

BASE = "https://external-api.kalshi.com/trade-api/v2"
DELAY = 0.3

FOOTBALL = [
    "KXEPLGAME", "KXEFLCHAMPIONSHIPGAME", "KXBUNDESLIGAGAME",
    "KXLALIGAGAME", "KXSERIEAGAME", "KXLIGUE1GAME",
]
TENNIS = ["KXATPMATCH", "KXWTAMATCH"]
KEEP_FROM = {"football": "2025-07-01T00:00:00Z", "tennis": "2025-01-01T00:00:00Z"}

def now():
    return datetime.now(timezone.utc).isoformat()


def to_ts(value):
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def get(session, path, params=None):
    r = None
    for attempt in range(6):
        time.sleep(DELAY)
        try:
            r = session.get(BASE + path, params=params, timeout=60)
        except requests.exceptions.RequestException as error:
            print(f"  network error, retry {attempt + 1}/6: {type(error).__name__}")
            time.sleep(min(2 ** attempt * 2, 60))
            continue
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(2 ** attempt)
            continue
        return r
    if r is None:
        raise RuntimeError(f"Network failed after retries: {path}")
    return r


def list_markets(session, series, tier):
    path = "/historical/markets" if tier == "historical" else "/markets"
    params = {"series_ticker": series, "limit": 200}
    if tier == "live":
        params["status"] = "settled"
    out, seen = [], set()
    for page in range(1, 101):
        r = get(session, path, params)
        r.raise_for_status()
        payload = r.json()
        save(RAW / "markets" / f"{series}_{tier}_{page:03d}.json",
             {"collected_at_utc": now(), "request_url": r.url, "payload": payload})
        for m in payload.get("markets") or []:
            if m.get("event_ticker", "").startswith(series) and m.get("result") in ("yes", "no"):
                m["_tier"] = tier
                out.append(m)
        cursor = payload.get("cursor")
        if not cursor or cursor in seen:
            break
        seen.add(cursor)
        params["cursor"] = cursor
    print(f"{series} | {tier} | {len(out)} settled markets")
    return out


def fetch_milestone(session, event_ticker):
    path = RAW / "milestones" / f"{event_ticker}.json"
    if path.exists():
        return
    r = get(session, "/milestones", {"related_event_ticker": event_ticker, "limit": 3})
    if r.status_code != 200:
        print("  MILESTONE ERROR", event_ticker, r.status_code, r.text[:200])
        return
    save(path, {"collected_at_utc": now(), "request_url": r.url,
                "http_status": 200, "payload": r.json()})


def fetch_candles(session, market, interval):
    ticker, tier = market["ticker"], market["_tier"]
    path = RAW / "candles" / f"{ticker}.json"
    if path.exists():
        return True
    if tier == "historical":
        url = f"/historical/markets/{ticker}/candlesticks"
    else:
        series = market["event_ticker"].split("-")[0]
        url = f"/series/{series}/markets/{ticker}/candlesticks"
    params = {"start_ts": to_ts(market["open_time"]),
              "end_ts": to_ts(market["close_time"]),
              "period_interval": interval}
    r = get(session, url, params)
    if r.status_code != 200:
        print("  ERROR", ticker, r.status_code, r.text[:200])
        return False
    save(path, {"collected_at_utc": now(), "tier": tier, "ticker": ticker,
                "request_url": r.url, "http_status": 200,
                "period_interval": interval, "payload": r.json()})
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--series", nargs="*")
    ap.add_argument("--limit-events", type=int, help="per tier, for tests")
    ap.add_argument("--interval", type=int, default=60, choices=[1, 60, 1440])
    args = ap.parse_args()

    plan = [(s, "football") for s in FOOTBALL] + [(s, "tennis") for s in TENNIS]
    if args.series:
        plan = [p for p in plan if p[0] in args.series]

    events, errors = {}, []
    with requests.Session() as s:
        for series, sport in plan:
            for tier in ("historical", "live"):
                for m in list_markets(s, series, tier):
                    if m["close_time"] < KEEP_FROM[sport]:
                        continue
                    ev = events.setdefault(
                        m["event_ticker"], {"sport": sport, "tier": tier, "markets": []})
                    ev["markets"].append(m)

        chosen, per_tier = [], {}
        for ticker in sorted(events):
            tier = events[ticker]["tier"]
            if args.limit_events and per_tier.get(tier, 0) >= args.limit_events:
                continue
            per_tier[tier] = per_tier.get(tier, 0) + 1
            chosen.append(ticker)
        print(f"\nEvents selected: {len(chosen)} {per_tier}")

        for i, ticker in enumerate(chosen, 1):
            ev = events[ticker]
            fetch_milestone(s, ticker)
            for m in ev["markets"]:
                if not fetch_candles(s, m, args.interval):
                    errors.append(m["ticker"])
            if i % 25 == 0 or i == len(chosen):
                print(f"{i}/{len(chosen)} events | errors so far: {len(errors)}")

    save(RAW / "run_summary.json", {
        "finished_at_utc": now(), "events": len(chosen),
        "per_tier": per_tier, "interval": args.interval, "errors": errors})
    print("\nDONE. Errors:", len(errors))


if __name__ == "__main__":
    main()