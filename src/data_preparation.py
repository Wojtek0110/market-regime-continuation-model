import pandas as pd

from src.config import RegimeContinuationConfig


def prepare_base_data(
    df_raw: pd.DataFrame,
    config: RegimeContinuationConfig,
) -> pd.DataFrame:
    """
    Prepare intraday data in the user's local timezone.

    Steps:
    1. Select configured contract symbol.
    2. Interpret ts_event as UTC.
    3. Convert timestamps to local timezone.
    4. Filter the configured local session.
    5. Derive local date and time columns.
    """
    df_symbol = df_raw.loc[
        df_raw["symbol"].eq(config.symbol)
    ].copy()

    if df_symbol.empty:
        raise ValueError(
            f"No rows found for symbol: {config.symbol}"
        )

    df_symbol["ts_event"] = pd.to_datetime(
        df_symbol["ts_event"],
        utc=True,
        errors="raise",
    )

    df_symbol = (
        df_symbol
        .sort_values("ts_event")
        .set_index("ts_event")
    )

    # Convert UTC timestamps to the configured local timezone.
    df_symbol.index = df_symbol.index.tz_convert(
        config.timezone
    )

    df_base = df_symbol[
        ["open", "high", "low", "close", "volume"]
    ].copy()

    # Session times are interpreted in config.timezone.
    df_base = df_base.between_time(
        config.session_start,
        config.session_end,
        inclusive="both",
    ).copy()

    # These values now represent the local calendar day.
    df_base["date"] = df_base.index.date
    df_base["local_time"] = df_base.index.strftime("%H:%M")
    df_base["hour"] = df_base.index.hour
    df_base["minute"] = df_base.index.minute
    df_base["weekday"] = df_base.index.weekday

    return df_base