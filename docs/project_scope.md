# Project Scope

## Project title

Market Regime Continuation Model

## Project objective

The objective of this project is to estimate the historical probability that an intraday market regime observed up to a selected decision time continues during the remaining part of the trading session.

The project compares two approaches:

1. a historical probability baseline;
2. a Logistic Regression model using features calculated only from information available up to the decision time.

The project also includes an exploratory mean-reversion extension for days classified as `non_trend`.

## Main research questions

The project addresses two main questions.

### Regime continuation

If the market is classified as:

* `trend_up`,
* `trend_down`,
* `non_trend`,

up to a selected decision time, how often is the remaining part of the session classified as the same regime?

### Probability estimation

Can a Logistic Regression model estimate regime-continuation probability better than a simple historical baseline?

### Mean-reversion extension

If the market is classified as `non_trend` up to the decision time and later moves significantly away from the reference price, how often does a partial reversal occur?

## Instruments and data

The analysis uses one-minute OHLCV futures data.

The expected input schema is:

* `symbol`,
* `ts_event`,
* `open`,
* `high`,
* `low`,
* `close`,
* `volume`.

The original market dataset is not included in the repository because it was obtained from a licensed data provider.

A deterministic synthetic sample is included for:

* demonstrating the pipeline;
* validating the input schema;
* testing the main processing functions;
* allowing the project to run without access to the licensed source data.

The synthetic sample must not be used to interpret model performance or draw conclusions about real market behaviour.

## Continuous contract construction

For every local trading date, the contract with the highest total daily volume is selected.

Rows from the selected contract are assigned a common continuous symbol:

```text
ES_CONT
```

The continuous series is not back-adjusted. The source contract symbol is retained to support validation and debugging.

## Session definition

The analysis uses the following local settings:

```text
Timezone: Europe/Warsaw
Session start: 00:00
Session end: 22:00
```

The selected session represents the configured analysis window. It is not intended to represent the official exchange regular trading session.

## Decision times

The following decision times are tested:

```text
10:30
11:00
11:30
12:00
```

For every date and decision time, the session is divided into two independent windows.

### Partial window

```text
session start → decision time
```

This window contains only information available at the moment when the probability estimate would be produced.

### Future window

```text
strictly after decision time → session end
```

This window is used only to determine the realised future regime and the target variable.

## Regime classes

Each window is classified as one of three regimes:

```text
trend_up
trend_down
non_trend
```

The classification is based on:

* net price movement;
* total price range;
* directionality;
* final price location within the range;
* optional impulse concentration.

The final project configuration does not use the impulse filter.

## Target definition

The binary target is defined as:

```python
target_regime_continued = int(
    partial_regime == future_regime
)
```

Examples:

```text
non_trend → non_trend = continuation
trend_up → trend_up = continuation
trend_down → trend_down = continuation
```

All other combinations are treated as non-continuation.

## Development and forward periods

The analysis separates model development from forward evaluation.

```text
Development period: 2010–2021
Forward period: 2022–2026
```

The historical baseline and Logistic Regression model are fitted using the development period.

Final evaluation is performed using the forward period.

## Historical baseline

The baseline calculates the historical continuation probability for each combination of:

```text
decision_time + partial_regime
```

Example:

> Among development-period cases classified as `non_trend` at 11:00, what proportion were also classified as `non_trend` in the future window?

## Machine learning model

The final model is Logistic Regression.

The model uses only features known at the decision time:

* `partial_net_move`,
* `partial_range`,
* `partial_directionality`,
* `partial_close_location`,
* `partial_volume`,
* `decision_time`,
* `partial_regime`.

The feature `partial_bars` was excluded because it was strongly related to `decision_time` and added limited independent information.

The preprocessing pipeline includes:

* standardisation of numeric features;
* one-hot encoding of categorical features;
* Logistic Regression.

## Model evaluation

The baseline and Logistic Regression model are compared using:

* accuracy;
* Brier score;
* log loss;
* ROC AUC;
* probability bucket analysis;
* calibration analysis;
* results by decision time;
* results by partial regime;
* yearly forward stability;
* Logistic Regression coefficient analysis.

## Mean-reversion extension

The mean-reversion extension analyses only cases where:

```text
partial_regime = non_trend
```

For each decision time:

1. the close price at the decision time is used as the reference price;
2. the algorithm searches for the first post-decision movement of a configured number of points;
3. the movement may occur upward or downward;
4. after the trigger is reached, the algorithm measures the largest contrarian move and the largest adverse move;
5. reversal probabilities are calculated for several reversal distances;
6. development and forward results are compared.

The extension tests several trigger sizes and reversal distances.

It is an exploratory path analysis and not a complete trading-strategy backtest.

## Out of scope

The following elements are intentionally outside the current project scope:

* live market prediction;
* order execution;
* transaction costs;
* commissions;
* slippage;
* position sizing;
* portfolio construction;
* full stop-loss and take-profit backtesting;
* intrabar execution modelling;
* strategy optimisation;
* production deployment.

## Final project scope

The final project should be interpreted as:

> A historical and machine-learning analysis of intraday market-regime continuation probabilities, supplemented by an exploratory analysis of partial reversals after large deviations in previously non-trending conditions.

It should not be interpreted as a finished or validated trading strategy.
