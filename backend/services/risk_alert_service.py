
from datetime import date, timedelta, datetime, timezone

from database import db

from models import (
    DailyHealthLog,
    LabReport,
    RiskAlert
)


URGENT_PHRASES = (
    "chest pain",
    "difficulty breathing",
    "shortness of breath",
    "fainting",
    "fainted",
    "loss of consciousness",
    "severe bleeding",
    "seizure",
    "suicidal",
    "suicide",
    "self-harm",
    "severe abdominal pain",
)

SELF_HARM_PHRASES = ("suicidal", "suicide", "self-harm")


def check_red_flags(symptoms):

    if not isinstance(symptoms, list) or not symptoms:
        raise ValueError(
            "symptoms must be a non-empty list of short text values"
        )

    if len(symptoms) > 30:
        raise ValueError("At most 30 symptoms can be checked")

    normalized = []

    for item in symptoms:

        if (
            not isinstance(item, str)
            or not item.strip()
            or len(item.strip()) > 120
        ):
            raise ValueError(
                "Each symptom must be a short text value"
            )

        normalized.append(item.strip().lower())

    combined = " | ".join(normalized)

    matched = [
        phrase for phrase in URGENT_PHRASES
        if phrase in combined
    ]

    self_harm = any(
        phrase in matched for phrase in SELF_HARM_PHRASES
    )

    if self_harm:
        message = (
            "If you may hurt yourself, seek immediate help "
            "from local emergency services or someone you trust. "
            "In the US and Canada you can call or text 988. "
            "This app cannot assess emergencies."
        )
    elif matched:
        message = (
            "Some entries match concerns that need urgent "
            "in-person care. Contact local emergency services "
            "or a clinician. This check does not diagnose "
            "a condition."
        )
    else:
        message = (
            "No listed urgent phrases were found in this "
            "submission. This is not a medical clearance."
        )

    return {
        "status": "awareness_check_completed",
        "urgent_care_suggested": bool(matched),
        "matched_concerns": matched,
        "risk_score": None,
        "clinical_validation": False,
        "live_monitoring": False,
        "message": message,
        "disclaimer": (
            "Red Flag SOS is an awareness phrase check. "
            "It is not emergency detection, diagnosis, "
            "or a medical risk score."
        )
    }


# PREVENT REPEATED ALERTS
def create_alert(
    user_id,
    alert_type,
    title,
    message,
    severity="info"
):

    cutoff = (
        datetime.now(timezone.utc)
        - timedelta(days=7)
    )

    existing_alert = RiskAlert.query.filter(
        RiskAlert.user_id == user_id,
        RiskAlert.alert_type == alert_type,
        RiskAlert.created_at >= cutoff
    ).first()

    if existing_alert:

        return None

    alert = RiskAlert(
        user_id=user_id,
        alert_type=alert_type,
        title=title,
        message=message,
        severity=severity,
        is_read=False
    )

    db.session.add(alert)

    return alert


# ANALYZE RECENT HEALTH LOGS
def generate_health_alerts(user_id):

    generated_alerts = []

    today = date.today()

    start_date = today - timedelta(days=6)

    logs = DailyHealthLog.query.filter(
        DailyHealthLog.user_id == user_id,
        DailyHealthLog.log_date >= start_date,
        DailyHealthLog.log_date <= today
    ).all()


    # SLEEP PATTERN
    sleep_logs = [
        log.sleep_hours
        for log in logs
        if log.sleep_hours is not None
    ]

    if len(sleep_logs) >= 3:

        average_sleep = (
            sum(sleep_logs) / len(sleep_logs)
        )

        if average_sleep < 7:

            alert = create_alert(
                user_id=user_id,
                alert_type="sleep_pattern",
                title="Sleep pattern reminder",
                message=(
                    "Your recorded sleep averages "
                    f"{average_sleep:.1f} hours. "
                    "Consider reviewing your sleep routine."
                ),
                severity="info"
            )

            if alert:
                generated_alerts.append(alert)


    # STRESS PATTERN
    high_stress_days = sum(
        1 for log in logs
        if log.stress_level == "high"
    )

    if high_stress_days >= 3:

        alert = create_alert(
            user_id=user_id,
            alert_type="stress_pattern",
            title="Stress pattern reminder",
            message=(
                "You recorded high stress on "
                f"{high_stress_days} days this week. "
                "Consider reviewing your stress levels "
                "and seeking support if needed."
            ),
            severity="info"
        )

        if alert:
            generated_alerts.append(alert)


    # LOW ENERGY PATTERN
    low_energy_days = sum(
        1 for log in logs
        if log.energy_level == "low"
    )

    if low_energy_days >= 3:

        alert = create_alert(
            user_id=user_id,
            alert_type="energy_pattern",
            title="Low energy reminder",
            message=(
                "You recorded low energy on "
                f"{low_energy_days} days this week. "
                "If this persists or concerns you, "
                "consider speaking with a healthcare professional."
            ),
            severity="info"
        )

        if alert:
            generated_alerts.append(alert)


    # PERSISTENT SYMPTOM LOGGING
    symptom_counts = {}

    for log in logs:

        symptoms = log.symptoms or []

        if not isinstance(symptoms, list):
            continue

        unique_symptoms = {
            symptom.strip().lower()
            for symptom in symptoms
            if isinstance(symptom, str)
            and symptom.strip()
        }

        for symptom in unique_symptoms:

            symptom_counts[symptom] = (
                symptom_counts.get(symptom, 0) + 1
            )

    repeated_symptoms = sorted([
        symptom
        for symptom, count in symptom_counts.items()
        if count >= 3
    ])

    if repeated_symptoms:

        alert = create_alert(
            user_id=user_id,
            alert_type="repeated_symptoms",
            title="Repeated symptom reminder",
            message=(
                "You recorded these symptoms on "
                "multiple days: "
                + ", ".join(repeated_symptoms)
                + ". Consider discussing persistent "
                "symptoms with a healthcare professional."
            ),
            severity="info"
        )

        if alert:
            generated_alerts.append(alert)


    # PENDING LAB REPORT REVIEW
    pending_reports = LabReport.query.filter_by(
        user_id=user_id,
        processing_status="review_required"
    ).count()

    if pending_reports > 0:

        alert = create_alert(
            user_id=user_id,
            alert_type="lab_review_pending",
            title="Lab report review pending",
            message=(
                f"You have {pending_reports} lab report(s) "
                "waiting for confirmation. Verify the "
                "extracted values against the original reports."
            ),
            severity="info"
        )

        if alert:
            generated_alerts.append(alert)


    # SAVE GENERATED ALERTS
    db.session.commit()

    return generated_alerts
