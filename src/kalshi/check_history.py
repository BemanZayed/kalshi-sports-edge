import json
from datetime import datetime, timezone
from pathlib import Path

RAW = Path(__file__).resolve().parents[2] / "data" / "raw" / "kalshi" / "history"


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M")


print("CANDLES")
for p in sorted((RAW / "candles").glob("*.json"))[:12]:
    d = json.loads(p.read_text(encoding="utf-8"))
    c = d["payload"].get("candlesticks") or []
    span = f"{iso(c[0]['end_period_ts'])} -> {iso(c[-1]['end_period_ts'])}" if c else "EMPTY"
    print(p.stem, d["tier"], len(c), span)

print("\nMILESTONES")
for p in sorted((RAW / "milestones").glob("*.json")):
    d = json.loads(p.read_text(encoding="utf-8"))
    ms = d["payload"].get("milestones") or []
    hit = [m for m in ms if m.get("details", {}).get("main_game_event_ticker") == p.stem]
    print(p.stem, len(ms), hit[0]["start_date"] if hit else "NO MATCH")