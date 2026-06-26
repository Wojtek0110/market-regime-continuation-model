from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


DEFAULT_OUTPUT_PATH = Path("data/generated/synthetic_es_1m_sample.csv")
DEFAULT_SCENARIOS_PATH = Path(
    "data/generated/synthetic_sample_scenarios.csv"
)

RANDOM_SEED = 42

SESSION_START = "00:00"
SESSION_END = "22:00"

BASE_PRICE = 5000.0


SCENARIOS = [
    "trend_up_continuation",
    "trend_down_continuation",
    "non_trend_continuation",
    "non_trend_to_trend_up",
    "non_trend_to_trend_down",
    "up_breakout_reversal",
    "down_breakout_reversal",
    "up_breakout_no_reversal",
    "down_breakout_no_reversal",
]


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Generate a deterministic synthetic ES minute OHLCV dataset."
        )
    )

    parser.add_argument(
        "--start-date",
        type=str,
        default="2025-01-02",
        help="First calendar date, for example 2025-01-02.",
    )

    parser.add_argument(
        "--business-days",
        type=int,
        default=22,
        help="Number of business days to generate.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Output CSV path for OHLCV data.",
    )

    parser.add_argument(
        "--scenarios-output",
        type=Path,
        default=DEFAULT_SCENARIOS_PATH,
        help="Output CSV path for scenario metadata.",
    )

    return parser.parse_args()


def build_session_index(date: pd.Timestamp) -> pd.DatetimeIndex:
    session_start = pd.Timestamp(
        f"{date.date()} {SESSION_START}",
        tz="Europe/Warsaw",
    )

    session_end = pd.Timestamp(
        f"{date.date()} {SESSION_END}",
        tz="Europe/Warsaw",
    )

    return pd.date_range(
        start=session_start,
        end=session_end,
        freq="1min",
        inclusive="left",
    )


def generate_noise(
    rng: np.random.Generator,
    size: int,
    scale: float = 0.35,
) -> np.ndarray:
    return rng.normal(
        loc=0.0,
        scale=scale,
        size=size,
    )


def apply_scenario(
    scenario: str,
    bars: int,
    rng: np.random.Generator,
) -> np.ndarray:
    movement = generate_noise(
        rng=rng,
        size=bars,
    )

    decision_bar = min(
        660,
        bars - 1,
    )

    remaining_bars = bars - decision_bar

    if scenario == "trend_up_continuation":
        movement += 0.035

    elif scenario == "trend_down_continuation":
        movement -= 0.035

    elif scenario == "non_trend_continuation":
        movement *= 0.45

    elif scenario == "non_trend_to_trend_up":
        movement[:decision_bar] *= 0.40
        movement[decision_bar:] += 0.065

    elif scenario == "non_trend_to_trend_down":
        movement[:decision_bar] *= 0.40
        movement[decision_bar:] -= 0.065

    elif scenario == "up_breakout_reversal":
        movement[:decision_bar] *= 0.35

        breakout_length = min(
            180,
            remaining_bars,
        )

        reversal_length = remaining_bars - breakout_length

        movement[
            decision_bar : decision_bar + breakout_length
        ] += 0.30

        if reversal_length > 0:
            movement[
                decision_bar + breakout_length :
            ] -= 0.18

    elif scenario == "down_breakout_reversal":
        movement[:decision_bar] *= 0.35

        breakout_length = min(
            180,
            remaining_bars,
        )

        reversal_length = remaining_bars - breakout_length

        movement[
            decision_bar : decision_bar + breakout_length
        ] -= 0.30

        if reversal_length > 0:
            movement[
                decision_bar + breakout_length :
            ] += 0.18

    elif scenario == "up_breakout_no_reversal":
        movement[:decision_bar] *= 0.35
        movement[decision_bar:] += 0.20

    elif scenario == "down_breakout_no_reversal":
        movement[:decision_bar] *= 0.35
        movement[decision_bar:] -= 0.20

    else:
        raise ValueError(
            f"Unsupported scenario: {scenario}"
        )

    return movement


