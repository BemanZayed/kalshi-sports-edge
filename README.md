# Kalshi Sports Edge

Kalshi Sports Edge is a research project for collecting Kalshi sports-market
data, building a research calendar, auditing candidate markets, and preparing
a paper-trading engine for future integration with a separate sports-modeling
project.

**This project is for research and paper trading only. It does not place real
orders, use real money, or send orders to Kalshi Demo.**

## Current status

| Component | Status |
|---|---|
| Kalshi event and market collection | Working |
| Research calendar builder | Working |
| Market snapshot processing | Working |
| Candidate-market audit | Working |
| Historical dataset (football + tennis) | Working |
| Paper-trading engine | Built, but inactive |
| Model integration | Not connected yet |
| Mock positions | Zero |
| Real orders | Permanently disabled |
| Dashboard | Working |

The paper-trading engine is intentionally inactive. It cannot create even mock
positions until the modeling project is integrated and position creation is
explicitly enabled.

## Safety rules

The following settings are enforced in `config/simulator.json`:

```json
"paper_trading_only": true,
"allow_real_orders": false
```

The integration safety gate is also disabled:

```json
"integration": {
  "enabled": false,
  "allow_position_creation": false
}
```

This means:

- No real Kalshi orders are sent.
- No Kalshi Demo orders are sent.
- No real money is used.
- No mock positions are created.
- No portfolio cash is deducted.
- No match results are assumed.
- No positions are settled automatically.

Do not enable `allow_real_orders` under any circumstances. This project is
designed for research and paper trading only.

## Project goal

The long-term goal is to combine:

1. Kalshi market data
2. Scraped historical results and fixtures
3. Team and player features
4. Odds and other external market data
5. Probability models
6. A paper-trading engine
7. A dashboard for monitoring research and simulated portfolios

The modeling project will eventually produce probability estimates and trading
signals. The Kalshi project will validate those signals against available
markets and, only after explicit approval, create mock paper positions.

```text
Kalshi market snapshots
        +
Scraped results / features / odds
        |
        v
Match Kalshi events to real fixtures
        |
        v
Build features and estimate probabilities
        |
        v
Compare model probability with Kalshi implied probability
        |
        v
Create validated model signals
        |
        v
Paper engine evaluates signals
        |
        v
Mock positions may be created only after explicit approval
        |
        v
Actual results settle mock positions
        |
        v
Research reports and dashboard
```

## Repository structure

```text
kalshi-sports-edge/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   ├── pipeline.json
│   └── simulator.json
├── scripts/
│   ├── add_integration_config.py
│   ├── archive_legacy_files.py
│   └── run_kalshi_collection.bat
├── src/
│   ├── kalshi/
│   │   ├── collect_events.py
│   │   ├── build_research_calendar.py
│   │   ├── pipeline_config.py
│   │   ├── simulator_state.py
│   │   ├── simulator_candidate_audit.py
│   │   ├── model_interface.py
│   │   ├── signal_builder.py
│   │   ├── paper_engine.py
│   │   └── dashboard.py
│   ├── fixtures/
│   └── tennis/
├── tests/
├── data/
│   ├── raw/                 # local only; not committed
│   ├── processed/           # local only; not committed
│   └── integration/         # local only; not committed
├── archive/                 # local only; not committed
├── backups/                 # local only; not committed
└── logs/                    # local only; not committed
```

## Running commands

All commands use relative paths and `python -m` so they work on any machine.
Run them from the project root:

```bat
python -m src.kalshi.collect_events
python -m src.kalshi.build_research_calendar
python -m src.kalshi.simulator_candidate_audit
python -m src.kalshi.signal_builder
python -m src.kalshi.paper_engine
python -m src.kalshi.dashboard
```

Or use the batch script:

```bat
scripts\run_kalshi_collection.bat
```

## Kalshi collection

The collector requests selected football and tennis event series from Kalshi
and saves the raw API responses locally.

```bat
python -m src.kalshi.collect_events
```

Raw responses are saved under:

```text
data/raw/kalshi/event_runs/<run_id>/
```

Each run has its own folder and a `manifest.json` file. Raw collection history
is preserved. Do not delete or overwrite old raw run folders.

The collector uses the settings in:

```text
config/pipeline.json
```

These settings include the selected series, request delay, page limit, timeout,
retry behavior, and research window.

## Research calendar

After a collection run, build the processed research calendar:

```bat
python -m src.kalshi.build_research_calendar
```

This creates files such as:

```text
data/processed/kalshi_events_clean.csv
data/processed/kalshi_market_snapshots.csv
data/processed/kalshi_calendar_candidates.csv
data/processed/kalshi_calendar_market_snapshots.csv
data/processed/kalshi_calendar_settings.json
data/processed/kalshi_schedule_review.csv
```

