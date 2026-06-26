from __future__ import annotations

import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


NUMERIC_FEATURES = [
    "partial_net_move",
    "partial_range",
    "partial_directionality",
    "partial_close_location",
    "partial_volume",
]

CATEGORICAL_FEATURES = [
    "decision_time",
    "partial_regime",
]

TARGET_COLUMN = "target_regime_continued"


def split_features_and_target(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.Series]:
    """
    Split ML dataset into features X and target y.
    """
    missing_features = set(
        NUMERIC_FEATURES + CATEGORICAL_FEATURES
    ).difference(df.columns)

    if missing_features:
        raise ValueError(
            f"Missing feature columns: {sorted(missing_features)}"
        )

    if TARGET_COLUMN not in df.columns:
        raise ValueError(
            f"Missing target column: {TARGET_COLUMN}"
        )

    X = df[
        NUMERIC_FEATURES + CATEGORICAL_FEATURES
    ].copy()

    y = df[TARGET_COLUMN].astype(int).copy()

    return X, y


def build_logistic_regression_pipeline() -> Pipeline:
    """
    Build preprocessing and Logistic Regression pipeline.

    Numeric features:
    - standardized with StandardScaler

    Categorical features:
    - encoded with OneHotEncoder

    Model:
    - Logistic Regression returning continuation probabilities
    """
    preprocessor = ColumnTransformer(
        transformers=[
            (
                "numeric",
                StandardScaler(),
                NUMERIC_FEATURES,
            ),
            (
                "categorical",
                OneHotEncoder(
                    handle_unknown="ignore",
                ),
                CATEGORICAL_FEATURES,
            ),
        ],
        remainder="drop",
    )

    model = LogisticRegression(
        max_iter=1000,
        random_state=42,
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("model", model),
        ]
    )

    return pipeline


def train_logistic_regression(
    df_development: pd.DataFrame,
) -> Pipeline:
    """
    Train Logistic Regression using development data only.
    """
    X_development, y_development = (
        split_features_and_target(
            df=df_development,
        )
    )

    model = build_logistic_regression_pipeline()

    model.fit(
        X_development,
        y_development,
    )

    return model


def predict_continuation_probability(
    model: Pipeline,
    df: pd.DataFrame,
) -> pd.Series:
    """
    Predict the model-estimated probability that the current regime
    will continue in the future window.
    """
    X, _ = split_features_and_target(df)

    probabilities = model.predict_proba(X)[:, 1]

    return pd.Series(
        probabilities,
        index=df.index,
        name="ml_continuation_probability",
    )


def add_model_predictions(
    model: Pipeline,
    df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Return a copy of the dataset with ML probabilities
    and binary predictions.
    """
    result = df.copy()

    result["ml_continuation_probability"] = (
        predict_continuation_probability(
            model=model,
            df=result,
        )
    )

    result["ml_prediction"] = (
        result["ml_continuation_probability"] >= 0.5
    ).astype(int)

    return result