
from digital_twin.feature_config import (
    FOOD_HABITS,
    MODEL_VERSION,
)

def validate_lifestyle(data):
    required = [
        "sleep_hours",
        "exercise_minutes",
        "stress_level_score",
        "water_intake_liters",
        "daily_steps",
        "food_habits"
    ]

    if not isinstance(data, dict):
        raise ValueError("Input must be a dictionary.")

    for feature in required:
        if feature not in data:
            raise ValueError(f"Missing input: {feature}")

    limits = {
        "sleep_hours": (0, 24),
        "exercise_minutes": (0, 1440),
        "stress_level_score": (1, 3),
        "water_intake_liters": (0, 15),
        "daily_steps": (0, 100000)
    }

    for feature, (minimum, maximum) in limits.items():
        value = data[feature]

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{feature} must be numeric.")

        if not minimum <= value <= maximum:
            raise ValueError(f"{feature} must be between {minimum} and {maximum}.")

    if data["food_habits"] not in FOOD_HABITS:
        raise ValueError("Invalid food_habits value.")

    return True


def calculate_lifestyle_score(data):
    validate_lifestyle(data)

    sleep_score = max(0, 25 - abs(data["sleep_hours"] - 8) * 5)
    exercise_score = min(data["exercise_minutes"] / 30, 1) * 20
    stress_score = {1: 20, 2: 12, 3: 5}[data["stress_level_score"]]
    water_score = min(data["water_intake_liters"] / 2, 1) * 10
    steps_score = min(data["daily_steps"] / 8000, 1) * 15
    food_score = {
        "balanced": 10,
        "mixed": 7,
        "irregular": 3
    }[data["food_habits"]]

    score = (
        sleep_score + exercise_score + stress_score +
        water_score + steps_score + food_score
    )

    return round(min(score, 100), 2)


def simulate_lifestyle(baseline_data, lifestyle_changes, simulation_days=14):
    validate_lifestyle(baseline_data)

    if not isinstance(lifestyle_changes, dict) or not lifestyle_changes:
        raise ValueError("Provide at least one lifestyle change.")

    if isinstance(simulation_days, bool) or not isinstance(simulation_days, int) or not 1 <= simulation_days <= 90:
        raise ValueError("simulation_days must be an integer from 1 to 90.")

    simulated_data = baseline_data.copy()
    simulated_data.update(lifestyle_changes)

    validate_lifestyle(simulated_data)

    baseline_score = calculate_lifestyle_score(baseline_data)
    simulated_score = calculate_lifestyle_score(simulated_data)

    return {
        "baseline_score": baseline_score,
        "simulated_score": simulated_score,
        "score_difference": round(simulated_score - baseline_score, 2),
        "simulation_days": simulation_days,
        "baseline_data": baseline_data,
        "simulated_data": simulated_data,
        "model_version": MODEL_VERSION,
        "simulation_type": "rule_based_lifestyle",
        "clinical_validation": False,
        "disclaimer": (
            "Illustrative lifestyle comparison only. "
            "Does not predict hormone levels, disease risk, "
            "or future medical outcomes."
        )
    }
