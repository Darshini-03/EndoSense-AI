
import math


MODEL_VERSION = "lifestyle_simulator_v1"

REQUIRED_FIELDS = {
    "sleep_hours",
    "stress_level",
    "exercise_minutes",
    "food_habits"
}


# VALIDATE LIFESTYLE INPUT
def validate_lifestyle(data):

    if not isinstance(data, dict):

        return "Lifestyle data must be a JSON object"

    if set(data) != REQUIRED_FIELDS:

        return (
            "Required fields: sleep_hours, stress_level, "
            "exercise_minutes and food_habits"
        )

    sleep = data["sleep_hours"]

    if (
        isinstance(sleep, bool)
        or not isinstance(sleep, (int, float))
        or not 0 <= sleep <= 24
        or not math.isfinite(sleep)
    ):

        return "Sleep hours must be between 0 and 24"

    if data["stress_level"] not in [
        "low", "moderate", "high"
    ]:

        return "Invalid stress level"

    exercise = data["exercise_minutes"]

    if (
        isinstance(exercise, bool)
        or not isinstance(exercise, int)
        or not 0 <= exercise <= 1440
    ):

        return "Invalid exercise minutes"

    if data["food_habits"] not in [
        "balanced", "mixed", "irregular"
    ]:

        return "Invalid food habits"

    return None


# CALCULATE ILLUSTRATIVE LIFESTYLE SCORE
def calculate_lifestyle_score(data):

    sleep_score = max(
        0,
        30 - 10 * abs(data["sleep_hours"] - 8)
    )

    stress_score = {
        "low": 25,
        "moderate": 15,
        "high": 5
    }[data["stress_level"]]

    exercise_score = min(
        data["exercise_minutes"] / 30,
        1
    ) * 25

    food_score = {
        "balanced": 20,
        "mixed": 10,
        "irregular": 5
    }[data["food_habits"]]

    score = (
        sleep_score
        + stress_score
        + exercise_score
        + food_score
    )

    return int(
        math.floor(
            max(0, min(score, 100)) + 0.5
        )
    )


# GENERATE LIFESTYLE SUGGESTIONS
def generate_suggestions(data):

    suggestions = []

    if data["sleep_hours"] < 7:

        suggestions.append(
            "Consider maintaining a regular sleep routine."
        )

    if data["stress_level"] == "high":

        suggestions.append(
            "Consider stress management activities "
            "and seeking support if needed."
        )

    if data["exercise_minutes"] < 30:

        suggestions.append(
            "Consider regular physical activity "
            "appropriate for your abilities and health."
        )

    if data["food_habits"] != "balanced":

        suggestions.append(
            "Consider regular, varied and balanced meals."
        )

    if not suggestions:

        suggestions.append(
            "Continue reviewing your lifestyle habits."
        )

    return suggestions


# RUN DIGITAL TWIN SIMULATION
def simulate_lifestyle(
    baseline_data,
    lifestyle_changes,
    simulation_days=14
):

    error = validate_lifestyle(baseline_data)

    if error:
        raise ValueError(error)

    if (
        not isinstance(lifestyle_changes, dict)
        or not lifestyle_changes
    ):

        raise ValueError(
            "Lifestyle changes are required"
        )

    if set(lifestyle_changes) - REQUIRED_FIELDS:

        raise ValueError(
            "Unsupported lifestyle change field"
        )

    if (
        isinstance(simulation_days, bool)
        or not isinstance(simulation_days, int)
        or not 1 <= simulation_days <= 90
    ):

        raise ValueError(
            "Simulation days must be between 1 and 90"
        )

    simulated_data = baseline_data.copy()

    simulated_data.update(lifestyle_changes)

    error = validate_lifestyle(simulated_data)

    if error:
        raise ValueError(error)

    baseline_score = calculate_lifestyle_score(
        baseline_data
    )

    simulated_score = calculate_lifestyle_score(
        simulated_data
    )

    score_difference = (
        simulated_score - baseline_score
    )

    if score_difference > 0:

        direction = "higher"

    elif score_difference < 0:

        direction = "lower"

    else:

        direction = "unchanged"

    return {
        "baseline_score": baseline_score,
        "simulated_score": simulated_score,
        "score_difference": score_difference,
        "score_direction": direction,
        "simulation_days": simulation_days,
        "baseline_data": baseline_data,
        "simulated_data": simulated_data,
        "suggestions": generate_suggestions(
            simulated_data
        ),
        "model_version": MODEL_VERSION,
        "simulation_type": "rule_based_lifestyle",
        "clinical_validation": False,
        "disclaimer": (
            "This is an illustrative lifestyle simulation. "
            "It does not predict hormone levels, disease "
            "risk or future medical outcomes. "
            "Simulation duration is a planning preference, "
            "not a biological prediction."
        )
    }
