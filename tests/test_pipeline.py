from pathlib import Path

import pandas as pd

from src.config import create_demo_config
from src.continuous_contract import build_continuous_by_daily_volume
from src.data_preparation import prepare_base_data
from src.regime_analysis import compare_multiple_decision_times
from src.ml_dataset import build_ml_dataset


PROJECT_ROOT = Path(__file__).resolve().parents[1]

SYNTHETIC_DATA_PATH = (
    PROJECT_ROOT
    / "data"
    / "generated"
    / "synthetic_es_1m_sample.csv"
)


def load_synthetic_data() -> pd.DataFrame:
    return pd.read_csv(
        SYNTHETIC_DATA_PATH,
        parse_dates=["ts_event"],
    )


def build_demo_results() -> tuple[pd.DataFrame, pd.DataFrame]:
    config = create_demo_config()
    df_raw = load_synthetic_data()

    df_continuous, _ = build_continuous_by_daily_volume(
        df_raw=df_raw,
        timezone=config.timezone,
        continuous_symbol=config.continuous_symbol,
    )

    df_base = prepare_base_data(
        df_raw=df_continuous,
        config=config,
    )

    df_results = compare_multiple_decision_times(
        df_base=df_base,
        config=config,
    )

    return df_base, df_results


def test_synthetic_input_exists() -> None:
    assert SYNTHETIC_DATA_PATH.exists()


def test_synthetic_input_has_required_columns() -> None:
    df_raw = load_synthetic_data()

    required_columns = {
        "symbol",
        "ts_event",
        "open",
        "high",
        "low",
        "close",
        "volume",
    }

    assert required_columns.issubset(df_raw.columns)


def test_synthetic_input_is_not_empty() -> None:
    df_raw = load_synthetic_data()

    assert not df_raw.empty


def test_continuous_contract_uses_one_source_symbol_per_day() -> None:
    config = create_demo_config()
    df_raw = load_synthetic_data()

    df_continuous, _ = build_continuous_by_daily_volume(
        df_raw=df_raw,
        timezone=config.timezone,
        continuous_symbol=config.continuous_symbol,
    )

    local_dates = (
        pd.to_datetime(
            df_continuous["ts_event"],
            utc=True,
        )
        .dt.tz_convert(config.timezone)
        .dt.date
    )

    source_symbols_per_day = (
        df_continuous
        .assign(local_date=local_dates)
        .groupby("local_date")["source_symbol"]
        .nunique()
    )

    assert source_symbols_per_day.max() == 1

def test_continuous_contract_contains_expected_symbol() -> None:
    config = create_demo_config()
    df_raw = load_synthetic_data()

    df_continuous, _ = build_continuous_by_daily_volume(
        df_raw=df_raw,
        timezone=config.timezone,
        continuous_symbol=config.continuous_symbol,
    )

    assert "symbol" in df_continuous.columns

    assert (
        df_continuous["symbol"]
        .eq(config.continuous_symbol)
        .all()
    )

    
def test_regime_results_are_not_empty() -> None:
    _, df_results = build_demo_results()

    assert not df_results.empty


def test_regime_results_have_expected_rows() -> None:
    config = create_demo_config()
    _, df_results = build_demo_results()

    expected_rows = (
        df_results["date"].nunique()
        * len(config.decision_times)
    )

    assert len(df_results) == expected_rows


def test_target_contains_only_binary_values() -> None:
    _, df_results = build_demo_results()

    target_values = set(
        df_results["target_regime_continued"]
        .dropna()
        .unique()
    )

    assert target_values.issubset({0, 1})


def test_regime_columns_contain_supported_values() -> None:
    _, df_results = build_demo_results()

    supported_regimes = {
        "non_trend",
        "trend_up",
        "trend_down",
    }

    assert set(
        df_results["partial_regime"]
        .dropna()
        .unique()
    ).issubset(supported_regimes)

    assert set(
        df_results["future_regime"]
        .dropna()
        .unique()
    ).issubset(supported_regimes)


def test_future_columns_are_not_ml_features() -> None:
    _, df_results = build_demo_results()

    ml_dataset = build_ml_dataset(
        df_results=df_results,
    )

    future_feature_columns = [
        column
        for column in ml_dataset.columns
        if column.startswith("future_")
    ]

    assert future_feature_columns == []