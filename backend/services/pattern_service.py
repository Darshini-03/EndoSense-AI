from datetime import date, timedelta
from collections import Counter, defaultdict

from models import (
    DailyHealthLog,
    FoodLog,
    SymptomEntry,
    HealthMeasurement
)


def analyze_health_patterns(user_id, days=7):

    if type(days) is not int or not 1 <= days <= 90:
        raise ValueError("Days must be between 1 and 90")

    today = date.today()
    start_date = today - timedelta(days=days - 1)

    # Existing daily health records
    logs = DailyHealthLog.query.filter(
        DailyHealthLog.user_id == user_id,
        DailyHealthLog.log_date >= start_date,
        DailyHealthLog.log_date <= today
    ).all()

    # Existing food records
    food_logs = FoodLog.query.filter(
        FoodLog.user_id == user_id,
        FoodLog.log_date >= start_date,
        FoodLog.log_date <= today
    ).all()

    # New symptom tracking records
    symptom_entries = SymptomEntry.query.filter(
        SymptomEntry.user_id == user_id,
        SymptomEntry.log_date >= start_date,
        SymptomEntry.log_date <= today
    ).all()

    # New health measurement records
    measurements = HealthMeasurement.query.filter(
        HealthMeasurement.user_id == user_id,
        HealthMeasurement.log_date >= start_date,
        HealthMeasurement.log_date <= today
    ).all()

    def average(records, field):
        values = [
            getattr(record, field)
            for record in records
            if getattr(record, field) is not None
        ]

        return (
            round(sum(values) / len(values), 2)
            if values else None
        )

    # Combine symptoms from daily logs and symptom tracking
    symptom_dates = defaultdict(set)

    for log in logs:
        if isinstance(log.symptoms, list):
            for item in log.symptoms:
                if isinstance(item, str) and item.strip():
                    symptom_dates[item.strip().lower()].add(
                        log.log_date
                    )

    for entry in symptom_entries:
        if entry.symptom_name and entry.symptom_name.strip():
            symptom_dates[
                entry.symptom_name.strip().lower()
            ].add(entry.log_date)

    frequent_symptoms = [
        {
            "symptom": symptom,
            "days": len(recorded_dates)
        }
        for symptom, recorded_dates in sorted(
            symptom_dates.items(),
            key=lambda item: len(item[1]),
            reverse=True
        )[:10]
    ]

    # Food statistics
    meal_counts = Counter(
        log.meal_type for log in food_logs
    )

    food_days = len({
        log.log_date for log in food_logs
    })

    # Stress statistics
    stress_counts = Counter(
        log.stress_level
        for log in logs
        if log.stress_level
    )

    # Count all dates with health tracking activity
    tracked_dates = {
        log.log_date for log in logs
    }

    tracked_dates.update(
        entry.log_date for entry in symptom_entries
    )

    tracked_dates.update(
        measurement.log_date for measurement in measurements
    )

    return {
        "period_days": days,
        "start_date": start_date.isoformat(),
        "end_date": today.isoformat(),

        "days_logged": len(tracked_dates),

        "average_sleep_hours": average(
            logs, "sleep_hours"
        ),

        "average_water_intake_ml": average(
            logs, "water_intake_ml"
        ),

        "average_exercise_minutes": average(
            logs, "exercise_minutes"
        ),

        "stress_distribution": dict(stress_counts),

        "frequent_symptoms": frequent_symptoms,

        "total_symptom_entries": len(symptom_entries),

        "health_measurements": {
            "total_records": len(measurements),
            "average_weight_kg": average(
                measurements, "weight_kg"
            ),
            "average_systolic_bp": average(
                measurements, "systolic_bp"
            ),
            "average_diastolic_bp": average(
                measurements, "diastolic_bp"
            ),
            "average_glucose_mg_dl": average(
                measurements, "glucose_mg_dl"
            ),
            "average_heart_rate_bpm": average(
                measurements, "heart_rate_bpm"
            )
        },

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