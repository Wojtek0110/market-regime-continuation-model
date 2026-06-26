# Regime Classification Rules

## Purpose

This document describes the rule-based market-regime classification used by the project.

The implementation is located primarily in:

```text
src/config.py
src/regime_analysis.py
```

The rules are applied separately to the partial and future windows.

## Analysis windows

For every trading date and decision time, two windows are created.

### Partial window

```text
00:00 → decision time
```

The decision-time bar is included in the partial window.

### Future window

```text
strictly after decision time → 22:00
```

The future window starts after the decision-time bar.

This prevents the same bar from being used in both windows.

## Decision times

The final configuration tests:

```text
10:30
11:00
11:30
12:00
```

## Regime labels

Every window is classified as:

```text
trend_up
trend_down
non_trend
```

## Core variables

### Net movement

`net_move` measures the directional price change across the analysed window.

A positive value represents an upward move.

A negative value represents a downward move.

### Total range

`range` measures the distance between the highest and lowest prices observed in the window:

```text
range = maximum high - minimum low
```

### Directionality

`directionality` measures how much of the total range is explained by the directional net movement.

Conceptually:

```text
directionality = absolute net movement / total range
```

A value closer to `1` indicates a more directional move.

A value closer to `0` indicates that the market moved in both directions without producing a strong net displacement.

### Close location

`close_location` describes where the final reference price is located inside the observed range.

The value is normalised approximately between:

```text
0 = near the bottom of the range
1 = near the top of the range
```

A high value supports an upward-trend classification.

A low value supports a downward-trend classification.

### Volume

The total volume in the analysed window is stored as a model feature.

Volume is not currently used as a direct threshold in the rule-based regime classification.

### Impulse concentration

The code can calculate whether most of the movement occurred during a short impulse window.

The relevant configuration fields are:

```text
impulse_window_minutes = 60
max_impulse_concentration = 0.70
```

The final project configuration uses:

```text
partial_use_impulse_filter = False
future_use_impulse_filter = False
```

Therefore, impulse concentration is not used to reject trend classifications in the final analysis.

## Partial-window thresholds

The partial-window classification uses:

```text
partial_trend_points_threshold = 30.0
directionality_threshold = 0.45
close_location_threshold = 0.70
```

### Partial `trend_up`

The partial window is classified as `trend_up` when:

```text
net movement >= 30 points
directionality >= 0.45
close location >= 0.70
```

### Partial `trend_down`

The partial window is classified as `trend_down` when:

```text
net movement <= -30 points
directionality >= 0.45
close location <= 0.30
```

The lower close-location threshold is derived as:

```text
1 - close_location_threshold
```

### Partial `non_trend`

The partial window is classified as `non_trend` when it does not satisfy all conditions required for either `trend_up` or `trend_down`.

A `non_trend` label does not necessarily mean that the price did not move.

It means that the movement did not satisfy the complete rule-based definition of a directional trend.

## Future-window thresholds

The future-window classification uses:

```text
future_trend_points_threshold = 20.0
directionality_threshold = 0.45
close_location_threshold = 0.70
```

The future movement threshold is smaller because the future window is shorter than the full partial window for some decision times.

### Future `trend_up`

The future window is classified as `trend_up` when:

```text
net movement >= 20 points
directionality >= 0.45
close location >= 0.70
```

### Future `trend_down`

The future window is classified as `trend_down` when:

```text
net movement <= -20 points
directionality >= 0.45
close location <= 0.30
```

### Future `non_trend`

The future window is classified as `non_trend` when the complete upward- or downward-trend conditions are not met.

## Future close reference

The final configuration uses:

```text
use_future_avg_close = True
future_avg_close_window_minutes = 180
```

Instead of relying only on the final one-minute close of the future window, the future classification uses an average closing-price reference calculated from the final configured portion of the window.

This reduces sensitivity to a single final bar.

## Continuation target

After both windows are classified, the continuation target is calculated as:

```python
target_regime_continued = int(
    partial_regime == future_regime
)
```

### Continuation examples

```text
partial: non_trend
future: non_trend
target: 1
```

```text
partial: trend_up
future: trend_up
target: 1
```

```text
partial: trend_down
future: trend_down
target: 1
```

### Non-continuation examples

```text
partial: non_trend
future: trend_up
target: 0
```

```text
partial: trend_up
future: non_trend
target: 0
```

```text
partial: trend_down
future: trend_up
target: 0
```

## Interpretation

The target does not mean that the market followed one uninterrupted path throughout the remainder of the session.

It only means that the aggregated future window received the same regime label as the partial window.

For example:

```text
non_trend → non_trend
```

does not imply that price stayed inside a narrow range at every moment.

The market may have experienced a large temporary movement and later reversed while still being classified as `non_trend` over the complete future window.

## Configuration sensitivity

The regime labels depend on manually selected thresholds.

Changing any of the following may change the results:

* trend-point thresholds;
* decision times;
* session boundaries;
* directionality threshold;
* close-location threshold;
* future close-reference method;
* impulse-filter settings.

The regime definition is therefore a modelling choice rather than an objective or universal market classification.
