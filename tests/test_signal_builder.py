import pandas as pd
from src.kalshi.model_interface import validate_signal_row

def test_buy_yes_edge_passes():
    row = {
        "signal_id": "s1", "source_run_id": "r1", "article_id": "a1",
        "event_ticker": "E1", "market_ticker": "M1", "outcome_role": "home",
        "model_probability": 0.60, "market_implied_probability": 0.50,
        "estimated_edge": 0.10, "entry_price": 0.50, "action": "buy_yes",
        "preview_published_utc": "2026-01-01T00:00:00Z",
        "price_snapshot_utc": "2026-01-01T00:00:00Z",
        "fee_per_contract": 0.0, "model_version": "v1", "features_version": "f1",
        "created_at_utc": "2026-01-01T00:00:00Z",
    }
    valid, reasons = validate_signal_row(row, 0.01, 0.99, 0.03)
    assert valid, reasons

def test_buy_no_edge_passes():
    row = {
        "signal_id": "s2", "source_run_id": "r1", "article_id": "a1",
        "event_ticker": "E1", "market_ticker": "M1", "outcome_role": "away",
        "model_probability": 0.40, "market_implied_probability": 0.50,
        "estimated_edge": 0.10, "entry_price": 0.50, "action": "buy_no",
        "preview_published_utc": "2026-01-01T00:00:00Z",
        "price_snapshot_utc": "2026-01-01T00:00:00Z",
        "fee_per_contract": 0.0, "model_version": "v1", "features_version": "f1",
        "created_at_utc": "2026-01-01T00:00:00Z",
    }
    valid, reasons = validate_signal_row(row, 0.01, 0.99, 0.03)
    assert valid, reasons

def test_buy_no_wrong_edge_fails():
    row = {
        "signal_id": "s3", "source_run_id": "r1", "article_id": "a1",
        "event_ticker": "E1", "market_ticker": "M1", "outcome_role": "draw",
        "model_probability": 0.60, "market_implied_probability": 0.50,
        "estimated_edge": 0.10, "entry_price": 0.50, "action": "buy_no",
        "preview_published_utc": "2026-01-01T00:00:00Z",
        "price_snapshot_utc": "2026-01-01T00:00:00Z",
        "fee_per_contract": 0.0, "model_version": "v1", "features_version": "f1",
        "created_at_utc": "2026-01-01T00:00:00Z",
    }
    valid, reasons = validate_signal_row(row, 0.01, 0.99, 0.03)
    assert not valid
    assert "estimated_edge_mismatch" in reasons