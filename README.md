# Market Regime Continuation Model

## Project overview

This project investigates whether an intraday market regime observed up to a selected decision time tends to continue during the remaining part of the trading session.

The analysis compares:

1. a historical continuation-probability baseline;
2. a Logistic Regression model using information available only up to the decision time.

The project also includes an exploratory mean-reversion analysis for observations classified earlier as `non_trend`.

The repository contains reusable Python modules, research notebooks, forward-period evaluation outputs, a deterministic synthetic dataset, a public demo and automated tests.

The original one-minute market dataset is not included because it was obtained from a licensed data provider.

---

## Research questions

The project addresses three questions:

1. How often does an intraday regime observed up to a selected decision time continue during the remaining session?
2. Can Logistic Regression estimate continuation probability better than a historical baseline?
3. When an earlier period was classified as `non_trend`, are large subsequent deviations frequently followed by partial reversals?

The analysed regimes are:

```text
trend_up
trend_down
non_trend
```

---

## Methodology

For every trading date and decision time, the configured session is divided into two independent windows.

### Partial window

```text
session start → decision time
```

This window contains only information available when the continuation probability would be estimated.

### Future window

```text
strictly after decision time → session end
```

This window is used only to determine the realised future regime and target.

The continuation target is defined as:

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

All other transitions are treated as non-continuation.

---

## Analysis configuration

```text
Timezone: Europe/Warsaw
Session: 00:00–22:00
Decision times: 10:30, 11:00, 11:30, 12:00
Development period: 2010–2021
Forward period: 2022–2026
```

The configured session is an analysis window and is not intended to represent the official exchange regular trading session.

---

## Data

The pipeline expects one-minute OHLCV futures data with the following schema:

```text
symbol
ts_event
open
high
low
close
volume
```

For every local trading date, the contract with the highest total daily volume is selected and assigned the common continuous symbol `ES_CONT`.

The continuous series is not back-adjusted.

A deterministic synthetic dataset is included to support:

* public pipeline demonstration;
* input-schema validation;
* automated testing;
* regime-classification examples.

Synthetic data is not used to evaluate model performance or draw conclusions about real market behaviour.

---

## Historical baseline

The historical baseline is estimated on the development period.

Rows are grouped by:

```text
decision_time + partial_regime
```

For every group, the historical continuation probability is calculated as:

```text
mean(target_regime_continued)
```

This provides a transparent benchmark for evaluating whether a machine-learning model adds useful information.

---

## Logistic Regression

The model uses only features known at the decision time.

### Numeric features

```text
partial_net_move
partial_range
partial_directionality
partial_close_location
partial_volume
```

### Categorical features

```text
decision_time
partial_regime
```

The preprocessing and modelling pipeline contains:

```text
StandardScaler
OneHotEncoder(handle_unknown="ignore")
LogisticRegression
```

Future-window features are excluded from model inputs to prevent direct data leakage.

---

## Forward-period results

| Model               | Accuracy | Brier score | Log loss | ROC AUC |
| ------------------- | -------: | ----------: | -------: | ------: |
| Historical baseline |    0.708 |       0.236 |    0.709 |   0.642 |
| Logistic Regression |    0.700 |       0.224 |    0.666 |   0.669 |

The historical baseline achieved slightly higher binary accuracy.

Logistic Regression achieved better:

* Brier score;
* log loss;
* ROC AUC;
* probability separation across prediction buckets.

This means the model added more value as a probability-estimation and ranking method than as a binary classifier.

---

## Key visual results

### Continuation estimates by time and regime

The chart compares observed forward continuation rates with the historical baseline and Logistic Regression estimates for each decision-time and partial-regime combination.

It shows that model quality is not uniform across market regimes. The strongest and most frequent relationship is associated with `non_trend`, while `trend_up` and `trend_down` have smaller samples and less stable results.

![Observed, baseline and Logistic Regression continuation rates by time and regime](outputs/ml/comparison_by_time_and_regime.png)

### Probability calibration

The calibration analysis compares predicted continuation probabilities with observed forward frequencies.

The historical baseline concentrated predictions in a small number of probability groups and substantially overestimated the continuation probability of `non_trend`. Logistic Regression produced a broader probability distribution and improved overall probability quality, although it remained overconfident in some high-probability ranges.

![Calibration curve for the historical baseline and Logistic Regression](outputs/ml/calibration_curve_baseline_vs_logistic.png)

### Yearly forward stability

The yearly analysis shows that `non_trend` continuation was relatively more stable across the forward period.

Results for `trend_up` and `trend_down` varied considerably more because these regimes occurred less frequently and were represented by smaller yearly samples.

![Yearly forward continuation rates by partial regime](outputs/ml/yearly_continuation_by_regime.png)

### Mean-reversion extension

The mean-reversion extension includes only observations where the partial regime was classified as `non_trend`.

The chart below presents historical reversal rates after an upward trigger from the 11:00 reference price. Small partial reversals occurred frequently, while the probability decreased as the required reversal distance increased.

![Historical mean-reversion rates after an upward trigger at 11:00](outputs/mean_reversion/reversal_rate_1100_up.png)

---

## Main findings

### `non_trend` was the most common and stable regime

For forward-period observations classified earlier as `non_trend`:

```text
Observed continuation rate: approximately 69%
Historical baseline estimate: approximately 88%
Logistic Regression estimate: approximately 79%
```

