# Cross-feature design based on recovered metadata

Suggested first stage: local/global gold return gap, purity return divergence, PAXG relative volume, taker imbalance and its interaction with gold momentum, followed by lagged yield/VIX/USDTHB context. The inventory is a proposal, not a selected feature set or demonstrated predictive improvement.

## Priority candidates

| Candidate | Definition / purpose |
|---|---|
| FX-adjusted local gold return gap | Matched-window log return(GLD965) − log return(XAUUSD) − log return(USDTHB). Models unexplained local movement without needing an absolute weight conversion. Daily FX only gives delayed context, not a contemporaneous intraday fair value. |
| Purity return divergence | Matched-window log return(GLD965) − log return(GLD9999); rolling standardized gap for temporary quote divergence. |
| Gold-token reference gap | Matched-window log return(PAXGUSDT) − log return(MTS XAUUSD), with age difference. Includes token/USDT basis and venue effects. |
| Volume-confirmed gold momentum | PAXG log return × log(volume / trailing mean volume). Tests whether price movement is accompanied by unusual activity. |
| Aggressive buy/sell imbalance | 2 × taker-buy volume / total volume − 1; rolling averages and interaction with PAXG return. Undefined when total volume is zero. This measures aggressor flow, not all buyer demand. |
| Gold versus BTC activity | log(PAXG USDT turnover) − log(BTC USDT turnover), or PAXG share of their combined turnover. Retains market-specific effects. |
| Gold versus equities | Rolling return correlation / return difference of gold and S&P 500; use common daily observations for correlations with daily indices. |
| US equity breadth | Same-date mean standardized daily returns across S&P 500, Nasdaq, Dow and Russell 2000; dispersion and positive-return share. Training-fitted scales only. |
| Growth / broad-market rotation | Nasdaq return − S&P 500 return; Russell 2000 return − S&P 500 return. |
| Regional risk divergence | Mean Asian daily returns − mean US daily returns; latest available sessions differ, so retain ages and session dates. |
| Risk aversion interaction | Gold momentum × lagged change in VIX; equity return × lagged VIX level. |
| Yield-curve context | 10y−2y and 10y−3m spreads, changes in those spreads; gold momentum × change in 10y yield. Nominal yields cannot establish real yields. |
| FX sensitivity | Gold return × lagged USDTHB daily log return; local/global gold gap × FX movement. |
| Oil / yield pressure | Oil daily log return × change in 10y yield; delayed inflation/rates context, not a measured inflation shock. |
| Liquidity stress | Absolute PAXG log return / USDT turnover (scaled for numeric readability); paired with trade count and average USDT trade size. |
| Quote-response interaction | Local/global return gap × PAXG activity; evaluate separately around Bangkok session openings and stale local quotes. |

## Engineering rules for the next step

Use completed source bars only. Build 1/5/30-bar lags for 15m inputs and rolling statistics over 7/15/30 bars. For daily series, compute changes/rolling statistics on distinct daily observations before as-of joining; do not treat repeated daily values as new 15m observations. Require contiguous intraday windows or explicitly label elapsed time. Do not forward-fill through arbitrarily long closures.

For relative activity, start with trailing volume ratios; fit optional time-of-day normalizers, standardization, clipping and feature selection on training data only. Same-time-of-day baselines should use earlier days only. Compare equity returns in their local currencies with the currency exposure stated. USDT turnover is not exact USD turnover without a USDT/USD source.

Do not use raw targets, eligibility based on future bars, future-close baselines or source availability timestamps as unrestricted model inputs. Evaluate small feature-family ablations against structural persistence and the existing compact model. The existing OOT has been examined repeatedly; a new future sample is needed for independent confirmation.

Before an absolute MTS/XAU/FX price premium is calculated, confirm physical weight, purity treatment and quote side. Before index-volume interactions, confirm the provider's volume aggregation definition; the proposed initial volume features use token trade fields whose definitions are explicit.

## First v3 classification experiment

Predict whether the GLD965 trailing five-bar moving average (MA5) rises over each of the next one to five 15-minute horizons. Start with the known MA5 direction margin and the ordered path of the last five returns. Test whether EMA trend and RSI momentum improve forecasts when the margin is close to zero.

| Feature | Type | Definition at the close of decision bar t |
|---|---|---|
| `ma5_margin_h` | Number | For horizon h, use `10000 × (baseline_h − ma5_current) / close` in basis points. Compute the baseline by holding the next h closes flat at the current close. Use the matching horizon's margin. |
| `local_return_lag0` through `local_return_lag4` | Five numbers | At offset k, use `log(close[t−k] / close[t−k−1])`. Require every interval from t−k−1 through t to be exactly 15 minutes. Reuse existing lag 0 and 1 where this condition holds. |
| `ema_gap_bps` | Number | `10000 × (EMA12 − EMA26) / close`, using completed local closes. |
| `ema_cross_up`, `ema_cross_down` | Two flags | Set the matching flag to 1 when the gap changes from its previous nonzero sign to the opposite sign. An exact tie generates no event. |
| `bars_since_ema_cross` | Number | Count completed MTS bars since the last crossover. Start at zero on the event and leave missing until the first observed crossover. |
| `ema_zone` | Category | Use `above_both` for a close strictly above both EMAs, `below_both` for a close strictly below both, and `between` otherwise, including ties. |
| `rsi14_centered` | Number | Wilder's RSI(14) minus 50. |
| `rsi_exit_low`, `rsi_exit_high` | Two flags | On the original RSI scale, flag a transition from below 30 to at least 30, or from above 70 to at most 70, respectively. |
| `rsi_band` | Category | On the original RSI scale, use `low` below 30, `high` above 70, and `middle` from 30 through 70 inclusive. |

Compute indicators on completed bars before applying the eligibility filter. Carry EMA and RSI state across sessions as a first-experiment assumption and retain elapsed time and session-open context. Leave features missing during warm-up. Event flags require prior history to identify a crossing. One-hot encode categories for logistic regression.

Compare the structural rule and inherited classifier with the margin-and-lag core on identical chronological folds. Add EMA alone, RSI alone, then both. Within each indicator family, test numeric features first and measure the incremental value of flags and categories. Keep indicator periods fixed. Purge labels that reach the next fold. Report accuracy by horizon and log loss for probabilistic forecasts, including a near-zero-margin subset defined from training data.

Later candidates include the MACD histogram, stochastic %K(14) from completed candle highs and lows, and bars since a confirmed swing as a causal alternative to retrospective Elliott-wave labels. A swing feature becomes available on its confirmation bar.
