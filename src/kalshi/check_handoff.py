from pathlib import Path
import pandas as pd

H = Path("data/processed/history")
REQUESTED_MARKETS = ["event_ticker", "market_ticker", "series_ticker", "outcome_role",
                     "outcome_name", "kickoff_utc", "open_time_utc", "close_time_utc", "result"]
REQUESTED_HOURLY = ["market_ticker", "end_period_utc", "yes_bid_close", "yes_ask_close",
                    "price_close", "volume", "open_interest"]

for sport in ["football", "tennis"]:
    print(f"\n===== {sport.upper()} =====")
    mpath, hpath = H / f"kalshi_markets_{sport}.csv", H / f"kalshi_hourly_{sport}.csv"
    m = pd.read_csv(mpath)
    hcols = list(pd.read_csv(hpath, nrows=0).columns)

    print("markets header:", list(m.columns))
    print("  missing vs requested:", [c for c in REQUESTED_MARKETS if c not in m.columns])
    print("  extra columns:", [c for c in m.columns if c not in REQUESTED_MARKETS])
    print("hourly header:", hcols)
    print("  missing vs requested:", [c for c in REQUESTED_HOURLY if c not in hcols])
    print("  extra columns:", [c for c in hcols if c not in REQUESTED_HOURLY])

    k = pd.to_datetime(m["kickoff_utc"], utc=True, errors="coerce")
    print("markets:", len(m), "| events:", m["event_ticker"].nunique())
    print("kickoff first:", k.min(), "| last:", k.max(), "| unparseable:", int(k.isna().sum()))
    print("by month:\n", k.dt.strftime("%Y-%m").value_counts().sort_index().to_string())

    h = pd.read_csv(hpath, usecols=["market_ticker"])
    counts = h["market_ticker"].value_counts()
    empty = m[~m["market_ticker"].isin(counts.index)]
    print("markets with zero hourly rows:", len(empty))
    cols = [c for c in ["event_ticker", "market_ticker", "kickoff_utc", "open_time", "close_time",
                        "open_time_utc", "close_time_utc", "result"] if c in empty.columns]
    print(empty[cols].to_string(index=False))