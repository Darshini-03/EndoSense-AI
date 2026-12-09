
import math
from pathlib import Path
from functools import lru_cache

import joblib
import pandas as pd
import sklearn


BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "machine_learning" / "models"

SUPPORTED_CATEGORIES = {
    "pcos", "thyroid", "diabetes", "metabolic"
}

MODEL_VERSION = "endosense_ml_v1"

FEATURES = {
    "pcos": [
        "I beta-HCG(mIU/mL)",
        "II beta-HCG(mIU/mL)",
        "AMH(ng/mL)"
    ],
    "thyroid": [
        "T3_resin_uptake",
        "Total_serum_thyroxin",
        "Total_serum_triiodothyronine",
        "Basal_TSH",
        "Max_TSH_difference"
    ],
    "diabetes": [
        "Pregnancies",
        "Glucose",
        "BloodPressure",
        "SkinThickness",
        "Insulin",
        "BMI",
        "DiabetesPedigreeFunction",
        "Age"
    ]
}

FEATURES["metabolic"] = [
    "RIDAGEYR",
    "RIAGENDR",
    "RIDRETH3",
    "BMXBMI",
    "DMDEDUC2",
    "INDFMPIR"
]

MODEL_FILES = {
    "metabolic": "metabolic_syndrome_model.pkl",
    "pcos": "pcos_model.pkl",
    "thyroid": "thyroid_model.pkl",
    "diabetes": "diabetes_model.pkl"
}


@lru_cache(maxsize=4)
def load_model(category):

    if category not in MODEL_FILES:
        raise ValueError("Model is not available")

    if sklearn.__version__ != "1.6.1":
        raise RuntimeError("Incompatible scikit-learn version")

    model_path = MODEL_DIR / MODEL_FILES[category]

    if not model_path.is_file():
        raise FileNotFoundError("Model file not found")

    model = joblib.load(model_path)

    if list(model.feature_names_in_) != FEATURES[category]:
        raise RuntimeError("Model feature configuration mismatch")

    return model


def get_required_features(category):

    return FEATURES.get(category, []).copy()


def prepare_input(category, input_data):

    if not isinstance(input_data, dict):
        raise ValueError("input_data must be a JSON object")

    required = FEATURES[category]

    missing = [
        feature for feature in required
        if feature not in input_data
    ]

    if missing:
        raise ValueError(
            "Missing required features: " + ", ".join(missing)
        )

    unexpected = set(input_data) - set(required)

    if unexpected:
        raise ValueError(
            "Unexpected features: " + ", ".join(sorted(unexpected))
        )

    values = {}

    for feature in required:

        value = input_data[feature]

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(
                f"{feature} must be a numeric value"
            )

        try:
            value = float(value)
        except (ValueError, OverflowError):
            raise ValueError(f"Invalid value for {feature}")

        if not math.isfinite(value) or value < 0:
            raise ValueError(
                f"Invalid value for {feature}"
            )

        values[feature] = value

    if category == "metabolic":

        if not 20 <= values["RIDAGEYR"] <= 80:
            raise ValueError("Age must be between 20 and 80")

        if not values["RIDAGEYR"].is_integer():
            raise ValueError("Age must be an integer")

        if values["RIAGENDR"] not in (1, 2):
            raise ValueError("RIAGENDR must be 1 or 2")

        if values["RIDRETH3"] not in (1, 2, 3, 4, 6, 7):
            raise ValueError("Invalid RIDRETH3 category code")

        if values["DMDEDUC2"] not in (1, 2, 3, 4, 5):
            raise ValueError("Invalid education category")

        if not 0 < values["BMXBMI"] <= 100:
            raise ValueError("Invalid BMI")

        if not 0 <= values["INDFMPIR"] <= 5:
            raise ValueError("INDFMPIR must be between 0 and 5")

    return pd.DataFrame([values], columns=required)


def predict_risk(category, input_data):

    if category not in SUPPORTED_CATEGORIES:
        raise ValueError("Invalid screening category")

    if category not in MODEL_FILES:
        return {
            "screening_category": category,
            "status": "model_not_available",
            "prediction_class": None,
            "risk_level": None,
            "risk_probability": None,
            "model_version": None,
            "clinical_validation": False,
            "message": "Trained model is not available"
        }

    prepared_input = prepare_input(category, input_data)

    model = load_model(category)

    prediction = int(model.predict(prepared_input)[0])

    return {
        "screening_category": category,
        "status": "prediction_completed",
        "prediction_class": prediction,
        "risk_level": None,
        "risk_probability": None,
        "model_version": MODEL_VERSION,
        "clinical_validation": False,
        "interpretation_status": "pending_validation",
        "disclaimer": (
            "Educational model output only. "
            "Not a medical diagnosis or validated risk estimate."
        )
    }


def get_model_status():

    categories = {}

    for category in sorted(SUPPORTED_CATEGORIES):

        if category not in MODEL_FILES:
            categories[category] = "model_not_available"
            continue

        try:
            load_model(category)
            categories[category] = "model_loaded"

        except Exception:
            categories[category] = "model_unavailable"

    return {
        "ml_connected": any(
            status == "model_loaded"
            for status in categories.values()
        ),
        "categories": categories,
        "model_version": MODEL_VERSION,
        "clinical_validation": False
    }
