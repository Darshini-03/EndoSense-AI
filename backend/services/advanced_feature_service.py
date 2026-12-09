import math
from io import BytesIO
from datetime import date, timedelta

from advanced_features.community_matching.twin_matcher import (
    FEATURES,
    find_similar_profiles,
)
from advanced_features.cycle_prediction.period_predictor import (
    predict_next_period,
)
from advanced_features.diet_recommendations.indian_diet_ai import (
    get_indian_diet_plan,
)
from advanced_features.image_analysis.skin_image_analyzer import (
    analyze_skin_image,
)
from advanced_features.reports.doctor_report_generator import (
    generate_health_report as build_doctor_pdf,
)
from advanced_features.smartwatch_analysis.smartwatch_analyzer import (
    analyze_smartwatch_data,
)
from advanced_features.symptom_patterns.symptom_analyzer import (
    analyze_symptom_patterns,
)
from advanced_features.voice_analysis.voice_analyzer import (
    analyze_voice,
)
from database import db
from models import (
    AdvancedFeatureRecord,
    AnonymousTwinProfile,
    DailyHealthLog,
)
from services.report_service import (
    generate_health_report as build_health_summary,
)


DIET_PREFERENCES = {"vegetarian", "non_vegetarian", "vegan"}
DIET_GOALS = {"balanced", "general", "energy"}
TWIN_FEATURES = FEATURES
STRESS_MAP = {"low": 1, "moderate": 2, "high": 3}
SYMPTOM_NAMES = (
    "acne",
    "hair_growth",
    "hair_loss",
    "fatigue",
    "bloating",
    "headache",
)


def save_feature_record(user_id, feature_name, result):

    record = AdvancedFeatureRecord(
        user_id=user_id,
        feature_name=feature_name,
        result=result,
    )
    db.session.add(record)
    db.session.commit()
    return record


def serialize_record(record):

    created = record.created_at
    return {
        "record_id": record.record_id,
        "feature_name": record.feature_name,
        "result": record.result,
        "created_at": created.isoformat() if created else None,
    }


def _finite_number(value, name, minimum, maximum):

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be numeric")

    value = float(value)

    if not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(
            f"{name} must be between {minimum} and {maximum}"
        )

    return value


def run_image_analysis(image_path):

    result = analyze_skin_image(image_path)
    result["experimental"] = True
    result["detects_hormonal_disease"] = False
    result["limitation"] = (
        "Experimental image measurements only. "
        "Brightness and contrast do not detect hormonal disease."
    )
    return result


def run_voice_analysis(audio_path):

    result = analyze_voice(audio_path)
    result["experimental"] = True
    result["detects_hormonal_disease"] = False
    result["limitation"] = (
        "Experimental audio measurements only. "
        "Volume and energy do not measure hormones."
    )
    return result


def run_diet_plan(preference, goal):

    if preference not in DIET_PREFERENCES:
        raise ValueError(
            "preference must be vegetarian, non_vegetarian or vegan"
        )

    if goal not in DIET_GOALS:
        raise ValueError(
            "goal must be balanced, general or energy"
        )

    result = get_indian_diet_plan(preference, goal)
    result["medical_diet"] = False
    result["limitation"] = (
        "General Indian meal suggestions. "
        "Not a hormone treatment or prescribed diet."
    )
    return result


def run_symptom_patterns(records):

    if not isinstance(records, list):
        raise ValueError("records must be a list")

    if len(records) > 366:
        raise ValueError("At most 366 records are accepted")

    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Each record must be an object")

    result = analyze_symptom_patterns(records)
    result["experimental"] = True
    result["limitation"] = (
        "Pattern summary of submitted records. "
        "Not proof of a hormonal cause."
    )
    return result


def symptom_records_from_logs(user_id, days):

    if isinstance(days, bool) or not isinstance(days, int):
        raise ValueError("days must be an integer from 1 to 90")

    if not 1 <= days <= 90:
        raise ValueError("days must be an integer from 1 to 90")

    start = date.today() - timedelta(days=days - 1)
    logs = DailyHealthLog.query.filter(
        DailyHealthLog.user_id == user_id,
        DailyHealthLog.log_date >= start,
    ).order_by(DailyHealthLog.log_date.asc()).all()

    records = []

    for log in logs:
        row = {"date": log.log_date.isoformat()}

        if log.sleep_hours is not None:
            row["sleep_hours"] = log.sleep_hours

        if log.stress_level in STRESS_MAP:
            row["stress_level"] = STRESS_MAP[log.stress_level]

        symptoms = log.symptoms if isinstance(log.symptoms, list) else []
        names = {
            item.strip().lower().replace(" ", "_")
            for item in symptoms
            if isinstance(item, str) and item.strip()
        }

        for name in SYMPTOM_NAMES:
            if name in names:
                row[name] = "yes"

        records.append(row)

    if len(records) < 2:
        return {
            "status": "insufficient_data",
            "message": "At least two dated records are required.",
            "experimental": True,
            "limitation": (
                "Pattern summary of submitted records. "
                "Not proof of a hormonal cause."
            ),
        }

    return run_symptom_patterns(records)


