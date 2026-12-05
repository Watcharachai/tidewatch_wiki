# Model v3 source collection

Fetching and data assembly only. No feature selection, new lag engineering, fitting or model evaluation.

## Dataset

`Dataset_X_y_v3.csv.gz` contains 42,803 rows and 149 columns. The 65 original v2.1 columns, timestamps, eligibility flags, targets and structural baselines are preserved. 84 new fields are prefixed `v3_`. Use the original eligibility flag and later define the time split before fitting transformations. Availability timestamps and age fields are metadata, not automatic model inputs.

The original decision period is 2025-01-01 through 2026-11-07 in Bangkok. Sources include 40 days of earlier history. No target period was extended.

## Volume sources

Binance TH public API, 15-minute PAXGUSDT, BTCUSDT and XAUTUSDT candles: close, base-token volume, quote turnover (USDT), trade count, taker-buy base and quote volume. PAXG and BTC match 100% of study rows. XAUT begins 2026-03-26 and matches 33.60%; earlier values remain null. These are venue-reported token market measurements. MTS physical volume and COMEX volume have not been obtained.

API documentation: https://www.binance.th/api-docs/en/

## Equity indices

Yahoo Finance chart daily OHLC and provider-reported volume: S&P 500, Nasdaq Composite, Dow Jones, Nasdaq 100, Russell 2000, Nikkei 225, Hang Seng, Straits Times, FTSE 100, DAX, CAC 40, Euro Stoxx 50, ASX 200, KOSPI and Shanghai Composite. Raw daily OHLC is saved in each source file; joined inputs contain close and volume, availability and age.

SET (^SET.BK) returned metadata but no historical timestamps or quotes. It is recorded as a collection failure and is absent from the joined dataset. It needs another historical source.

Index volume is a provider-specific aggregate, not the number of shares traded in the mathematical index itself. Volume units and aggregation must be reviewed before comparing markets. Zero index volumes are treated as missing.

## Timing

Crypto is available at nominal completed-bar end, with up to 15 minutes stale tolerance. Historical vendor latency is unknown. Daily index data are assumed available at UTC observation date + two calendar days, with seven-day maximum age. This is a conservative research assumption, not verified historical publication timing or revision-free vintage data. Daily bars are repeated only as previously available context, not interpolated into intraday measurements. Shanghai holiday gaps exceed the age limit for some rows. Keep age and missingness indicators when preparing features later.

## Files and reproduction

- `coverage.csv`: observed source ranges, row counts and as-of match rates.
- `column_inventory.csv`: columns and full-sample null rates (descriptive only).
- `manifest.json`: actual source URLs, provider assumptions, failures and original dataset hash.
- `*_15m.csv.gz`, `*_1d.csv.gz`: normalized source histories.
- `raw_responses.zip`: exact fetched JSON responses; cache is restored automatically by the fetch script.
- `fetch_dataset.py`: reproducible collection and as-of assembly; requires Python, pandas, numpy. Run from any directory with the existing v2.1 source file available.

```bash
python research/mts_gold/training_artifacts/_training_baseline/_model_v3/fetch_dataset.py
```

The saved file was read back and checked against all original columns. Every matched source availability is at or before the decision timestamp. Raw and output hashes are recorded in `checksums.json`. No models were trained.
