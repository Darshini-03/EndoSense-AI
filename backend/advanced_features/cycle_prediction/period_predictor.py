
from datetime import timedelta
import pandas as pd

def predict_next_period(cycle_start_dates):
    """
    Estimate the next period from historical cycle start dates.
    This is not a contraceptive or fertility prediction tool.
    """

    dates = sorted(pd.to_datetime(cycle_start_dates))

    if len(dates) < 3:
        return {
            "status": "insufficient_data",
            "message": "At least 3 previous cycle start dates are needed."
        }

    cycle_lengths = [
        (dates[i] - dates[i-1]).days
        for i in range(1, len(dates))
    ]

    valid_lengths = [
        length for length in cycle_lengths
        if 15 <= length <= 60
    ]

    if len(valid_lengths) < 2:
        return {
            "status": "insufficient_data",
            "message": "Not enough usable cycle intervals."
        }

    average = round(sum(valid_lengths) / len(valid_lengths))
    variation = max(3, round(
        pd.Series(valid_lengths).std()
    )) if len(valid_lengths) > 1 else 3

    last_date = dates[-1]
    predicted_date = last_date + timedelta(days=average)

    return {
        "status": "estimate_generated",
        "average_cycle_length_days": average,
        "predicted_next_period": str(predicted_date.date()),
        "estimated_early_date": str(
            (predicted_date - timedelta(days=variation)).date()
        ),
        "estimated_late_date": str(
            (predicted_date + timedelta(days=variation)).date()
        ),
        "cycle_lengths_used": valid_lengths,
        "disclaimer": (
            "This is an approximate planning estimate. "
            "It cannot confirm ovulation, pregnancy or medical conditions."
        )
    }
