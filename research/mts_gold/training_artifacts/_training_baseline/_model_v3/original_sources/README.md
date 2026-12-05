# Original v2 / v2.1 sources copied into v3

## Verified lineage

Both `ma5_multihorizon_v2/experiment.py` and `ma5_multihorizon_v21/experiment.py` read `model1_15m_priceMA/prepared_X_y_context.csv.gz`. That context was prepared from `feature_artifacts/market_features_15m.csv.gz` for GLD965 via `model1_15m_waterfall.py` and `model1_15m_priceMA.py`. The market-feature builder uses direct MTS bars and normalized MTS XAUUSD, Binance TH and FRED reference histories.

`upstream/` contains exact copies of both intermediate source tables. They contain historical labels: never auto-select all numeric fields as predictors. `lineage_code/` contains archived code for tracing definitions; these files retain their original relative-path assumptions.

`mts_history/` contains native and aggregated OHLC for GLD965 and GLD9999. `reference_history/` contains all 25 available normalized reference histories at 15m/30m/60m/daily/weekly resolutions, including daily VIX, USDTHB, oil, US equity indices and 3m/2y/10y/30y yields. The daily macro series existed upstream but were omitted by the compact v2/v2.1 experiment. `raw_archives/` preserves the original MTS and reference response archives. `metadata/` holds provider metadata, manifests, coverage and source documentation.

`uploaded_unverified/` preserves additional SP500 and XAUUSDT uploads found in the original data directory. They are auxiliary candidates, not verified direct inputs of v2. Their filenames do not establish exchange, instrument, volume units, timezone interpretation or bar start/end convention. Review before use. In particular XAUUSDT must not be silently treated as Binance XAUTUSDT.

## Metadata findings affecting cross features

- MTS GLD965 and GLD9999 are THB quotes, XAUUSD is USD; MTS weight basis and quote side are undisclosed. Purity labels alone do not establish a physical conversion factor.
- MTS declares `has_no_volume=1`; `source_count` counts bars, not transactions.
- Source returns inherited by v2 are cumulative simple returns followed by an extra MTS-row shift. Own log-return lags are a different definition. Recompute matched-window log returns from the source bars for new cross features.
- FRED yields are percent per annum. Yield spreads and yield changes must use percentage points (or explicitly convert to basis points). Equity indices have different levels/currencies; compare returns, not raw index point differences.
- Existing daily FRED joins assume observation date + two UTC days. The new Yahoo daily series uses the same conservative rule. This is not a verified release-time/vintage history. Keep the two providers named separately and do not splice them silently.
- Token volumes count base tokens and USDT turnover, not physical Thai gold. Compare normalized activity, turnover shares or unitless ratios rather than quantities in different assets.
- XAUT starts March 2026. Daily source ages and market holidays can make cross observations asynchronous. Require both inputs valid and within declared age limits; preserve nulls.

No cross features were calculated in this step. See `../cross_feature_proposals.csv` and `../CROSS_FEATURE_PLAN.md` for a design to review before engineering.

`copy_manifest.json` records source/copy hashes, original paths and compression. CSV copies are losslessly gzip compressed; zip, context and metadata files are copied unchanged. `source_inventory.csv` gives actual row counts, timestamps and available columns. Run `collect_sources.py` to repeat the copy from the original repository hierarchy.
