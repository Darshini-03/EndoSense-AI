
from datetime import date, timedelta
from collections import Counter

from models import DailyHealthLog, FoodLog


def analyze_health_patterns(user_id, days=7):

    if type(days) is not int or not 1 <= days <= 90:
        raise ValueError("Days must be between 1 and 90")

    today = date.today()
    start_date = today - timedelta(days=days - 1)

    logs = DailyHealthLog.query.filter(
        DailyHealthLog.user_id == user_id,
        DailyHealthLog.log_date >= start_date,
        DailyHealthLog.log_date <= today
    ).all()

    food_logs = FoodLog.query.filter(
        FoodLog.user_id == user_id,
        FoodLog.log_date >= start_date,
        FoodLog.log_date <= today
    ).all()

    def average(field):

        values = [
            getattr(log, field)
            for log in logs
            if getattr(log, field) is not None
        ]

        return (
            round(sum(values) / len(values), 2)
            if values else None
        )

    symptoms = Counter()

    for log in logs:

        if isinstance(log.symptoms, list):

            symptoms.update({
                item.strip().lower()
                for item in log.symptoms
                if isinstance(item, str)
                and item.strip()
            })

    meal_counts = Counter(
        log.meal_type for log in food_logs
    )

    stress_counts = Counter(
        log.stress_level
        for log in logs
        if log.stress_level
    )

    food_days = len({
        log.log_date for log in food_logs
    })

    return {
        "period_days": days,
        "start_date": start_date.isoformat(),
        "end_date": today.isoformat(),
        "days_logged": len(logs),
        "average_sleep_hours": average("sleep_hours"),
        "average_water_intake_ml": average(
            "water_intake_ml"
        ),
        "average_exercise_minutes": average(
            "exercise_minutes"
        ),
        "stress_distribution": dict(stress_counts),
        "frequent_symptoms": [
            {"symptom": symptom, "days": count}
            for symptom, count in symptoms.most_common(10)
        ],
        "food_tracking": {
            "total_meals_logged": len(food_logs),
            "days_logged": food_days,
            "meal_distribution": dict(meal_counts)
        },
        "disclaimer": (
            "These patterns summarize recorded data "
            "and do not establish medical conditions "
            "or causal relationships."
        )
    }
