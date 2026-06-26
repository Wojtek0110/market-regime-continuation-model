# Limitations

## Rule-based regime definition

The regime labels are created using manually selected thresholds.

The results depend on:

- trend-point thresholds;
- directionality threshold;
- close-location threshold;
- decision times;
- session boundaries;
- future close-reference method.

Different parameter choices may produce different regime distributions and continuation probabilities.

The labels should therefore be interpreted as project-specific definitions rather than universal market states.

## Aggregated window classification

The project assigns one regime label to the complete partial window and one label to the complete future window.

This does not mean that price followed the same behaviour throughout the entire window.

A future window classified as `non_trend` may still contain:

- a temporary breakout;
- a strong short-lived directional move;
- a reversal;
- several different intraday phases.

The classification describes the aggregated window, not every individual bar.

## Session definition

The project uses:

```text
Europe/Warsaw
00:00–22:00

This is a configured analysis window and not the official regular trading session of the exchange.

Results may change when using:

another timezone;
another session start;
another session end;
regular trading hours only.
Continuous-contract construction

The continuous contract is created by selecting the highest-volume contract for each local date.

The series is not back-adjusted.

Potential consequences include:

price jumps around contract changes;
differences between source contracts;
sensitivity of some point-based features to rollover transitions.

The original source symbol is retained, but no adjustment factor is applied.

Smaller trend samples

The trend_up and trend_down regimes occur much less frequently than non_trend.

This leads to:

smaller samples;
less stable yearly results;
greater sensitivity to individual periods;
less reliable regime-specific probability estimates.

The strongest statistical conclusions therefore relate mainly to the non_trend regime.

Market change over time

The relationship between partial and future regimes is not constant across all years.

Differences between development and forward periods suggest that:

volatility changes;
market structure changes;
macroeconomic conditions;
participant behaviour;

may affect the continuation relationship.

Historical probabilities should not be assumed to remain stable in future market conditions.

Model limitations

The Logistic Regression model assumes a relatively simple relationship between the available features and continuation probability.

It may not capture:

nonlinear interactions;
threshold effects;
complex temporal dependencies;
sequences of intraday events;
changing volatility regimes.

The model was chosen for transparency and probability interpretation rather than maximum predictive complexity.

Probability interpretation

Predicted probabilities are historical statistical estimates.

They are not guaranteed probabilities of future market outcomes.

For example, a model output of:

0.70

means that the case resembles historical observations that were associated with continuation at a similar estimated rate.

It does not guarantee a 70% chance of continuation in live trading.

Calibration limitations

The Logistic Regression model improved probability quality relative to the historical baseline in several metrics.

However, calibration was not perfect.

In particular, high-probability predictions sometimes remained overconfident relative to observed forward outcomes.

Probability outputs should therefore be interpreted with calibration uncertainty.

Mean-reversion path limitation

The mean-reversion extension calculates:

trigger occurrence;
maximum favourable excursion;
maximum adverse excursion;
reversal frequency.

It does not simulate a complete trade.

The current analysis does not determine whether:

a stop-loss was reached before a take-profit;
a take-profit was reached before a stop-loss;
both levels were reached inside the same bar;
the assumed entry price was executable.

Therefore, high reversal frequency does not automatically imply trading profitability.

Intrabar ambiguity

The data frequency is one minute.

When the high and low of the same candle cross both a hypothetical stop-loss and take-profit, the order of events cannot be determined from OHLCV data alone.

A complete execution backtest would require:

higher-frequency data;
a conservative intrabar assumption;
or an explicit order-priority rule.
Trading costs

The analysis does not include:

commissions;
exchange fees;
bid-ask spread;
slippage;
latency;
market impact.

These costs may materially affect the profitability of short-horizon trading ideas.

No position sizing or risk management

The project does not define:

trade size;
capital allocation;
maximum daily loss;
portfolio exposure;
drawdown controls;
risk-adjusted performance.

It is not a complete trading system.

No complete SL/TP backtest

A full stop-loss and take-profit backtest was intentionally excluded from the current scope.

Such an extension would require additional assumptions about:

entry timing;
entry price;
stop distance;
target distance;
same-bar conflicts;
end-of-session exits;
parameter selection;
transaction costs.

The current mean-reversion extension should be treated as exploratory evidence for future research.

Licensed source data

The original one-minute market dataset is not included in the public repository because it was obtained from a licensed provider.

This limits full public reproduction of the reported research results.

To address this, the repository includes:

the required input schema;
a deterministic synthetic sample;
a demo notebook;
automated pipeline tests.
Synthetic-data limitations

The synthetic sample was designed to verify technical behaviour.

It does not reproduce the complete statistical properties of real futures markets.

Synthetic data must not be used for:

model-performance evaluation;
trading conclusions;
parameter optimisation;
market-regime probability interpretation.
Research, not financial advice

The project is an educational and research exercise.

It does not provide financial advice, investment recommendations, or guarantees of future performance.