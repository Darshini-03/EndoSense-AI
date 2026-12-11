
import pandas as pd
import numpy as np

def analyze_symptom_patterns(records):
    """
    Analyze a user's dated symptom and lifestyle records.
    Requires repeated records to identify trends.
    """

    df = pd.DataFrame(records)

    if "date" not in df.columns:
        raise ValueError("Records must contain a date column.")

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date")

    if len(df) < 2:
        return {
            "status": "insufficient_data",
            "message": "At least two dated records are required."
        }

    numeric_columns = [
        "sleep_hours", "stress_level",
        "weight_kg", "cravings_level", "mood_score"
    ]

    results = {}

    for column in numeric_columns:
        if column in df.columns:
            values = pd.to_numeric(df[column], errors="coerce").dropna()

            if len(values) >= 2:
                results[column] = {
                    "average": round(float(values.mean()), 2),
                    "first_value": round(float(values.iloc[0]), 2),
                    "latest_value": round(float(values.iloc[-1]), 2),
                    "change": round(
                        float(values.iloc[-1] - values.iloc[0]), 2
                    )
                }

    symptom_columns = [
        "acne", "hair_growth", "hair_loss",
        "fatigue", "bloating", "headache"
    ]

    symptom_frequency = {}

    for column in symptom_columns:
        if column in df.columns:
            symptom_frequency[column] = int(
                df[column].astype(str).str.lower()
                .isin(["yes", "true", "1"]).sum()
            )

    return {
        "status": "analysis_completed",
        "number_of_records": len(df),
        "date_range": {
            "start": str(df["date"].min().date()),
            "end": str(df["date"].max().date())
        },
        "trends": results,
        "symptom_frequency": symptom_frequency,
        "disclaimer": (
            "Observed patterns are not proof of hormonal causes "
            "or a medical diagnosis."
        )
    }
