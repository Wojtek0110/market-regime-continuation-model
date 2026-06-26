import pandas as pd


def calculate_historical_continuation_probability(
    df_results: pd.DataFrame,
) -> pd.DataFrame:

    baseline = (
        df_results
        .groupby(
            ["decision_time", "partial_regime"],
            as_index=False,
        )
        .agg(
            historical_cases=(
                "target_regime_continued",
                "size",
            ),
            continued_cases=(
                "target_regime_continued",
                "sum",
            ),
            historical_continuation_probability=(
                "target_regime_continued",
                "mean",
            ),
        )
    )

    baseline["historical_continuation_probability_pct"] = (
        baseline["historical_continuation_probability"]
        * 100
    ).round(1)

    return baseline