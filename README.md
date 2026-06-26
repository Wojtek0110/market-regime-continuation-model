# Market Regime Continuation Model

## Project overview

This project investigates whether an intraday market regime observed up to a selected decision time tends to continue during the remaining part of the trading session.

The analysis compares two approaches:

1. a historical continuation-probability baseline;
2. a Logistic Regression model using features available only up to the decision time.

The project also includes an exploratory mean-reversion extension for cases classified earlier in the day as `non_trend`.

The repository contains:

* reusable Python modules;
* research notebooks;
* model evaluation outputs;
* a deterministic synthetic dataset;
* a public demo notebook;
* automated tests;
* methodology and limitations documentation.

The original market dataset is not included because it was obtained from a licensed data provider.

---

## Research questions

The project addresses three main questions.

### 1. Regime continuation

If the market is classified up to a selected decision time as:

* `trend_up`,
* `trend_down`,
* `non_trend`,

how often is the remaining part of the session classified as the same regime?

### 2. Probability estimation

Can a Logistic Regression model estimate regime-continuation probability better than a simple historical baseline?

### 3. Mean reversion after large deviations

If the market is classified as `non_trend` up to the decision time and later moves significantly away from the reference price, how often does a partial reversal occur?

---

## Core methodology

For every trading date and decision time, the session is divided into two independent windows.

### Partial window

```text
session start → decision time
```

This window contains only information available at the moment when the continuation probability would be estimated.

### Future window

```text
strictly after decision time → session end
```

This window is used only to determine the realised future regime and the target variable.

Each window is classified as:

```text
trend_up
trend_down
non_trend
```

The binary continuation target is defined as:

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

All other regime transitions are treated as non-continuation.

---

## Session and decision times

The final analysis uses:

```text
Timezone: Europe/Warsaw
Session: 00:00–22:00
```

Decision times:

```text
10:30
11:00
11:30
12:00
```

The configured session is an analysis window and is not intended to represent the official exchange regular trading session.

---

## Data

The project expects one-minute OHLCV futures data with the following schema:

```text
symbol
ts_event
open
high
low
close
volume
```

The original licensed dataset is not included in the repository.

A deterministic synthetic sample is provided for:

* demonstrating the pipeline;
* validating the expected schema;
* testing the continuous-contract logic;
* testing regime classification;
* running automated tests without licensed data.

The synthetic dataset must not be used to evaluate model performance or draw conclusions about real market behaviour.

---

## Continuous contract

For each local trading date:

1. total daily volume is calculated for every available contract;
2. the contract with the highest volume is selected;
3. only rows from that contract are retained;
4. the selected rows are assigned the common symbol `ES_CONT`;
5. the original source symbol is preserved.

The continuous contract is not back-adjusted.

---

## Historical baseline

The historical baseline is calculated using the development period.

Rows are grouped by:

```text
decision_time + partial_regime
```

For each group, the continuation probability is calculated as:

```text
mean(target_regime_continued)
```

Example:

> Among development-period observations classified as `non_trend` at 11:00, what proportion were also classified as `non_trend` in the future window?

The baseline uses only the historical continuation frequency for a given combination of decision time and partial regime.

---

## Logistic Regression

The Logistic Regression model uses only information available up to the decision time.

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

The preprocessing pipeline includes:

```text
StandardScaler
OneHotEncoder(handle_unknown="ignore")
LogisticRegression
```

Columns calculated from the future window are excluded from the model features.

The feature `partial_bars` was removed because it was strongly related to `decision_time` and added limited independent information.

---

## Development and forward split

The data is split chronologically:

```text
Development period: 2010–2021
Forward period: 2022–2026
```

The development period is used for:

* estimating historical baseline probabilities;
* fitting preprocessing transformations;
* training Logistic Regression.

The forward period is used only for final evaluation.

---

## Evaluation

The historical baseline and Logistic Regression are compared using:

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

### Forward-period results

| Model               | Accuracy | Brier score | Log loss | ROC AUC |
| ------------------- | -------: | ----------: | -------: | ------: |
| Historical baseline |    0.708 |       0.236 |    0.709 |   0.642 |
| Logistic Regression |    0.700 |       0.224 |    0.666 |   0.669 |

The historical baseline achieved slightly higher raw accuracy.

The Logistic Regression model produced better:

* Brier score;
* log loss;
* ROC AUC;
* probability separation across prediction buckets.

This indicates that Logistic Regression was more useful as a probability-estimation and ranking model, even though it did not improve raw classification accuracy.

---

## Main findings

### `non_trend` was the most common and stable regime

The strongest continuation relationship was associated with:

```text
partial_regime = non_trend
```

However, the historical baseline substantially overestimated the continuation probability of this regime in the forward period.

For forward observations:

```text
Observed non_trend continuation rate: approximately 69%
Historical baseline estimate: approximately 88%
Logistic Regression estimate: approximately 79%
```

The Logistic Regression estimate was still overconfident but was closer to the observed forward frequency.

### Trend-regime continuation was much less frequent

Forward continuation rates were approximately:

```text
trend_down: 20%
trend_up: 20%
```

These regimes also had considerably smaller sample sizes and less stable yearly results.

### Probability quality improved with Logistic Regression

The historical baseline concentrated most predictions in a small number of probability groups.

Logistic Regression produced a broader probability distribution and improved:

* ranking;
* Brier score;
* log loss;
* calibration relative to the baseline.

The model was still overconfident in some high-probability ranges.

### Yearly stability differed by regime

The `non_trend` continuation relationship remained relatively stable across forward years.

The trend-regime results were much more volatile because of smaller sample sizes.

---

## Mean-reversion extension

The mean-reversion analysis includes only cases satisfying:

```text
partial_regime = non_trend
```

For each decision time:

