
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import date
from sqlalchemy.exc import IntegrityError
import math

from database import db
from models import DailyHealthLog


daily_log_bp = Blueprint("daily_log", __name__)


# ALLOWED DAILY HEALTH FIELDS
HEALTH_FIELDS = {
    "sleep_hours",
    "stress_level",
    "water_intake_ml",
    "exercise_minutes",
    "mood",
    "energy_level",
    "symptoms",
    "menstrual_status",
    "notes"
}

ALLOWED_FIELDS = HEALTH_FIELDS | {"log_date"}


# CONVERT DAILY LOG INTO JSON
def serialize_daily_log(log):

    return {
        "daily_log_id": log.daily_log_id,
        "user_id": log.user_id,
        "log_date": log.log_date.isoformat(),
        "sleep_hours": log.sleep_hours,
        "stress_level": log.stress_level,
        "water_intake_ml": log.water_intake_ml,
        "exercise_minutes": log.exercise_minutes,
        "mood": log.mood,
        "energy_level": log.energy_level,
        "symptoms": log.symptoms,
        "menstrual_status": log.menstrual_status,
        "notes": log.notes
    }


# VALIDATE DATE FORMAT
def parse_date(value):

    if not isinstance(value, str):
        raise ValueError("Invalid date")

    parsed = date.fromisoformat(value)

    if parsed.isoformat() != value:
        raise ValueError("Invalid date format")

    return parsed


# REUSABLE DAILY HEALTH VALIDATION
def validate_daily_log(data, existing_log=None):

    if not isinstance(data, dict) or not data:
        return None, "Valid JSON data required"

    for field in data:
        if field not in ALLOWED_FIELDS:
            return None, f"Unexpected field: {field}"

    # Preserve existing values during update
    if existing_log is not None:

        validated = {
            field: getattr(existing_log, field)
            for field in HEALTH_FIELDS
        }

        validated["log_date"] = (
            existing_log.log_date.isoformat()
        )

    else:

        validated = {
            field: None
            for field in HEALTH_FIELDS
        }

        validated["log_date"] = date.today().isoformat()

    validated.update(data)

    # Validate log date
    try:
        log_date = parse_date(validated["log_date"])

    except (ValueError, TypeError):
        return None, "Invalid date. Use YYYY-MM-DD"

    if log_date > date.today():
        return None, "Log date cannot be in the future"

    validated["log_date"] = log_date

    # Validate sleep hours
    sleep = validated.get("sleep_hours")

    if sleep is not None:

        if (
            isinstance(sleep, bool)
            or not isinstance(sleep, (int, float))
            or not 0 <= sleep <= 24
            or not math.isfinite(sleep)
        ):
            return None, (
                "Sleep hours must be between 0 and 24"
            )

    # Validate stress level
    stress = validated.get("stress_level")

    if stress is not None:

        if stress not in ["low", "moderate", "high"]:
            return None, "Invalid stress level"

    # Validate water intake and exercise
    for field, maximum in [
        ("water_intake_ml", 20000),
        ("exercise_minutes", 1440)
    ]:

        value = validated.get(field)

        if value is not None:

            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or not 0 <= value <= maximum
            ):
                return None, f"Invalid {field}"

    # Validate energy level
    energy = validated.get("energy_level")

    if energy is not None:

        if energy not in ["low", "moderate", "high"]:
            return None, "Invalid energy level"

    # Validate symptoms
    symptoms = validated.get("symptoms")

    if symptoms is not None:

        if (
            not isinstance(symptoms, list)
            or len(symptoms) > 50
            or any(
                not isinstance(item, str)
                or not item.strip()
                or len(item) > 100
                for item in symptoms
            )
        ):
            return None, (
                "Symptoms must be a list of valid strings"
            )

    # Validate text fields
    for field, maximum in [
        ("mood", 30),
        ("menstrual_status", 30),
        ("notes", 2000)
    ]:

        value = validated.get(field)

        if value is not None:

            if (
                not isinstance(value, str)
                or len(value) > maximum
            ):
                return None, f"Invalid {field}"

    # Require at least one health field
    if not any(
        validated.get(field) is not None
        for field in HEALTH_FIELDS
    ):
        return None, "At least one health field is required"

    return validated, None


# CREATE DAILY HEALTH LOG
@daily_log_bp.route("/daily-logs", methods=["POST"])
@jwt_required()
def create_daily_log():

    user_id = int(get_jwt_identity())

    data = request.get_json(silent=True)

    validated, error = validate_daily_log(data)

    if error:
        return jsonify({
            "message": error
        }), 400

    existing_log = DailyHealthLog.query.filter_by(
        user_id=user_id,
        log_date=validated["log_date"]
    ).first()

    if existing_log:
        return jsonify({
            "message": (
                "Daily health log already exists for this date"
            )
        }), 409

    log = DailyHealthLog(
        user_id=user_id,
        **validated
    )

    db.session.add(log)

    try:
        db.session.commit()

    except IntegrityError:

        db.session.rollback()

        return jsonify({
            "message": "Daily health log could not be saved"
        }), 409

    return jsonify({
        "success": True,
        "message": "Daily health log saved successfully",
        "daily_log_id": log.daily_log_id
    }), 201