Important: the processed calendar files are overwritten by each new calendar
build. They are working files, not a historical archive. The raw run folders
preserve the original observations.

The current calendar uses a rolling 14-day window in the Europe/Amsterdam
timezone. Schedules come from Kalshi milestones and are not independently
verified.

## Candidate audit

The candidate audit is read-only. It evaluates market snapshots against
strategy rules such as price range, spread, volume, open interest, and schedule
window.

```bat
python -m src.kalshi.simulator_candidate_audit
```

Outputs are saved under:

```text
data/processed/simulator/
```

The audit does not create positions, deduct cash, or contact Kalshi.

## Paper-trading engine

The paper engine is integration-ready but inactive.

It is designed to receive signals from the modeling project later. It does not
select trades by itself from price-based candidate files.

The modeling project will write signals to:

```text
data/integration/model_signals.csv
```

Each signal should contain:

```text
signal_id
source_run_id
article_id
event_ticker
market_ticker
outcome_role
model_probability
market_implied_probability
estimated_edge
entry_price
action
preview_published_utc
price_snapshot_utc
fee_per_contract
model_version
features_version
created_at_utc
```

Edge is computed from the side being bought:

- `buy_yes`: `estimated_edge = model_probability - market_implied_probability`
- `buy_no`: `estimated_edge = market_implied_probability - model_probability`

A signal passes validation only if `estimated_edge >= 0.03` (the configured
minimum edge).

The signal builder validates the signal file:

```bat
python -m src.kalshi.signal_builder
```

The paper engine performs a dry run:

```bat
python -m src.kalshi.paper_engine
```

While integration is disabled, both commands refuse to process signals or
create positions.

## Integration status

The modeling integration is not complete.

We are waiting for the modeling project to provide:

- Historical match results
- Fixture-level features
- Team and player features
- Odds or external market data, if available
- Probability estimates for football and tennis outcomes
- A reliable way to match real fixtures to Kalshi events
- Model version and feature-version metadata

The Kalshi project currently provides market snapshots, event schedules,
outcome-role mapping, liquidity fields, and a paper-trading engine.

No mock positions should be created until these inputs are connected and
reviewed.

## Football-Data token

This token is only needed for the live collector and research calendar. It is not required for the historical Kalshi dataset (src/kalshi/history.py and src/kalshi/build_history_tables.py), which uses only Kalshi's public API.

The project uses a Football-Data API token for fixture and results data.

The token is stored locally at:

```text
config/football_data_token.txt
```

This file is excluded from Git by `.gitignore`:

```gitignore
config/football_data_token.txt
```

Never commit, share, email, screenshot, or paste this token into a repository,
Slack message, issue, or chat.

If a teammate needs access to Football-Data, they should create their own
account and token. Do not share one token across the team.

If a token is accidentally committed, revoke it immediately and create a new
one.

## Dashboard

```bat
python -m src.kalshi.dashboard
```

The dashboard shows:

- Kalshi source run and research window
- Event and market-snapshot counts
- Integration status
- Signal availability
- Portfolio cash, exposure, and open positions
- Clear warnings that no real orders are allowed

The dashboard reads local files only. It does not contact Kalshi or create
positions.

## Teammate workflow

1. Install Python 3.11 or newer.
2. Create or use the `kalshi-sports-edge` Anaconda environment.
3. Install dependencies:

```bat
pip install -r requirements.txt
```

4. Review `config/pipeline.json` and `config/simulator.json`.
5. Run the dashboard first:

```bat
python -m src.kalshi.dashboard
```

6. Do not run the collector unnecessarily; it creates a new raw run folder.
7. Do not enable integration or position creation without team review.
8. Do not commit raw data, generated CSV files, logs, backups, or tokens.
9. Do not send real orders. The project is paper-trading only.

## Sample data

Small reference samples are included in:

```text
data/samples/
```

They help teammates understand the structure of the processed Kalshi data
without committing the full regenerated dataset.

The samples include:

- Event samples
- Market-snapshot samples
- Calendar-candidate samples
- Candidate-audit samples
- Selected-candidate samples
- Calendar settings

See:

```text
data/samples/README.md
```

and:

```text
docs/data_dictionary.md
```

The full processed data remains local and is excluded from Git because it is
overwritten by each calendar build.

## Data handling

The following folders and files are local-only and excluded from Git:

```text
data/raw/
data/processed/
data/integration/
archive/
backups/
logs/
config/football_data_token.txt
```

The repository should contain code, configuration, documentation, and tests—not
large datasets or credentials.

## Cleanup policy

Old inspection scripts, exploratory outputs, and superseded research files were
moved to:

```text
archive/
```

They were not deleted. The archive manifest is:

```text
archive/archive_manifest.json
```

Raw API responses in `data/raw/` were not moved or modified.

## Historical Kalshi dataset

A separate historical dataset was built for backtesting and research. It
contains market-level metadata and hourly price candles for selected football
and tennis series.

