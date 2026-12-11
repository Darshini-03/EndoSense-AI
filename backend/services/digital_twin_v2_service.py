from digital_twin.digital_twin_engine import (
    simulate_lifestyle as run_engine
)

REQUIRED_FIELDS = {
    "sleep_hours",
    "exercise_minutes",
    "stress_level_score",
    "water_intake_liters",
    "daily_steps",
    "food_habits"
}


def validate_input(data):

    if not isinstance(data, dict):
        raise ValueError("Lifestyle data must be a JSON object")

    missing = REQUIRED_FIELDS - set(data)

    if missing:
        raise ValueError(
            "Missing fields: " + ", ".join(sorted(missing))
        )

    unknown = set(data) - REQUIRED_FIELDS

    if unknown:
        raise ValueError(
            "Unsupported fields: " + ", ".join(sorted(unknown))
        )

    for field in (
        "stress_level_score",
        "daily_steps",
        "exercise_minutes"
    ):
        if type(data[field]) is not int:
            raise ValueError(f"{field} must be an integer")

    if data["stress_level_score"] not in (1, 2, 3):
        raise ValueError("Stress score must be 1, 2 or 3")

    if data["food_habits"] not in (
        "balanced", "mixed", "irregular"
    ):
        raise ValueError("Invalid food habits")


def simulate_lifestyle_v2(
    baseline_data,
    lifestyle_changes,
    simulation_days=14
):

    validate_input(baseline_data)

    if not isinstance(lifestyle_changes, dict) or not lifestyle_changes:
        raise ValueError("Lifestyle changes are required")

    if set(lifestyle_changes) - REQUIRED_FIELDS:
        raise ValueError("Unsupported lifestyle change field")

    simulated_data = baseline_data.copy()
    simulated_data.update(lifestyle_changes)

    validate_input(simulated_data)

    result = run_engine(
        baseline_data,
        lifestyle_changes,
        simulation_days
    )

    difference = result["score_difference"]

    result["score_direction"] = (
        "higher" if difference > 0
        else "lower" if difference < 0
        else "unchanged"
    )

    result["clinical_validation"] = False

    result["disclaimer"] = (
        "Illustrative lifestyle comparison only. "
        "Does not predict hormone levels, disease risk "
        "or future medical outcomes. "
        "Simulation duration is a planning preference, "
        "not a biological prediction."
    )

    return result