# GET DAILY HEALTH LOGS WITH DATE FILTERING
@daily_log_bp.route("/daily-logs", methods=["GET"])
@jwt_required()
def get_daily_logs():

    user_id = int(get_jwt_identity())

    query = DailyHealthLog.query.filter_by(
        user_id=user_id
    )

    log_date = request.args.get("date")
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")

    # Prevent conflicting filters
    if log_date is not None and (
        start_date is not None or end_date is not None
    ):
        return jsonify({
            "message": (
                "Use either date or start_date and end_date"
            )
        }), 400

    # Filter by a specific date
    if log_date is not None:

        try:
            selected_date = parse_date(log_date)

        except (ValueError, TypeError):
            return jsonify({
                "message": "Invalid date. Use YYYY-MM-DD"
            }), 400

        query = query.filter(
            DailyHealthLog.log_date == selected_date
        )

    # Filter by date range
    if start_date is not None or end_date is not None:

        if start_date is None or end_date is None:
            return jsonify({
                "message": (
                    "Both start_date and end_date are required"
                )
            }), 400

        try:

            start = parse_date(start_date)
            end = parse_date(end_date)

        except (ValueError, TypeError):
            return jsonify({
                "message": (
                    "Invalid date range. Use YYYY-MM-DD"
                )
            }), 400

        if start > end:
            return jsonify({
                "message": (
                    "start_date cannot be after end_date"
                )
            }), 400

        query = query.filter(
            DailyHealthLog.log_date >= start,
            DailyHealthLog.log_date <= end
        )

    logs = query.order_by(
        DailyHealthLog.log_date.desc()
    ).all()

    return jsonify({
        "daily_logs": [
            serialize_daily_log(log)
            for log in logs
        ]
    }), 200


# GET A SINGLE DAILY HEALTH LOG
@daily_log_bp.route(
    "/daily-logs/<int:daily_log_id>",
    methods=["GET"]
)
@jwt_required()
def get_daily_log(daily_log_id):

    user_id = int(get_jwt_identity())

    log = DailyHealthLog.query.filter_by(
        daily_log_id=daily_log_id,
        user_id=user_id
    ).first()

    if not log:
        return jsonify({
            "message": "Daily health log not found"
        }), 404

    return jsonify(
        serialize_daily_log(log)
    ), 200


# UPDATE DAILY HEALTH LOG
@daily_log_bp.route(
    "/daily-logs/<int:daily_log_id>",
    methods=["PUT"]
)
@jwt_required()
def update_daily_log(daily_log_id):

    user_id = int(get_jwt_identity())

    log = DailyHealthLog.query.filter_by(
        daily_log_id=daily_log_id,
        user_id=user_id
    ).first()

    if not log:
        return jsonify({
            "message": "Daily health log not found"
        }), 404

    data = request.get_json(silent=True)

    validated, error = validate_daily_log(
        data,
        existing_log=log
    )

    if error:
        return jsonify({
            "message": error
        }), 400

    # Prevent duplicate dates during update
    duplicate = DailyHealthLog.query.filter(
        DailyHealthLog.user_id == user_id,
        DailyHealthLog.log_date == validated["log_date"],
        DailyHealthLog.daily_log_id != daily_log_id
    ).first()

    if duplicate:
        return jsonify({
            "message": (
                "Daily health log already exists for this date"
            )
        }), 409

    # Update validated fields
    for field, value in validated.items():

        setattr(log, field, value)

    try:

        db.session.commit()

    except IntegrityError:

        db.session.rollback()

        return jsonify({
            "message": "Daily health log could not be updated"
        }), 409

    return jsonify({
        "success": True,
        "message": "Daily health log updated successfully",
        "daily_log": serialize_daily_log(log)
    }), 200


# DELETE DAILY HEALTH LOG
@daily_log_bp.route(
    "/daily-logs/<int:daily_log_id>",
    methods=["DELETE"]
)
@jwt_required()
def delete_daily_log(daily_log_id):

    user_id = int(get_jwt_identity())

    log = DailyHealthLog.query.filter_by(
        daily_log_id=daily_log_id,
        user_id=user_id
    ).first()

    if not log:
        return jsonify({
            "message": "Daily health log not found"
        }), 404

    db.session.delete(log)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Daily health log deleted successfully"
    }), 200
