
from datetime import datetime, timezone

from models import (
    HealthProfile,
    Assessment,
    ScreeningHistory,
    LabReport,
    RiskAlert
)

from services.pattern_service import (
    analyze_health_patterns
)

from services.scoring_service import (
    calculate_endoscore
)


def generate_health_report(user_id, days=7):

    profile = HealthProfile.query.filter_by(
        user_id=user_id
    ).first()

    assessment_count = Assessment.query.filter_by(
        user_id=user_id
    ).count()

    screenings = ScreeningHistory.query.filter_by(
        user_id=user_id
    ).order_by(
        ScreeningHistory.created_at.desc()
    ).all()

    latest_screenings = {}

    for screening in screenings:

        category = screening.screening_category

        if category not in latest_screenings:

            latest_screenings[category] = {
                "screening_id": screening.screening_id,
                "model_version": screening.model_version,
                "status": "stored_result",
                "clinical_validation": False
            }

    lab_count = LabReport.query.filter_by(
        user_id=user_id
    ).count()

    pending_labs = LabReport.query.filter_by(
        user_id=user_id,
        processing_status="review_required"
    ).count()

    unread_alerts = RiskAlert.query.filter_by(
        user_id=user_id,
        is_read=False
    ).count()

    profile_data = None

    if profile:

        profile_data = {
            "age": profile.age,
            "height_cm": profile.height_cm,
            "weight_kg": profile.weight_kg,
            "waist_cm": profile.waist_cm
        }

    return {
        "report_title": "EndoSense-AI Health Summary",
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "profile": profile_data,
        "health_patterns": analyze_health_patterns(
            user_id, days
        ),
        "score": calculate_endoscore(
            user_id, days
        ),
        "total_assessments": assessment_count,
        "screening_history": latest_screenings,
        "lab_reports": {
            "total": lab_count,
            "pending_review": pending_labs
        },
        "unread_alerts": unread_alerts,
        "disclaimer": (
            "This report summarizes user records. "
            "It is not a medical diagnosis."
        )
    }