1. the close price at the decision time becomes the reference price;
2. the algorithm searches for the first post-decision movement of a configured size;
3. the movement may occur upward or downward;
4. after the trigger is reached, the algorithm measures the later contrarian movement;
5. reversal probabilities are calculated for several reversal distances.

Example:

```text
Decision time: 11:00
Reference price: 5000
Upward trigger: +40 points
Trigger price: 5040
```

The trigger is reached when:

```text
high >= 5040
```

A 10-point reversal is successful if the later price reaches:

```text
5030 or lower
```

The reversal is measured from the trigger level, not from the original reference price.

### Tested values

Trigger sizes:

```text
10
15
20
25
30
40 points
```

Reversal sizes:

```text
5
10
15
20 points
```

The analysis also calculates:

* maximum favourable excursion;
* maximum adverse excursion;
* development reversal rate;
* forward reversal rate;
* stability between development and forward.

### Stability filter

Configurations are considered relatively stable when:

```text
forward cases >= 100
absolute development-forward reversal-rate difference <= 10 percentage points
```

The analysis identified a limited number of relatively stable configurations, often associated with larger price triggers.

However, average MFE and MAE were frequently similar.

Therefore, the extension shows a historical partial-reversal pattern but does not confirm a profitable trading strategy.

---

## Important interpretation

This project estimates historical continuation probabilities.

It does not predict the future with certainty.

A model probability such as:

```text
0.70
```

means that the case resembles historical observations associated with continuation at a similar estimated rate.

It does not guarantee a 70% chance of continuation in live trading.

---

## Repository structure

```text
Market_continuation_model/
│
├── README.md
├── requirements.txt
├── .gitignore
│
├── data/
│   ├── README.md
│   ├── raw/
│   │   └── .gitkeep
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

Install the dependencies:

```bash
pip install -r requirements.txt
```

---

## Running the public synthetic demo

Generate the deterministic synthetic dataset:

```bash
python -m scripts.generate_synthetic_sample
```

Expected output:

```text
Generated OHLCV rows: 29,040
Generated business days: 22
```

Build the synthetic regime snapshot dataset:

```bash
python -m scripts.build_snapshot_dataset
```

The generated output is saved to:

```text
outputs/demo/synthetic_regime_results.csv
```

Open the demo notebook:

```text
notebooks/00_demo_with_synthetic_data.ipynb
```

The demo notebook shows:

* synthetic-data loading;
* basic input validation;
* continuous-contract construction;
* data preparation;
* partial and future regime classification;
* output generation.

The demo is intended to confirm technical pipeline behaviour only.

---

## Running the tests

From the project root:

```bash
python -m pytest
```

The tests validate:

* synthetic input existence;
* required input columns;
* non-empty data;
* one selected source contract per date;
* expected continuous symbol;
* non-empty regime results;
* expected number of date and decision-time rows;
* binary target values;
* supported regime labels;
* exclusion of future-window columns from the ML feature set.

Expected result:

```text
10 passed
```

---

## Real-data requirements

To reproduce the full analysis, place a compatible one-minute OHLCV dataset in a local raw-data folder.

Required columns:

```text
symbol
ts_event
open
high
low
close
volume
```

The original licensed market data is not provided.

Users are responsible for ensuring that their data source permits local analysis and storage.

---

## Outputs

### Baseline

```text
outputs/baseline/
```

Contains:

* the full regime snapshot dataset;
* historical continuation probabilities;
* baseline evaluation results.

### Machine learning

```text
outputs/ml/
```

Contains:

* historical baseline and Logistic Regression metrics;
* forward predictions;
* bucket analysis;
* calibration output;
* results by time and regime;
* yearly stability;
* model coefficients.

### Mean reversion

```text
outputs/mean_reversion/
```

Contains:

* the mean-reversion dataset;
* development summaries;
* forward summaries;
* stability comparisons;
* stable configurations;
* reversal-rate charts.

### Demo

```text
outputs/demo/
```

Contains outputs generated from synthetic data.

---

## Detailed documentation

Additional documentation is available in:

* [Project scope](docs/project_scope.md)
* [Regime rules](docs/regime_rules.md)
* [Methodology](docs/methodology.md)
* [Limitations](docs/limitations.md)
* [Data documentation](data/README.md)

---

## Limitations

The main limitations include:

* manually selected regime thresholds;
* sensitivity to session and decision-time definitions;
* smaller samples for `trend_up` and `trend_down`;
* variation in relationships between years;
* no back-adjustment of the continuous contract;
* imperfect probability calibration;
* no transaction costs;
* no commissions or slippage;
* no position sizing;
* no full SL/TP backtest;
* no intrabar execution modelling;
* one-minute data cannot determine the order of high and low inside the same bar;
* the original licensed dataset is not publicly available;
* synthetic data is suitable only for technical demonstration.

See [docs/limitations.md](docs/limitations.md) for the complete discussion.

---

## Future work

Potential extensions include:

* a path-dependent stop-loss and take-profit backtest;
* explicit same-bar execution assumptions;
* transaction-cost and slippage modelling;
* probability recalibration;
* nonlinear models;
* rolling or expanding-window retraining;
* additional volatility and time-of-day features;
* regime-threshold sensitivity analysis;
* testing on other instruments;
* higher-frequency data for intrabar analysis;
* a more advanced synthetic rollover example with competing contracts on the same date.

---

## Project status

The current scope is complete.

The project provides:

* a reproducible regime-classification pipeline;
* a historical continuation baseline;
* a Logistic Regression comparison;
* forward-period evaluation;
* calibration and stability analysis;
* an exploratory mean-reversion extension;
* a public synthetic demo;
* automated tests;
* methodology and limitations documentation.

The project should be interpreted as a historical and machine-learning research study, not as a complete trading system or financial recommendation.
