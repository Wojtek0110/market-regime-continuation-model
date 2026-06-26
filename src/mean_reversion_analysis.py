from __future__ import annotations

from datetime import datetime

import pandas as pd

from tqdm import tqdm

def _parse_clock_time(value: str):
    """
    Convert HH:MM string to datetime.time.
    """
    return datetime.strptime(value, "%H:%M").time()


def build_mean_reversion_dataset(
    df_base: pd.DataFrame,
    df_regime_results: pd.DataFrame,
    trigger_points: list[float],
) -> pd.DataFrame:
    """
    Build a mean-reversion dataset for partial non-trend cases.

    For every:
    - date,
    - decision time,
    - trigger distance,
    - trigger direction,

    the function checks whether the price reached the trigger after
    the decision time.

    Trigger directions:
    - up: price moves above the reference price,
    - down: price moves below the reference price.

    After the trigger, contrarian excursions are calculated:

    Up trigger:
        hypothetical contrarian direction = short
        MFE = fall from trigger price
        MAE = further rise above trigger price

    Down trigger:
        hypothetical contrarian direction = long
        MFE = rise from trigger price
        MAE = further fall below trigger price

    Bars strictly after the trigger bar are used. This avoids assuming
    whether the high or low happened first inside the trigger candle.
    """
    required_regime_columns = {
        "date",
        "decision_time",
        "partial_regime",
    }

    missing_columns = required_regime_columns.difference(
        df_regime_results.columns
    )

    if missing_columns:
        raise ValueError(
            f"Missing regime columns: {sorted(missing_columns)}"
        )

    if not isinstance(df_base.index, pd.DatetimeIndex):
        raise TypeError(
            "df_base must use a DatetimeIndex."
        )

    regime_cases = df_regime_results.copy()
    regime_cases["date"] = pd.to_datetime(
        regime_cases["date"]
    ).dt.date

    regime_cases = regime_cases.loc[
        regime_cases["partial_regime"].eq("non_trend")
    ].copy()

    if regime_cases.empty:
        raise ValueError(
            "No partial non_trend cases were found."
        )

    duplicate_mask = regime_cases.duplicated(
        subset=["date", "decision_time"],
        keep=False,
    )

    if duplicate_mask.any():
        raise ValueError(
            "Duplicate date + decision_time rows found "
            "in df_regime_results."
        )

    rows: list[dict] = []

    for case in tqdm(
        regime_cases.itertuples(index=False),
        total=len(regime_cases),
        desc="Mean reversion cases",
    ):
        case_date = case.date
        decision_time = case.decision_time
        decision_clock = _parse_clock_time(decision_time)

        df_day = df_base.loc[
            df_base["date"].eq(case_date)
        ].sort_index()

        if df_day.empty:
            continue

        df_until_decision = df_day.loc[
            df_day.index.time <= decision_clock
        ]

        df_future = df_day.loc[
            df_day.index.time > decision_clock
        ]

        if df_until_decision.empty or df_future.empty:
            continue

        reference_price = float(
            df_until_decision["close"].iloc[-1]
        )

        reference_timestamp = (
            df_until_decision.index[-1]
        )

        for trigger in trigger_points:
            for trigger_direction in ["up", "down"]:

                if trigger_direction == "up":
                    trigger_price = (
                        reference_price + trigger
                    )

                    trigger_mask = (
                        df_future["high"] >= trigger_price
                    )

                    contrarian_side = "short"

                else:
                    trigger_price = (
                        reference_price - trigger
                    )

                    trigger_mask = (
                        df_future["low"] <= trigger_price
                    )

                    contrarian_side = "long"

                base_row = {
                    "date": case_date,
                    "decision_time": decision_time,
                    "reference_timestamp": (
                        reference_timestamp
                    ),
                    "reference_price": reference_price,
                    "trigger_direction": (
                        trigger_direction
                    ),
                    "contrarian_side": contrarian_side,
                    "trigger_points": float(trigger),
                    "trigger_price": trigger_price,
                    "trigger_reached": False,
                    "trigger_timestamp": pd.NaT,
                    "contrarian_mfe_points": pd.NA,
                    "contrarian_mae_points": pd.NA,
                    "bars_after_trigger": 0,
                }

                if not trigger_mask.any():
                    rows.append(base_row)
                    continue

                trigger_timestamp = (
                    df_future.loc[trigger_mask].index[0]
                )

                # Use bars strictly after the trigger candle.
                df_after_trigger = df_future.loc[
                    df_future.index > trigger_timestamp
                ]

                base_row["trigger_reached"] = True
                base_row["trigger_timestamp"] = (
                    trigger_timestamp
                )
                base_row["bars_after_trigger"] = len(
                    df_after_trigger
                )

                if df_after_trigger.empty:
                    rows.append(base_row)
                    continue

                if trigger_direction == "up":
                    # Contrarian short.
                    mfe = (
                        trigger_price
                        - df_after_trigger["low"].min()
                    )

                    mae = (
                        df_after_trigger["high"].max()
                        - trigger_price
                    )

                else:
                    # Contrarian long.
                    mfe = (
                        df_after_trigger["high"].max()
                        - trigger_price
                    )

                    mae = (
                        trigger_price
                        - df_after_trigger["low"].min()
                    )

                base_row["contrarian_mfe_points"] = max(
                    float(mfe),
                    0.0,
                )

                base_row["contrarian_mae_points"] = max(
                    float(mae),
                    0.0,
                )

                rows.append(base_row)

    result = pd.DataFrame(rows)

    if result.empty:
        raise ValueError(
            "Mean-reversion dataset is empty."
        )

    result["contrarian_mfe_points"] = pd.to_numeric(
        result["contrarian_mfe_points"],
        errors="coerce",
    )

    result["contrarian_mae_points"] = pd.to_numeric(
        result["contrarian_mae_points"],
        errors="coerce",
    )

    return (
        result
        .sort_values(
            [
                "date",
                "decision_time",
                "trigger_points",
                "trigger_direction",
            ]
        )
        .reset_index(drop=True)
    )


