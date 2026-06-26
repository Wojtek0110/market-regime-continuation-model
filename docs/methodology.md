# Methodology

## Overview

The project follows the pipeline below:

```text
raw OHLCV data
→ daily active-contract selection
→ continuous contract
→ local session preparation
→ partial and future regime classification
→ continuation target
→ development / forward split
→ historical baseline
→ Logistic Regression
→ forward evaluation
→ mean-reversion extension
```

## 1. Input data

The project expects one-minute OHLCV data with the following columns:

```text
symbol
ts_event
open
high
low
close
volume
```

Timestamps are read as UTC and converted to:

```text
Europe/Warsaw
```

The configured analysis session is:

```text
00:00–22:00
```

## 2. Continuous-contract construction

Futures data may contain several contract symbols on the same date.

For each local trading date:

1. total daily volume is calculated for each contract;
2. the contract with the highest volume is selected;
3. only rows from that contract are retained;
4. the selected rows receive the common symbol `ES_CONT`;
5. the original source symbol is preserved.

This creates a simple volume-selected continuous series.

The series is not back-adjusted.

## 3. Data preparation

The preparation stage:

* validates timestamps;
* converts UTC timestamps to local time;
* filters the configured local session;
* filters the configured symbol;
* creates local date and time fields;
* sorts the observations chronologically.

## 4. Snapshot construction

For every trading date and every decision time, two windows are created.

### Partial window

```text
session start → decision time
```

### Future window

```text
strictly after decision time → session end
```

Each window is independently classified as:

```text
trend_up
trend_down
non_trend
```

The binary continuation target is then created:

```python
target_regime_continued = int(
    partial_regime == future_regime
)
```

The resulting snapshot dataset contains one row for every:

```text
date × decision time
```

## 5. Development and forward split

The data is divided chronologically.

```text
Development: 2010–2021
Forward: 2022–2026
```

The development period is used for:

* estimating baseline probabilities;
* fitting preprocessing transformations;
* training Logistic Regression;
* model analysis.

The forward period is used only for final evaluation.

This avoids training the model using future-period observations.

## 6. Historical baseline

The historical baseline groups development-period rows by:

```text
decision_time
partial_regime
```

For each group, it calculates:

```text
continuation probability =
mean(target_regime_continued)
```

Example:

```text
decision time: 11:00
partial regime: non_trend
historical continuation probability: 0.88
```

Every matching forward-period case receives the corresponding development-period probability.

The baseline does not use detailed numeric features.

## 7. Machine-learning dataset

The final Logistic Regression model uses the following numeric features:

```text
partial_net_move
partial_range
partial_directionality
partial_close_location
partial_volume
```

The categorical features are:

```text
decision_time
partial_regime
```

The target is:

```text
target_regime_continued
```

Columns calculated from the future window are excluded from the model features.

This prevents direct future-data leakage.

The feature `partial_bars` was excluded because it was strongly related to `decision_time` and provided limited independent information.

## 8. Model pipeline

The model is implemented as a scikit-learn pipeline.

Numeric features are processed using:

```text
StandardScaler
```

Categorical features are processed using:

```text
OneHotEncoder(handle_unknown="ignore")
```

The final estimator is:

```text
LogisticRegression
```

The model outputs the estimated probability that:

```text
target_regime_continued = 1
```

## 9. Evaluation metrics

The baseline and Logistic Regression are evaluated on the forward period.

### Accuracy

Measures the proportion of correctly classified binary outcomes after applying a classification threshold.

Accuracy does not directly measure probability quality.

### Brier score

Measures the mean squared error of predicted probabilities.

Lower values indicate better probability estimates.

### Log loss

Penalises incorrect and overconfident probability predictions.

Lower values are better.

### ROC AUC

Measures how well the model ranks continuation cases above non-continuation cases.

Higher values are better.

### Calibration analysis

Predictions are grouped into probability ranges and compared with observed continuation frequencies.

A well-calibrated model should produce:

```text
predicted probability ≈ observed frequency
```

### Bucket analysis

Predictions are divided into probability buckets to evaluate:

* number of cases;
* average predicted probability;
* observed continuation rate.

### Results by time and regime

Results are also evaluated separately for:

* each decision time;
* each partial regime.

### Yearly stability

Forward-period continuation rates are analysed by year to determine whether the observed relationships are stable over time.

### Coefficient analysis

Logistic Regression coefficients are extracted to examine the direction and relative strength of feature contributions.

Coefficients should be interpreted as model associations, not causal effects.

## 10. Final model comparison

The historical baseline produced slightly higher forward accuracy.

The Logistic Regression model produced better:

* Brier score;
* log loss;
* ROC AUC;
* probability separation across buckets.

This means the Logistic Regression model was more useful as a probability-ranking model even though it did not improve raw classification accuracy.

The strongest and most stable relationship was associated with:

```text
partial_regime = non_trend
```

However, the historical baseline substantially overestimated the continuation probability of that regime in the forward period.

## 11. Mean-reversion extension

The mean-reversion extension investigates whether large post-decision deviations tend to be followed by partial reversals.

### Case selection

Only rows satisfying:

```text
partial_regime = non_trend
```

are included.

### Reference price

For every date and decision time, the close price at the decision time is used as the reference.

Example:

```text
decision time: 11:00
reference close: 5000
```

### Trigger search

For an upward 40-point trigger, the algorithm searches for the first bar after the decision time where:

```text
high >= 5040
```

For a downward 40-point trigger, it searches for the first bar where:

```text
low <= 4960
```

The trigger is measured relative to the decision-time reference price.

### Reversal measurement

After an upward trigger, the contrarian direction is downward.

After a downward trigger, the contrarian direction is upward.

The following reversal distances are tested:

```text
5 points
10 points
15 points
20 points
```

For an upward trigger at 5040, a 10-point reversal is successful when the later price reaches at least:

```text
5030
```

The reversal does not need to return all the way to the original decision-time reference price.

### MFE

Maximum favourable excursion measures the largest move in the contrarian direction after the trigger.

For a hypothetical short after an upward trigger:

```text
MFE = trigger price - lowest later low
```

### MAE

Maximum adverse excursion measures the largest further move against the contrarian direction.

For a hypothetical short after an upward trigger:

```text
MAE = highest later high - trigger price
```

### Stability analysis

Reversal statistics are calculated separately for:

* development;
* forward.

Stable configurations are selected using:

* a minimum number of forward cases;
* a limited difference between development and forward reversal rates.

The final stability filter uses:

```text
forward cases >= 100
absolute development-forward difference <= 10 percentage points
```

## 12. Interpretation of the mean-reversion analysis

The extension shows that some large deviations occurring after an earlier `non_trend` classification were frequently followed by partial reversals.

The most stable configurations were often associated with larger triggers.

However:

* MFE and MAE were often similar;
* the order in which favourable and adverse levels were reached was not evaluated;
* no stop-loss or take-profit simulation was performed;
* trading costs were not included.

The extension therefore identifies a historical pattern but does not confirm a profitable trading strategy.

## 13. Synthetic demo

The public repository includes a deterministic synthetic dataset.

It contains:

* one-minute OHLCV rows;
* several designed market scenarios;
* more than one futures symbol;
* a structure compatible with the main pipeline.

The synthetic dataset is used only to demonstrate:

* data loading;
* continuous-contract selection;
* feature preparation;
* regime classification;
* output generation;
* automated tests.

Synthetic results are not used in the research conclusions.
