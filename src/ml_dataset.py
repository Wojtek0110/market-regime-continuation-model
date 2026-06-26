import pandas as pd


ML_FEATURE_COLUMNS = [
    "decision_time",
    "partial_regime",
    "partial_net_move",
    "partial_range",
    "partial_directionality",
    "partial_close_location",
    "partial_volume",
]

ML_TARGET_COLUMN = "target_regime_continued"


def build_ml_dataset(
    df_results: pd.DataFrame,
) -> pd.DataFrame:
    """
    Build the machine-learning dataset.

    One row represents:
    one date + one decision time.

    Only information available up to the decision time
    is included as model input.
    """
    required_columns = {
        "date",
        *ML_FEATURE_COLUMNS,
        ML_TARGET_COLUMN,
    }

    missing_columns = required_columns.difference(
        df_results.columns
    )

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    ml_dataset = df_results[
        [
            "date",
            *ML_FEATURE_COLUMNS,
            ML_TARGET_COLUMN,
        ]
    ].copy()

    ml_dataset["date"] = pd.to_datetime(
        ml_dataset["date"]
    )

    ml_dataset = (
        ml_dataset
        .sort_values(["date", "decision_time"])
        .reset_index(drop=True)
    )

    return ml_dataset