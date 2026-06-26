from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.config import create_demo_config
from src.continuous_contract import build_continuous_by_daily_volume
from src.data_preparation import prepare_base_data
from src.regime_analysis import compare_multiple_decision_times


DEFAULT_INPUT_PATH = Path(
    "data/generated/synthetic_es_1m_sample.csv"
)

DEFAULT_OUTPUT_PATH = Path(
    "outputs/demo/synthetic_regime_results.csv"
)


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Build a regime-analysis snapshot from synthetic OHLCV data."
        )
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT_PATH,
        help="Path to the input OHLCV CSV file.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Path for the generated regime-results CSV file.",
    )

    return parser.parse_args()


def load_input_data(input_path: Path) -> pd.DataFrame:
    if not input_path.exists():
        raise FileNotFoundError(
            f"Input file does not exist: {input_path}"
        )

    df_raw = pd.read_csv(
        input_path,
        parse_dates=["ts_event"],
    )

    required_columns = {
        "symbol",
        "ts_event",
        "open",
        "high",
        "low",
        "close",
        "volume",
    }

    missing_columns = required_columns.difference(
        df_raw.columns
    )

    if missing_columns:
        raise ValueError(
            "Input file is missing required columns: "
            f"{sorted(missing_columns)}"
        )

    return df_raw


def build_snapshot(
    df_raw: pd.DataFrame,
) -> pd.DataFrame:
    config = create_demo_config()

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

    return df_results


def save_snapshot(
    df_results: pd.DataFrame,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    df_results.to_csv(
        output_path,
        index=False,
    )


def main() -> None:
    args = parse_arguments()

    df_raw = load_input_data(
        input_path=args.input,
    )

    df_results = build_snapshot(
        df_raw=df_raw,
    )

    save_snapshot(
        df_results=df_results,
        output_path=args.output,
    )

    print(
        f"Input rows: {len(df_raw):,}"
    )

    print(
        f"Generated regime rows: {len(df_results):,}"
    )

    print(
        f"Output path: {args.output}"
    )

    if not df_results.empty:
        print(
            "\nPartial regime counts:"
        )

        print(
            df_results["partial_regime"]
            .value_counts(dropna=False)
        )

        print(
            "\nFuture regime counts:"
        )

        print(
            df_results["future_regime"]
            .value_counts(dropna=False)
        )


if __name__ == "__main__":
    main()