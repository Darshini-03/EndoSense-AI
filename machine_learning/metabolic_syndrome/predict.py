
import os
import joblib
import pandas as pd

from .feature_config import (
    METABOLIC_FEATURES,
    SEX_CODES,
    RACE_ETHNICITY_CODES,
    EDUCATION_CODES
)

# Load the trained model
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(
    BASE_DIR, "models", "metabolic_syndrome_model.pkl"
)

model = joblib.load(MODEL_PATH)


def predict_metabolic_syndrome(input_data):

    # Check required inputs
    missing_features = [
        feature for feature in METABOLIC_FEATURES
        if feature not in input_data
    ]

    if missing_features:
        raise ValueError(
            f"Missing required inputs: {missing_features}"
        )

    # Prepare input in the correct feature order
    input_df = pd.DataFrame(
        [[input_data[feature] for feature in METABOLIC_FEATURES]],
        columns=METABOLIC_FEATURES
    )

    # Validate category codes
    if input_data["RIAGENDR"] not in SEX_CODES:
        raise ValueError("RIAGENDR must be 1 or 2")

    if input_data["RIDRETH3"] not in RACE_ETHNICITY_CODES:
        raise ValueError("Invalid RIDRETH3 category code")

    if input_data["DMDEDUC2"] not in EDUCATION_CODES:
        raise ValueError("DMDEDUC2 must be between 1 and 5")

    # Generate prediction
    prediction = int(model.predict(input_df)[0])

    probability = model.predict_proba(input_df)[0][1]

    return {
        "prediction": prediction,
        "result": (
            "Higher screening risk"
            if prediction == 1
            else "Lower screening risk"
        ),
        "model_score_percent": round(float(probability) * 100, 2),
        "disclaimer": (
            "Educational screening estimate only. "
            "This is not a medical diagnosis."
        )
    }


print("Metabolic Syndrome prediction module created!")

