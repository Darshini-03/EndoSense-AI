from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import date

from database import db
from models import SymptomEntry, HealthMeasurement

tracking_bp = Blueprint("tracking", __name__)


def parse_log_date(value):
    if not value:
        return date.today()

    try:
        return date.fromisoformat(value)
    except (ValueError, TypeError):
        raise ValueError("Date must use YYYY-MM-DD format")


def optional_number(data, field, converter):
    value = data.get(field)

    if value is None or value == "":
        return None

    if isinstance(value, bool):
        raise ValueError(f"{field} must be a valid number")

    try:
        return converter(value)
    except (ValueError, TypeError):
        raise ValueError(f"{field} must be a valid number")


# ---------------- SYMPTOM TRACKING ----------------

@tracking_bp.route("/symptoms", methods=["POST"])
@jwt_required()
def add_symptom():
    data = request.get_json(silent=True) or {}

    name = data.get("symptom_name")

    if not isinstance(name, str) or not name.strip():
        return jsonify({"message": "Symptom name is required"}), 400

    try:
        severity = int(data.get("severity"))

        if not 1 <= severity <= 10:
            raise ValueError()

        log_date = parse_log_date(data.get("log_date"))

    except (ValueError, TypeError):
        return jsonify({
            "message": "Enter severity from 1 to 10 and a valid date"
        }), 400

    entry = SymptomEntry(
        user_id=int(get_jwt_identity()),
        symptom_name=name.strip(),
        severity=severity,
        log_date=log_date,
        duration=data.get("duration"),
        notes=data.get("notes")
    )

    db.session.add(entry)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Symptom saved successfully",
        "symptom_id": entry.symptom_id
    }), 201


@tracking_bp.route("/symptoms", methods=["GET"])
@jwt_required()
def get_symptoms():
    user_id = int(get_jwt_identity())

    entries = SymptomEntry.query.filter_by(
        user_id=user_id
    ).order_by(SymptomEntry.log_date.desc()).all()

    return jsonify({
        "symptoms": [
            {
                "symptom_id": item.symptom_id,
                "symptom_name": item.symptom_name,
                "severity": item.severity,
                "log_date": item.log_date.isoformat(),
                "duration": item.duration,
                "notes": item.notes
            }
            for item in entries
        ]
    }), 200


# ---------------- HEALTH DATA MONITORING ----------------

@tracking_bp.route("/health-data", methods=["POST"])
@jwt_required()
def add_health_data():
    data = request.get_json(silent=True) or {}

    try:
        weight = optional_number(data, "weight_kg", float)
        systolic = optional_number(data, "systolic_bp", int)
        diastolic = optional_number(data, "diastolic_bp", int)
        glucose = optional_number(data, "glucose_mg_dl", float)
        heart_rate = optional_number(data, "heart_rate_bpm", int)
        log_date = parse_log_date(data.get("log_date"))

    except ValueError as error:
        return jsonify({"message": str(error)}), 400

    values = [weight, systolic, diastolic, glucose, heart_rate]

    if all(value is None for value in values):
        return jsonify({
            "message": "Enter at least one health measurement"
        }), 400

    if weight is not None and weight <= 0:
        return jsonify({"message": "Weight must be positive"}), 400

    if systolic is not None and systolic <= 0:
        return jsonify({"message": "Systolic BP must be positive"}), 400

    if diastolic is not None and diastolic <= 0:
        return jsonify({"message": "Diastolic BP must be positive"}), 400

    if glucose is not None and glucose <= 0:
        return jsonify({"message": "Glucose must be positive"}), 400

    if heart_rate is not None and heart_rate <= 0:
        return jsonify({"message": "Heart rate must be positive"}), 400

    entry = HealthMeasurement(
        user_id=int(get_jwt_identity()),
        weight_kg=weight,
        systolic_bp=systolic,
        diastolic_bp=diastolic,
        glucose_mg_dl=glucose,
        heart_rate_bpm=heart_rate,
        log_date=log_date,
        notes=data.get("notes")
    )

    db.session.add(entry)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Health data saved successfully",
        "measurement_id": entry.measurement_id
    }), 201


@tracking_bp.route("/health-data", methods=["GET"])
@jwt_required()
def get_health_data():
    user_id = int(get_jwt_identity())

    entries = HealthMeasurement.query.filter_by(
        user_id=user_id
    ).order_by(HealthMeasurement.log_date.desc()).all()

    return jsonify({
        "health_data": [
            {
                "measurement_id": item.measurement_id,
                "weight_kg": item.weight_kg,
                "systolic_bp": item.systolic_bp,
                "diastolic_bp": item.diastolic_bp,
                "glucose_mg_dl": item.glucose_mg_dl,
                "heart_rate_bpm": item.heart_rate_bpm,
                "log_date": item.log_date.isoformat(),
                "notes": item.notes
            }
            for item in entries
        ]
    }), 200