def run_smartwatch_analysis(records, data_source):

    if data_source != "manual_upload":
        raise ValueError(
            "Live smartwatch synchronization is not implemented. "
            "Submit data_source as manual_upload."
        )

    if not isinstance(records, list) or not records:
        raise ValueError("records must be a non-empty list")

    if len(records) > 366:
        raise ValueError("At most 366 records are accepted")

    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Each record must be an object")

    result = analyze_smartwatch_data(records)
    result["live_sync"] = False
    result["data_source"] = "manual_upload"
    result["experimental"] = True
    result["limitation"] = (
        "Manual wearable records only. "
        "Live smartwatch synchronization is not implemented. "
        "Averages are not a medical diagnosis."
    )
    return result


def run_period_estimate(cycle_start_dates):

    if not isinstance(cycle_start_dates, list):
        raise ValueError("cycle_start_dates must be a list")

    if len(cycle_start_dates) > 36:
        raise ValueError("At most 36 cycle dates are accepted")

    for value in cycle_start_dates:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                "Each cycle date must be a YYYY-MM-DD string"
            )

    try:
        result = predict_next_period(cycle_start_dates)
    except (TypeError, ValueError) as error:
        raise ValueError("Cycle dates could not be read") from error

    result["experimental"] = True
    result["contraception"] = False
    result["exam_forecast"] = False
    result["limitation"] = (
        "Experimental planning estimate from past dates. "
        "Not contraception, fertility, or exam forecasting."
    )
    return result


def _flatten(value, prefix, output, depth=0):

    if depth > 4 or len(output) >= 80:
        return

    if isinstance(value, bool):
        output[prefix] = "yes" if value else "no"
        return

    if isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            return
        output[prefix] = value
        return

    if isinstance(value, str):
        output[prefix] = value[:300]
        return

    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                continue
            child = f"{prefix}.{key}" if prefix else key
            _flatten(item, child, output, depth + 1)
        return

    if (
        isinstance(value, list)
        and value
        and all(isinstance(item, (str, int, float, bool)) for item in value)
    ):
        output[prefix] = ", ".join(str(item) for item in value[:12])[:300]


def build_doctor_report_pdf(user_id, days):

    summary = build_health_summary(user_id, days)
    flat = {
        "report_type": "Educational screening summary",
        "clinical_validation": "false",
        "diagnostic_claim": "none",
    }
    _flatten(summary, "", flat)
    flat["pdf_disclaimer"] = (
        "Educational screening summary. Not a medical diagnosis."
    )

    buffer = BytesIO()
    build_doctor_pdf(flat, buffer)
    buffer.seek(0)
    return buffer


def validate_twin_features(data):

    if not isinstance(data, dict):
        raise ValueError("Profile data must be a JSON object")

    allowed = set(TWIN_FEATURES) | {"consent"}

    if set(data) - allowed:
        raise ValueError("Unexpected profile field")

    if data.get("consent") is not True:
        raise ValueError(
            "consent must be true before an anonymous profile is stored"
        )

    limits = {
        "sleep_hours": (0, 24),
        "stress_level": (0, 10),
        "cycle_length": (15, 60),
        "acne_score": (0, 10),
        "fatigue_score": (0, 10),
        "cravings_score": (0, 10),
    }

    cleaned = {}

    for feature, (minimum, maximum) in limits.items():
        if feature not in data:
            raise ValueError(f"Missing input: {feature}")
        cleaned[feature] = _finite_number(
            data[feature], feature, minimum, maximum
        )

    return cleaned


def save_twin_profile(user_id, features):

    profile = AnonymousTwinProfile.query.filter_by(
        user_id=user_id
    ).first()

    if profile is None:
        profile = AnonymousTwinProfile(user_id=user_id)
        db.session.add(profile)

    profile.consent_given = True

    for feature, value in features.items():
        setattr(profile, feature, value)

    db.session.commit()
    return profile


def delete_twin_profile(user_id):

    profile = AnonymousTwinProfile.query.filter_by(
        user_id=user_id
    ).first()

    if profile is None:
        return False

    db.session.delete(profile)
    db.session.commit()
    return True


def match_anonymous_twins(user_id, top_n):

    if isinstance(top_n, bool) or not isinstance(top_n, int):
        raise ValueError("top_n must be an integer from 1 to 5")

    if not 1 <= top_n <= 5:
        raise ValueError("top_n must be an integer from 1 to 5")

    profile = AnonymousTwinProfile.query.filter_by(
        user_id=user_id,
        consent_given=True,
    ).first()

    if profile is None:
        raise ValueError(
            "A consented anonymous profile is required"
        )

    others = AnonymousTwinProfile.query.filter(
        AnonymousTwinProfile.consent_given.is_(True),
        AnonymousTwinProfile.user_id != user_id,
    ).all()

    user_profile = {
        feature: getattr(profile, feature)
        for feature in TWIN_FEATURES
    }
    other_profiles = [
        {
            feature: getattr(item, feature)
            for feature in TWIN_FEATURES
        }
        for item in others
    ]

    matches = find_similar_profiles(
        user_profile,
        other_profiles,
        top_n,
    )

    return {
        "status": "matching_completed",
        "matches": matches,
        "compared_profiles": len(other_profiles),
        "personal_data_shared": False,
        "live_identity": False,
        "clinical_validation": False,
        "limitation": (
            "Similarity uses consented anonymous numbers only. "
            "Names, emails and account ids are not returned. "
            "This is not a medical match."
        ),
    }
