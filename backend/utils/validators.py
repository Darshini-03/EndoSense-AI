import math


def validate_assessment(data):
    errors = []

    allowed_fields = {
        "symptom_data",
        "measurement_data",
        "additional_information"
    }

    allowed_symptoms = {
        "acne",
        "fatigue",
        "hair_loss",
        "irregular_periods",
        "excessive_thirst"
    }

    allowed_body_symptoms = {
        "Head": ["Headache", "Dizziness", "Migraine"],
        "Chest": ["Chest pain", "Tightness", "Discomfort"],
        "Abdomen": ["Abdominal pain", "Bloating", "Nausea"],
        "Left Arm": ["Pain", "Numbness", "Weakness"],
        "Right Arm": ["Pain", "Numbness", "Weakness"],
        "Left Leg": ["Pain", "Swelling", "Numbness"],
        "Right Leg": ["Pain", "Swelling", "Numbness"]
    }

    if not isinstance(data, dict):
        return ["Request must be a JSON object"]

    for field in data:
        if field not in allowed_fields:
            errors.append(f"Unexpected field: {field}")

    symptoms = data.get("symptom_data")

    if not isinstance(symptoms, dict) or not symptoms:
        errors.append("Valid symptom_data is required")
    else:
        for name, value in symptoms.items():

            if name == "body_areas":
                if not isinstance(value, dict) or not value:
                    errors.append("body_areas must be a non-empty object")
                    continue

                for area, selected in value.items():
                    if area not in allowed_body_symptoms:
                        errors.append(f"Unsupported body area: {area}")
                        continue

                    if not isinstance(selected, list) or not selected:
                        errors.append(
                            f"Symptoms for {area} must be a non-empty list"
                        )
                        continue

                    for symptom in selected:
                        if symptom not in allowed_body_symptoms[area]:
                            errors.append(
                                f"Unsupported symptom '{symptom}' for {area}"
                            )

            elif name in allowed_symptoms:
                if not isinstance(value, bool):
                    errors.append(
                        f"Symptom '{name}' must be true or false"
                    )
            else:
                errors.append(f"Unsupported symptom: {name}")

    measurements = data.get("measurement_data")

    if not isinstance(measurements, dict):
        errors.append("Valid measurement_data is required")
    else:
        allowed_measurements = {
            "age", "height_cm", "weight_kg", "waist_cm"
        }

        for field in measurements:
            if field not in allowed_measurements:
                errors.append(f"Unexpected measurement field: {field}")

        age = measurements.get("age")

        if (
            isinstance(age, bool)
            or not isinstance(age, int)
            or not 18 <= age <= 100
        ):
            errors.append("Age must be between 18 and 100")

        for field, minimum, maximum, message in [
            ("height_cm", 80, 250, "Height must be between 80 and 250 cm"),
            ("weight_kg", 20, 300, "Weight must be between 20 and 300 kg"),
            ("waist_cm", 30, 250, "Waist must be between 30 and 250 cm")
        ]:
            value = measurements.get(field)

            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not minimum <= value <= maximum
            ):
                errors.append(message)

        for field in ("height_cm", "weight_kg"):
            if measurements.get(field) is None:
                errors.append(f"{field} is required")

    additional = data.get("additional_information")

    if additional is not None:
        if not isinstance(additional, dict):
            errors.append(
                "additional_information must be an object"
            )
        else:
            allowed_additional = {"sleep_hours", "stress_level"}

            for field in additional:
                if field not in allowed_additional:
                    errors.append(
                        f"Unexpected additional information field: {field}"
                    )

            sleep = additional.get("sleep_hours")

            if sleep is not None and (
                isinstance(sleep, bool)
                or not isinstance(sleep, (int, float))
                or not math.isfinite(sleep)
                or not 0 <= sleep <= 24
            ):
                errors.append(
                    "Sleep hours must be between 0 and 24"
                )

            stress = additional.get("stress_level")

            if stress is not None and (
                not isinstance(stress, str)
                or stress.lower() not in ["low", "moderate", "high"]
            ):
                errors.append(
                    "Stress level must be low, moderate or high"
                )

    return errors