def create_ohlcv_for_day(
    date: pd.Timestamp,
    scenario: str,
    start_price: float,
    rng: np.random.Generator,
    symbol: str,
) -> tuple[pd.DataFrame, float]:
    timestamps = build_session_index(date)

    movement = apply_scenario(
        scenario=scenario,
        bars=len(timestamps),
        rng=rng,
    )

    close = start_price + np.cumsum(movement)

    open_price = np.empty_like(close)
    open_price[0] = start_price
    open_price[1:] = close[:-1]

    candle_spread = rng.uniform(
        low=0.05,
        high=0.70,
        size=len(timestamps),
    )

    high = (
        np.maximum(
            open_price,
            close,
        )
        + candle_spread
    )

    low = (
        np.minimum(
            open_price,
            close,
        )
        - candle_spread
    )

    volume_base = rng.integers(
        low=50,
        high=180,
        size=len(timestamps),
    )

    session_progress = np.linspace(
        0,
        1,
        len(timestamps),
    )

    volume_multiplier = (
        1.0
        + 1.4 * np.abs(session_progress - 0.5)
    )

    volume = (
        volume_base
        * volume_multiplier
    ).astype(int)

    df_day = pd.DataFrame(
        {
            "symbol": symbol,
            "ts_event": timestamps.tz_convert("UTC"),
            "open": open_price,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        }
    )

    price_columns = [
        "open",
        "high",
        "low",
        "close",
    ]

    df_day[price_columns] = (
        df_day[price_columns]
        .round(2)
    )

    return df_day, float(close[-1])


def assign_scenarios(
    business_days: pd.DatetimeIndex,
) -> pd.DataFrame:
    scenario_values = [
        SCENARIOS[index % len(SCENARIOS)]
        for index in range(len(business_days))
    ]

    return pd.DataFrame(
        {
            "date": business_days.date,
            "scenario": scenario_values,
        }
    )


def assign_symbols(
    business_days: pd.DatetimeIndex,
) -> dict[pd.Timestamp, str]:
    split_index = max(
        1,
        len(business_days) // 2,
    )

    symbol_mapping: dict[pd.Timestamp, str] = {}

    for index, date in enumerate(business_days):
        if index < split_index:
            symbol_mapping[date] = "ESH5"
        else:
            symbol_mapping[date] = "ESM5"

    return symbol_mapping


def generate_dataset(
    start_date: str,
    business_days_count: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    if business_days_count <= 0:
        raise ValueError(
            "business_days must be greater than zero."
        )

    rng = np.random.default_rng(
        RANDOM_SEED
    )

    business_days = pd.bdate_range(
        start=start_date,
        periods=business_days_count,
    )

    scenarios = assign_scenarios(
        business_days=business_days,
    )

    symbol_mapping = assign_symbols(
        business_days=business_days,
    )

    all_days: list[pd.DataFrame] = []

    current_price = BASE_PRICE

    for row in scenarios.itertuples(index=False):
        date = pd.Timestamp(row.date)

        df_day, current_price = create_ohlcv_for_day(
            date=date,
            scenario=row.scenario,
            start_price=current_price,
            rng=rng,
            symbol=symbol_mapping[date],
        )

        all_days.append(df_day)

        current_price += rng.normal(
            loc=0.0,
            scale=2.0,
        )

    dataset = pd.concat(
        all_days,
        ignore_index=True,
    )

    scenarios["symbol"] = [
        symbol_mapping[pd.Timestamp(date)]
        for date in scenarios["date"]
    ]

    return dataset, scenarios


def save_outputs(
    dataset: pd.DataFrame,
    scenarios: pd.DataFrame,
    output_path: Path,
    scenarios_output_path: Path,
) -> None:
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    scenarios_output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    dataset.to_csv(
        output_path,
        index=False,
    )

    scenarios.to_csv(
        scenarios_output_path,
        index=False,
    )


def main() -> None:
    args = parse_arguments()

    dataset, scenarios = generate_dataset(
        start_date=args.start_date,
        business_days_count=args.business_days,
    )

    save_outputs(
        dataset=dataset,
        scenarios=scenarios,
        output_path=args.output,
        scenarios_output_path=args.scenarios_output,
    )

    print(
        f"Generated OHLCV rows: {len(dataset):,}"
    )

    print(
        f"Generated business days: {scenarios['date'].nunique()}"
    )

    print(
        f"OHLCV output: {args.output}"
    )

    print(
        f"Scenarios output: {args.scenarios_output}"
    )


if __name__ == "__main__":
    main()