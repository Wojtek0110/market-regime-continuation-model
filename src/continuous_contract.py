from __future__ import annotations

import pandas as pd


REQUIRED_COLUMNS = {
    "symbol",
    "ts_event",
    "open",
    "high",
    "low",
    "close",
    "volume",
}


def validate_input_data(df_raw: pd.DataFrame) -> None:
    """
    Validate columns required to build the continuous contract.
    """
    missing_columns = REQUIRED_COLUMNS.difference(df_raw.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    if df_raw.empty:
        raise ValueError("Input DataFrame is empty.")


def prepare_timestamp_columns(
    df_raw: pd.DataFrame,
    timezone: str,
) -> pd.DataFrame:
    """
    Convert timestamps to UTC datetime and derive the local trading date.

    Parameters
    ----------
    df_raw:
        Raw intraday OHLCV data containing multiple futures contracts.

    timezone:
        Market timezone used to determine the local trading date.

    Returns
    -------
    pd.DataFrame
        Copy of the input data with:
        - ts_event converted to UTC datetime,
        - local_ts converted to market timezone,
        - date derived from local_ts.
    """
    validate_input_data(df_raw)

    df = df_raw.copy()

    df["ts_event"] = pd.to_datetime(
        df["ts_event"],
        utc=True,
        errors="raise",
    )

    df["local_ts"] = df["ts_event"].dt.tz_convert(timezone)
    df["date"] = df["local_ts"].dt.date

    return df


def build_daily_symbol_volume(
    df_raw: pd.DataFrame,
    timezone: str,
) -> pd.DataFrame:
    """
    Calculate total daily volume for every futures contract symbol.
    """
    df = prepare_timestamp_columns(
        df_raw=df_raw,
        timezone=timezone,
    )

    daily_volume = (
        df.groupby(
            ["date", "symbol"],
            as_index=False,
        )
        .agg(
            daily_volume=("volume", "sum"),
            bars=("volume", "size"),
        )
        .sort_values(
            ["date", "daily_volume"],
            ascending=[True, False],
        )
        .reset_index(drop=True)
    )

    return daily_volume


def select_daily_front_symbol_by_volume(
    df_raw: pd.DataFrame,
    timezone: str,
) -> pd.DataFrame:
    """
    Select the highest-volume futures contract for each trading day.

    In case of equal daily volume, the first symbol after sorting
    is selected.
    """
    daily_volume = build_daily_symbol_volume(
        df_raw=df_raw,
        timezone=timezone,
    )

    selected_symbols = (
        daily_volume
        .sort_values(
            ["date", "daily_volume", "symbol"],
            ascending=[True, False, True],
        )
        .drop_duplicates(
            subset=["date"],
            keep="first",
        )
        .rename(
            columns={
                "symbol": "selected_symbol",
            }
        )
        [
            [
                "date",
                "selected_symbol",
                "daily_volume",
                "bars",
            ]
        ]
        .reset_index(drop=True)
    )

    return selected_symbols


def build_continuous_by_daily_volume(
    df_raw: pd.DataFrame,
    timezone: str,
    continuous_symbol: str = "ES_CONT",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Build a simple intraday continuous futures dataset using daily volume.

    For every local trading date:

    1. Calculate total volume for each futures contract.
    2. Select the contract with the highest daily volume.
    3. Keep only intraday rows belonging to that contract.
    4. Preserve the original contract in `source_symbol`.
    5. Replace `symbol` with one continuous symbol.

    This method does not perform price back-adjustment.

    Returns
    -------
    df_continuous:
        Intraday OHLCV data containing one selected futures contract
        per local trading date.

    selected_symbols:
        Daily table showing which source contract was selected.
    """
    df = prepare_timestamp_columns(
        df_raw=df_raw,
        timezone=timezone,
    )

    selected_symbols = select_daily_front_symbol_by_volume(
        df_raw=df_raw,
        timezone=timezone,
    )

    df_with_selection = df.merge(
        selected_symbols[
            [
                "date",
                "selected_symbol",
            ]
        ],
        on="date",
        how="inner",
        validate="many_to_one",
    )

    df_selected = df_with_selection.loc[
        df_with_selection["symbol"].eq(
            df_with_selection["selected_symbol"]
        )
    ].copy()

    df_selected = df_selected.rename(
        columns={
            "symbol": "source_symbol",
        }
    )

    df_selected["symbol"] = continuous_symbol

    df_continuous = df_selected[
        [
            "symbol",
            "source_symbol",
            "ts_event",
            "open",
            "high",
            "low",
            "close",
            "volume",
        ]
    ].copy()

    df_continuous = (
        df_continuous
        .sort_values("ts_event")
        .reset_index(drop=True)
    )

    return df_continuous, selected_symbols