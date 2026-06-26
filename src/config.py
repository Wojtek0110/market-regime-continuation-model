from dataclasses import dataclass, field


@dataclass
class RegimeContinuationConfig:
    # Instrument / time
    symbol: str = "ESM6"
    continuous_symbol: str = "ES_CONT"
    timezone: str = "Europe/Warsaw"

    # Local analysis session
    session_start: str = "00:00"
    session_end: str = "22:00"

    # Decision times
    decision_times: list[str] = field(
        default_factory=lambda: [
            "10:30",
            "11:00",
            "11:30",
            "12:00",
        ]
    )

    # Data development and forward split
    development_start_year: int = 2010
    development_end_year: int = 2021
    forward_start_year: int = 2022
    forward_end_year: int = 2026

    # Currently tested decision time
    trend_check_time: str = "12:00"

    # Partial window thresholds:
    # session_start -> trend_check_time
    partial_trend_points_threshold: float = 30.0
    partial_use_impulse_filter: bool = False

    # Future window thresholds:
    # after trend_check_time -> session_end
    future_trend_points_threshold: float = 20.0
    future_use_impulse_filter: bool = False

    # Shared classification thresholds
    directionality_threshold: float = 0.45
    close_location_threshold: float = 0.70

    # Impulse filter
    impulse_window_minutes: int = 60
    max_impulse_concentration: float = 0.70

    # Future close reference
    use_future_avg_close: bool = True
    future_avg_close_window_minutes: int = 180


def create_demo_config() -> RegimeContinuationConfig:
    return RegimeContinuationConfig(
        symbol="ES_CONT",
        continuous_symbol="ES_CONT",
        timezone="Europe/Warsaw",
        session_start="00:00",
        session_end="22:00",
        decision_times=[
            "10:30",
            "11:00",
            "11:30",
            "12:00",
        ],
        trend_check_time="11:00",
        development_start_year=2025,
        development_end_year=2025,
        forward_start_year=2025,
        forward_end_year=2025,
    )