
import math


def validate_assessment(data):

    errors = []

    # Allowed fields
    allowed_fields = {
        "symptom_data",
        "measurement_data",
        "additional_information"
    }

    # Supported symptoms
    allowed_symptoms = {
        "acne",
        "fatigue",
        "hair_loss",
        "irregular_periods",
        "excessive_thirst"
    }

    # 1. Validate request format
    if not isinstance(data, dict):
        return ["Request must be a JSON object"]

    # Reject unexpected fields
    for field in data:
        if field not in allowed_fields:
            errors.append(f"Unexpected field: {field}")

    # 2. Validate symptom data
    symptoms = data.get("symptom_data")

    if not isinstance(symptoms, dict) or not symptoms:
        errors.append("Valid symptom_data is required")

    else:
        for name, value in symptoms.items():

            if name not in allowed_symptoms:
                errors.append(
                    f"Unsupported symptom: {name}"
                )

            if not isinstance(value, bool):
                errors.append(
                    f"Symptom '{name}' must be true or false"
                )

    # 3. Validate measurement data
    measurements = data.get("measurement_data")

    if not isinstance(measurements, dict):
        errors.append("Valid measurement_data is required")

    else:

        allowed_measurements = {
            "age", "height_cm", "weight_kg", "waist_cm"
        }

        for field in measurements:
            if field not in allowed_measurements:
                errors.append(
                    f"Unexpected measurement field: {field}"
                )

        age = measurements.get("age")

        if (
            isinstance(age, bool)
            or not isinstance(age, int)
            or not 18 <= age <= 100
        ):
            errors.append("Age must be between 18 and 100")

        height = measurements.get("height_cm")

        if (
            isinstance(height, bool)
            or not isinstance(height, (int, float))
            or not math.isfinite(height)
            or not 80 <= height <= 250
        ):
            errors.append(
                "Height must be between 80 and 250 cm"
            )

        weight = measurements.get("weight_kg")

        if (
            isinstance(weight, bool)
            or not isinstance(weight, (int, float))
            or not math.isfinite(weight)
            or not 20 <= weight <= 300
        ):
            errors.append(
                "Weight must be between 20 and 300 kg"
            )

        waist = measurements.get("waist_cm")

        if waist is not None:
            if (
                isinstance(waist, bool)
                or not isinstance(waist, (int, float))
                or not math.isfinite(waist)
                or not 30 <= waist <= 250
            ):
                errors.append(
                    "Waist must be between 30 and 250 cm"
                )

    # 4. Validate additional information
    additional = data.get("additional_information")

    if additional is not None:

        if not isinstance(additional, dict):
            errors.append(
                "additional_information must be an object"
            )

        else:

            allowed_additional = {
                "sleep_hours", "stress_level"
            }

            for field in additional:
                if field not in allowed_additional:
                    errors.append(
                        f"Unexpected additional information field: {field}"
                    )

            sleep = additional.get("sleep_hours")

            if sleep is not None:
                if (
                    isinstance(sleep, bool)
                    or not isinstance(sleep, (int, float))
                    or not math.isfinite(sleep)
                    or not 0 <= sleep <= 24
                ):
                    errors.append(
                        "Sleep hours must be between 0 and 24"
                    )

            stress = additional.get("stress_level")

            if stress is not None:
                if (
                    not isinstance(stress, str)
                    or stress.lower() not in [
                        "low", "moderate", "high"
                    ]
                ):
                    errors.append(
                        "Stress level must be low, moderate or high"
                    )

    return errors