def summarize_reversal_probabilities(
    mean_reversion_dataset: pd.DataFrame,
    reversal_points: list[float],
) -> pd.DataFrame:
    """
    Calculate historical reversal probabilities conditional on
    the trigger being reached.

    A reversal is successful when:

        contrarian_mfe_points >= reversal_points
    """
    required_columns = {
        "decision_time",
        "trigger_direction",
        "trigger_points",
        "trigger_reached",
        "contrarian_mfe_points",
        "contrarian_mae_points",
    }

    missing_columns = required_columns.difference(
        mean_reversion_dataset.columns
    )

    if missing_columns:
        raise ValueError(
            f"Missing columns: {sorted(missing_columns)}"
        )

    group_columns = [
        "decision_time",
        "trigger_direction",
        "trigger_points",
    ]

    opportunities = (
        mean_reversion_dataset
        .groupby(
            group_columns,
            as_index=False,
        )
        .agg(
            opportunities=("date", "size"),
            triggered_cases=(
                "trigger_reached",
                "sum",
            ),
        )
    )

    opportunities["trigger_rate"] = (
        opportunities["triggered_cases"]
        / opportunities["opportunities"]
    )

    triggered = mean_reversion_dataset.loc[
        mean_reversion_dataset["trigger_reached"]
    ].copy()

    rows: list[dict] = []

    for reversal in reversal_points:
        current = triggered.copy()

        current["reversal_points"] = float(reversal)

        current["reversal_success"] = (
            current["contrarian_mfe_points"]
            >= reversal
        ).astype(int)

        summary = (
            current
            .groupby(
                group_columns + ["reversal_points"],
                as_index=False,
            )
            .agg(
                successful_reversals=(
                    "reversal_success",
                    "sum",
                ),
                historical_reversal_rate=(
                    "reversal_success",
                    "mean",
                ),
                avg_mfe_points=(
                    "contrarian_mfe_points",
                    "mean",
                ),
                median_mfe_points=(
                    "contrarian_mfe_points",
                    "median",
                ),
                avg_mae_points=(
                    "contrarian_mae_points",
                    "mean",
                ),
                median_mae_points=(
                    "contrarian_mae_points",
                    "median",
                ),
            )
        )

        rows.append(summary)

    reversal_summary = pd.concat(
        rows,
        ignore_index=True,
    )

    reversal_summary = reversal_summary.merge(
        opportunities,
        on=group_columns,
        how="left",
        validate="many_to_one",
    )

    return reversal_summary[
        [
            "decision_time",
            "trigger_direction",
            "trigger_points",
            "reversal_points",
            "opportunities",
            "triggered_cases",
            "trigger_rate",
            "successful_reversals",
            "historical_reversal_rate",
            "avg_mfe_points",
            "median_mfe_points",
            "avg_mae_points",
            "median_mae_points",
        ]
    ].sort_values(
        [
            "decision_time",
            "trigger_direction",
            "trigger_points",
            "reversal_points",
        ]
    ).reset_index(drop=True)