### Getting the data

The CSVs are not stored in Git. Download `kalshi_history_csvs.zip` from the
[v1.0.0-history release](https://github.com/BemanZayed/kalshi-sports-edge/releases/tag/v1.0.0-history)
and unzip it into `data/processed/history/`.

### Series covered

Football:

- `KXEPLGAME` (Premier League)
- `KXEFLCHAMPIONSHIPGAME` (EFL Championship)
- `KXBUNDESLIGAGAME` (Bundesliga)
- `KXLALIGAGAME` (La Liga)
- `KXSERIEAGAME` (Serie A)
- `KXLIGUE1GAME` (Ligue 1)

Tennis:

- `KXATPMATCH` (ATP)
- `KXWTAMATCH` (WTA)

### Date windows

- Football: markets from 2025-07-01 onward. This covers the full 2025/26
  season (which began in August 2025) plus the 2026/27 season to date.
- Tennis: markets from 2026-01-01 onward, matching the requested analysis
  window.

Actual kickoff ranges in the processed files: football 2025-08-15 to
2026-11-29 (about 2,169 matches in 2025/26 and about 801 in 2026/27 to date);
tennis 2026-01-02 to 2026-11-22.

Raw tennis data was downloaded from 2025-01-01 onward, so earlier tennis
history is already stored locally in `data/raw/kalshi/history/` if it is ever
needed. The processed tennis CSVs currently use the 2026 window only.

### Output files

The historical dataset produces four CSV files under
`data/processed/history/`:

- `kalshi_markets_football.csv` — one row per market
- `kalshi_hourly_football.csv` — one row per hourly candle per market
- `kalshi_markets_tennis.csv` — one row per market
- `kalshi_hourly_tennis.csv` — one row per hourly candle per market

Market files contain event ticker, market ticker, series, sport, tier,
outcome role, competitor names, kickoff time and source, open/close times,
and final result.

Hourly files contain the market ticker, candle end timestamp, best bid, best
ask, last trade price, volume, open interest, spread, mid, a
`has_quote` flag, minutes to kickoff, and a `pre_kickoff` flag.

Hourly files include candles after kickoff. Filter `pre_kickoff = true` for the
market-open-to-kickoff window.

### How the data was collected

The downloader (`src/kalshi/history.py`) requested settled markets from the
selected series, then downloaded the milestone and hourly-candle files for
each market. Raw JSON responses are stored under:

```text
data/raw/kalshi/history/
```

The downloader supports resume, retries, and atomic writes. In the completed
run it downloaded 2,970 events with zero errors.

### How the data was cleaned

The builder (`src/kalshi/build_history_tables.py`) joined markets to their
milestone files and candle files, then applied the following checks:

- Every market has a candle file.
- Every candle file has at least one candle (with a small number of known
  exceptions noted below).
- No duplicate hourly rows per market.
- No crossed quotes (bid never above ask).
- Every football event has exactly `home`, `away`, and `draw` roles.
- Every tennis event has exactly `player_1` and `player_2` roles.
- Kickoff times are taken from Kalshi milestones, labelled either
  `milestone` or `milestone_rescheduled`.
- Markets with no quotes in a given hour are kept but flagged with
  `has_quote = false`.

For any timestamp, the candle used is the last one at or before that
timestamp, so there is no lookahead bias in downstream analysis.

### Known caveats

- Football has 4,485 hourly rows and tennis has 3,282 with no bid or ask
  (`has_quote = false`). Use `has_quote` to filter them if you need a quote.
- Four tennis markets (two WTA events on 2026-10-21: `KXWTAMATCH-26OCT21QURALK`
  and `KXWTAMATCH-26OCT21SAGALD`) have no hourly rows. Both matches were played and
  settled, but the markets opened about 2 minutes before kickoff and closed
  within an hour, so no hourly candle exists. They are kept in the markets file.
- Eight tennis events were excluded from the processed CSVs: six ATP events
  with no milestone data (12 markets) and two WTA events with a strike ID
  mismatch (4 markets). These are excluded rather than flagged so the
  remaining dataset is fully clean.

### Final counts

| Sport | Markets | Hourly rows | Events excluded | Issues |
|---|---|---|---|---|
| Football | 8,910 | 1,760,151 | 0 | None |
| Tennis | 15,478 | 546,549 | 8 | 4 markets with no candles |

Validation passed for both sports: no duplicates, no crossed quotes, no
missing candle files, and correct role counts for every included event.

## Next steps

1. Port the downloader and builder into the team repo as `pvb/kalshi.py`
   (`python -m pvb kalshi`).
2. Connect the modeling project through `data/integration/model_signals.csv`.
3. Validate signals with the signal builder.
4. Run the paper engine in dry-run mode.
5. Only after team review, enable mock-position creation.
6. Build a separate settlement process using verified actual results.