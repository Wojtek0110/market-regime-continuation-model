import numpy as np
import pandas as pd

from src.config import RegimeContinuationConfig
from dataclasses import replace


def add_close_reference(
    df: pd.DataFrame,
    prefix: str,
    use_avg_close: bool,
    avg_window_minutes: int,
) -> pd.DataFrame:

    df = df.copy()

    if not use_avg_close:
        df_close_ref = (
            df
            .groupby("date", as_index=False)
            .agg(close_reference=("close", "last"))
        )
    else:
        df_tail = (
            df
            .groupby("date", group_keys=False)
            .tail(avg_window_minutes)
            .copy()
        )

        df_close_ref = (
            df_tail
            .groupby("date", as_index=False)
            .agg(close_reference=("close", "mean"))
        )

    df_close_ref = df_close_ref.rename(
        columns={
            "close_reference": f"{prefix}_close_reference"
        }
    )

    return df_close_ref


def calculate_impulse_concentration(
    df: pd.DataFrame,
    prefix: str,
    impulse_window_minutes: int,
) -> pd.DataFrame:

    df = df.copy()

    df[f"{prefix}_rolling_move"] = (
        df
        .groupby("date")["close"]
        .diff(impulse_window_minutes)
        .abs()
    )

    df_largest_impulse = (
        df
        .groupby("date", as_index=False)
        .agg(
            largest_impulse_move=(
                f"{prefix}_rolling_move",
                "max",
            )
        )
    )

    return df_largest_impulse


def calc_regime_for_df(
    df: pd.DataFrame,
    prefix: str,
    points_threshold: float,
    directionality_threshold: float,
    close_location_threshold: float,
    use_avg_close: bool = False,
    avg_close_window_minutes: int = 180,
    use_impulse_filter: bool = False,
    impulse_window_minutes: int = 60,
    max_impulse_concentration: float = 0.70,
) -> pd.DataFrame:

    df = df.copy()

    df_daily = (
        df
        .groupby("date", as_index=False)
        .agg(
            open_price=("open", "first"),
            high_price=("high", "max"),
            low_price=("low", "min"),
            volume=("volume", "sum"),
            bars=("close", "count"),
        )
    )

    df_close_ref = add_close_reference(
        df=df,
        prefix=prefix,
        use_avg_close=use_avg_close,
        avg_window_minutes=avg_close_window_minutes,
    )

    df_daily = df_daily.merge(
        df_close_ref,
        on="date",
        how="left",
    )

    df_daily[f"{prefix}_open"] = df_daily["open_price"]
    df_daily[f"{prefix}_high"] = df_daily["high_price"]
    df_daily[f"{prefix}_low"] = df_daily["low_price"]
    df_daily[f"{prefix}_volume"] = df_daily["volume"]
    df_daily[f"{prefix}_bars"] = df_daily["bars"]

    df_daily[f"{prefix}_range"] = (
        df_daily[f"{prefix}_high"]
        - df_daily[f"{prefix}_low"]
    )

    df_daily[f"{prefix}_net_move"] = (
        df_daily[f"{prefix}_close_reference"]
        - df_daily[f"{prefix}_open"]
    )

    df_daily[f"{prefix}_move_from_low"] = (
        df_daily[f"{prefix}_close_reference"]
        - df_daily[f"{prefix}_low"]
    )

    df_daily[f"{prefix}_move_from_high"] = (
        df_daily[f"{prefix}_high"]
        - df_daily[f"{prefix}_close_reference"]
    )

    df_daily[f"{prefix}_directionality"] = (
        df_daily[f"{prefix}_net_move"].abs()
        / df_daily[f"{prefix}_range"].replace(0, np.nan)
    ).fillna(0)

    df_daily[f"{prefix}_close_location"] = (
        (
            df_daily[f"{prefix}_close_reference"]
            - df_daily[f"{prefix}_low"]
        )
        / df_daily[f"{prefix}_range"].replace(0, np.nan)
    ).fillna(0.5)

    df_daily[f"{prefix}_impulse_concentration"] = np.nan
    df_daily[f"{prefix}_is_too_impulsive"] = False

    if use_impulse_filter:
        df_impulse = calculate_impulse_concentration(
            df=df,
            prefix=prefix,
            impulse_window_minutes=impulse_window_minutes,
        )

        df_daily = df_daily.merge(
            df_impulse,
            on="date",
            how="left",
        )

        df_daily[f"{prefix}_impulse_concentration"] = (
            df_daily["largest_impulse_move"]
            / df_daily[f"{prefix}_net_move"]
            .abs()
            .replace(0, np.nan)
        ).fillna(0)

        df_daily[f"{prefix}_is_too_impulsive"] = (
            df_daily[f"{prefix}_impulse_concentration"]
            > max_impulse_concentration
        )

    df_daily[f"{prefix}_regime"] = "non_trend"

    uptrend_mask = (
        (df_daily[f"{prefix}_net_move"] > 0)
        & (
            df_daily[f"{prefix}_move_from_low"]
            >= points_threshold
        )
        & (
            df_daily[f"{prefix}_directionality"]
            >= directionality_threshold
        )
        & (
            df_daily[f"{prefix}_close_location"]
            >= close_location_threshold
        )
        & (~df_daily[f"{prefix}_is_too_impulsive"])
    )

    downtrend_mask = (
        (df_daily[f"{prefix}_net_move"] < 0)
        & (
            df_daily[f"{prefix}_move_from_high"]
            >= points_threshold
        )
        & (
            df_daily[f"{prefix}_directionality"]
            >= directionality_threshold
        )
        & (
            df_daily[f"{prefix}_close_location"]
            <= 1 - close_location_threshold
        )
        & (~df_daily[f"{prefix}_is_too_impulsive"])
    )

    df_daily.loc[
        uptrend_mask,
        f"{prefix}_regime",
    ] = "trend_up"

    df_daily.loc[
        downtrend_mask,
        f"{prefix}_regime",
    ] = "trend_down"

    columns_to_keep = [
        "date",
        f"{prefix}_open",
        f"{prefix}_close_reference",
        f"{prefix}_high",
        f"{prefix}_low",
        f"{prefix}_volume",
        f"{prefix}_bars",
        f"{prefix}_range",
        f"{prefix}_net_move",
        f"{prefix}_move_from_low",
        f"{prefix}_move_from_high",
        f"{prefix}_directionality",
        f"{prefix}_close_location",
        f"{prefix}_impulse_concentration",
        f"{prefix}_is_too_impulsive",
        f"{prefix}_regime",
    ]

    return df_daily[columns_to_keep].copy()


