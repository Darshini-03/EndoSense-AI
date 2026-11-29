
import joblib
import pandas as pd
from pathlib import Path

from .feature_config import (
    PCOS_FEATURES,
    THYROID_FEATURES,
    DIABETES_FEATURES,
    MODEL_PATHS
)

BASE_DIR = Path(__file__).resolve().parent

# Load trained models
pcos_model = joblib.load(BASE_DIR / MODEL_PATHS["pcos"])
thyroid_model = joblib.load(BASE_DIR / MODEL_PATHS["thyroid"])
diabetes_model = joblib.load(BASE_DIR / MODEL_PATHS["diabetes"])


def prepare_input(input_data, feature_list):

    missing_features = [
        feature for feature in feature_list
        if feature not in input_data
    ]

    if missing_features:
        raise ValueError(
            f"Missing required features: {missing_features}"
        )

    values = {}

    for feature in feature_list:
        value = input_data[feature]

        if value is None:
            values[feature] = float("nan")
        else:
            try:
                values[feature] = float(value)
            except (TypeError, ValueError):
                raise ValueError(
                    f"Invalid numeric value for {feature}"
                )

    return pd.DataFrame([values], columns=feature_list)


def predict_pcos(input_data):
    X_input = prepare_input(input_data, PCOS_FEATURES)
    return int(pcos_model.predict(X_input)[0])


def predict_thyroid(input_data):
    X_input = prepare_input(input_data, THYROID_FEATURES)
    return int(thyroid_model.predict(X_input)[0])


def predict_diabetes(input_data):
    X_input = prepare_input(input_data, DIABETES_FEATURES)
    return int(diabetes_model.predict(X_input)[0])


print("Organized prediction module created successfully!")
