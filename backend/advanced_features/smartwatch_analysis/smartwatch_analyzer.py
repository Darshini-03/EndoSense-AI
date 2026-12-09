
import pandas as pd

def analyze_smartwatch_data(records):
    """
    Analyze daily smartwatch records.
    Expected fields:
    date, steps, sleep_hours, heart_rate, active_minutes
    """

    df = pd.DataFrame(records)

    required = [
        "steps", "sleep_hours",
        "heart_rate", "active_minutes"
    ]

    missing = [c for c in required if c not in df.columns]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    for column in required:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df = df.dropna(subset=required)

    if df.empty:
        return {
            "status": "insufficient_data",
            "message": "No valid smartwatch records found."
        }

    return {
        "status": "analysis_completed",
        "days_analyzed": len(df),
        "average_daily_steps": round(df["steps"].mean(), 1),
        "average_sleep_hours": round(df["sleep_hours"].mean(), 2),
        "average_heart_rate": round(df["heart_rate"].mean(), 1),
        "average_active_minutes": round(
            df["active_minutes"].mean(), 1
        ),
        "disclaimer": (
            "Wearable measurements are estimates and are "
            "not a medical diagnosis."
        )
    }