The historical baseline substantially overestimated continuation.

Logistic Regression remained overconfident, but its estimate was closer to the observed forward frequency.

### Trend continuation was less frequent

Forward continuation rates for `trend_up` and `trend_down` were approximately 20%.

These regimes also had much smaller samples and less stable yearly results.

### Logistic Regression improved probability quality

The model did not improve raw accuracy, but it improved:

* Brier score;
* log loss;
* ROC AUC;
* probability ranking;
* separation between probability buckets.

### Relationships changed over time

Development-period continuation probabilities did not transfer perfectly to the forward period.

This indicates that market-regime relationships are not constant and should not be assumed to remain stable indefinitely.

---

## Mean-reversion extension

The extension tests whether large post-decision deviations are followed by partial reversals when:

```text
partial_regime = non_trend
```

For every qualifying observation:

1. the close at the decision time becomes the reference price;
2. the algorithm searches for the first upward or downward trigger;
3. after reaching the trigger, it measures the largest contrarian move;
4. reversal probabilities are calculated for several distances;
5. development and forward results are compared.

Tested trigger distances:

```text
10, 15, 20, 25, 30 and 40 points
```

Tested reversal distances:

```text
5, 10, 15 and 20 points
```

Relatively stable configurations were defined as having:

```text
at least 100 triggered forward cases
no more than a 10-percentage-point development-forward difference
```

Several large deviations were frequently followed by partial reversals.

However, average maximum favourable and adverse excursions were often similar. The analysis does not model the order in which stop-loss and take-profit levels would be reached.

It therefore identifies a historical path pattern, not a confirmed profitable trading strategy.

---

## Repository structure

```text
market-regime-continuation-model/
│
├── README.md
├── requirements.txt
├── .gitignore
├── LICENSE
│
├── data/
│   ├── README.md
│   ├── raw/
│   └── generated/
│       ├── synthetic_es_1m_sample.csv
│       └── synthetic_sample_scenarios.csv
│
├── docs/
│   ├── project_scope.md
│   ├── regime_rules.md
│   ├── methodology.md
│   └── limitations.md
│
├── notebooks/
│   ├── 00_demo_with_synthetic_data.ipynb
│   └── research notebooks
│
├── scripts/
│   ├── generate_synthetic_sample.py
│   └── build_snapshot_dataset.py
│
├── src/
│   ├── config.py
│   ├── continuous_contract.py
│   ├── data_preparation.py
│   ├── regime_analysis.py
│   ├── historical_baseline.py
│   ├── time_split.py
│   ├── ml_dataset.py
│   ├── model_training.py
│   └── mean_reversion_analysis.py
│
├── tests/
│   └── test_pipeline.py
│
└── outputs/
    ├── baseline/
    ├── ml/
    ├── mean_reversion/
    └── demo/
```

---

## Installation

Create and activate a virtual environment.

### Windows

```bash
python -m venv .venv
.venv\Scripts\activate
```

### macOS or Linux

```bash
python -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## Running the synthetic demo

Generate the deterministic synthetic dataset:

```bash
python -m scripts.generate_synthetic_sample
```

Expected output:

```text
Generated OHLCV rows: 29,040
Generated business days: 22
```

Build the regime snapshot:

```bash
python -m scripts.build_snapshot_dataset
```

The output is saved to:

```text
outputs/demo/synthetic_regime_results.csv
```

The complete public demonstration is available in:

```text
notebooks/00_demo_with_synthetic_data.ipynb
```

The demo confirms technical pipeline behaviour only.

---

## Running the tests

From the project root:

```bash
python -m pytest
```

The tests validate:

* synthetic input availability;
* required input columns;
* continuous-contract behaviour;
* output row counts;
* supported regime labels;
* binary target values;
* exclusion of future-window columns from the ML feature dataset.

Expected result:

```text
10 passed
```

---

## Detailed documentation

* [Project scope](docs/project_scope.md)
* [Regime classification rules](docs/regime_rules.md)
* [Methodology](docs/methodology.md)
* [Limitations](docs/limitations.md)
* [Data documentation](data/README.md)

---

## Limitations

The main limitations include:

* manually selected regime thresholds;
* sensitivity to session and decision-time definitions;
* smaller samples for trending regimes;
* changing relationships across years;
* no back-adjustment of the continuous contract;
* imperfect probability calibration;
* no transaction costs or slippage;
* no position sizing;
* no complete SL/TP backtest;
* no intrabar execution modelling;
* no public access to the licensed source data.

See [docs/limitations.md](docs/limitations.md) for the complete discussion.

---

## Future work

Potential extensions include:

* probability recalibration;
* threshold-sensitivity analysis;
* rolling or expanding-window retraining;
* nonlinear models;
* additional volatility and time-of-day features;
* testing on other instruments;
* path-dependent SL/TP evaluation;
* transaction-cost and slippage modelling;
* higher-frequency data for intrabar execution analysis.

---

## Project status

The current scope is complete.

The project provides:

* a reproducible regime-classification pipeline;
* a historical continuation baseline;
* a Logistic Regression comparison;
* forward-period evaluation;
* calibration and yearly stability analysis;
* an exploratory mean-reversion extension;
* a public synthetic demo;
* automated tests;
* detailed methodology and limitations documentation.

This repository should be interpreted as a historical and machine-learning research project, not as a complete trading system or financial recommendation.