def compare_partial_with_future(
    df_base: pd.DataFrame,
    config: RegimeContinuationConfig,
) -> pd.DataFrame:

    # Data available at the decision time.
    df_partial = df_base.between_time(
        config.session_start,
        config.trend_check_time,
        inclusive="both",
    ).copy()

    # Data strictly after the decision time.
    # inclusive="right" excludes the bar exactly at trend_check_time.
    df_future = df_base.between_time(
        config.trend_check_time,
        config.session_end,
        inclusive="right",
    ).copy()

    df_partial_regime = calc_regime_for_df(
        df=df_partial,
        prefix="partial",
        points_threshold=(
            config.partial_trend_points_threshold
        ),
        directionality_threshold=(
            config.directionality_threshold
        ),
        close_location_threshold=(
            config.close_location_threshold
        ),
        use_avg_close=False,
        avg_close_window_minutes=(
            config.future_avg_close_window_minutes
        ),
        use_impulse_filter=(
            config.partial_use_impulse_filter
        ),
        impulse_window_minutes=(
            config.impulse_window_minutes
        ),
        max_impulse_concentration=(
            config.max_impulse_concentration
        ),
    )

    df_future_regime = calc_regime_for_df(
        df=df_future,
        prefix="future",
        points_threshold=(
            config.future_trend_points_threshold
        ),
        directionality_threshold=(
            config.directionality_threshold
        ),
        close_location_threshold=(
            config.close_location_threshold
        ),
        use_avg_close=config.use_future_avg_close,
        avg_close_window_minutes=(
            config.future_avg_close_window_minutes
        ),
        use_impulse_filter=(
            config.future_use_impulse_filter
        ),
        impulse_window_minutes=(
            config.impulse_window_minutes
        ),
        max_impulse_concentration=(
            config.max_impulse_concentration
        ),
    )

    df_compare = df_partial_regime.merge(
        df_future_regime,
        on="date",
        how="inner",
    )

    df_compare["regime_match"] = (
        df_compare["partial_regime"]
        == df_compare["future_regime"]
    )

    df_compare["trend_continued"] = (
        (
            (df_compare["partial_regime"] == "trend_up")
            & (df_compare["future_regime"] == "trend_up")
        )
        |
        (
            (df_compare["partial_regime"] == "trend_down")
            & (df_compare["future_regime"] == "trend_down")
        )
    )

    df_compare["target_regime_continued"] = (
        df_compare["partial_regime"]
        == df_compare["future_regime"]
    ).astype(int)

    return df_compare



def compare_multiple_decision_times(
    df_base: pd.DataFrame,
    config: RegimeContinuationConfig,
) -> pd.DataFrame:

    results = []

    for decision_time in config.decision_times:
        config_for_time = replace(
            config,
            trend_check_time=decision_time,
        )

        df_result = compare_partial_with_future(
            df_base=df_base,
            config=config_for_time,
        )

        df_result["decision_time"] = decision_time

        results.append(df_result)

    return pd.concat(
        results,
        ignore_index=True,
    )