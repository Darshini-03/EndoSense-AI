
from services.pattern_service import (
    analyze_health_patterns
)


def calculate_endoscore(user_id, days=7):

    patterns = analyze_health_patterns(
        user_id, days
    )

    health_tracking_score = (
        patterns["days_logged"] / days
    ) * 60

    food_tracking_score = (
        patterns["food_tracking"]["days_logged"]
        / days
    ) * 40

    score = round(
        health_tracking_score
        + food_tracking_score
    )

    score = max(0, min(score, 100))

    if score >= 80:
        status = "Consistent tracking"

    elif score >= 50:
        status = "Moderate tracking"

    else:
        status = "Limited tracking"

    return {
        "endoscore": score,
        "maximum_score": 100,
        "status": status,
        "score_type": "tracking_completeness",
        "period_days": days,
        "components": {
            "health_tracking": round(
                health_tracking_score, 2
            ),
            "food_tracking": round(
                food_tracking_score, 2
            )
        },
        "clinical_validation": False,
        "disclaimer": (
            "This score measures tracking consistency, "
            "not hormonal health or disease risk."
        )
    }
