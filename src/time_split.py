import pandas as pd

from src.config import RegimeContinuationConfig


def split_development_and_forward(
    df_results: pd.DataFrame,
    config: RegimeContinuationConfig,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Split snapshot results into:

    development period:
        used for historical baseline, threshold analysis and ML training

    forward period:
        used only for final out-of-sample evaluation
    """
    df = df_results.copy()

    df["date"] = pd.to_datetime(df["date"])
    df["year"] = df["date"].dt.year

    df_development = df.loc[
        df["year"].between(
            config.development_start_year,
            config.development_end_year,
        )
    ].copy()

    df_forward = df.loc[
        df["year"].between(
            config.forward_start_year,
            config.forward_end_year,
        )
    ].copy()

    return (
        df_development.reset_index(drop=True),
        df_forward.reset_index(drop=True),
    )