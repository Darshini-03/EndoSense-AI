
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import date, datetime, time, timedelta

from models import (
    Assessment,
    ScreeningHistory,
    FoodLog,
    DailyHealthLog
)

from routes.daily_log_routes import serialize_daily_log


history_bp = Blueprint("history", __name__)


# VALIDATE DATE FORMAT
def parse_date(value):

    parsed = date.fromisoformat(value)

    if parsed.isoformat() != value:
        raise ValueError("Invalid date format")

    return parsed


# SERIALIZE ASSESSMENT
def serialize_assessment(record):

    return {
        "assessment_id": record.assessment_id,
        "symptom_data": record.symptom_data,
        "measurement_data": record.measurement_data,
        "additional_information": record.additional_information,
        "created_at": record.created_at.isoformat()
    }


# SERIALIZE SCREENING
def serialize_screening(record):

    return {
        "screening_id": record.screening_id,
        "assessment_id": record.assessment_id,
        "screening_category": record.screening_category,
        "screening_result": record.screening_result,
        "model_version": record.model_version,
        "created_at": record.created_at.isoformat()
    }


# SERIALIZE FOOD LOG
def serialize_food_log(record):

    return {
        "food_log_id": record.food_log_id,
        "log_date": record.log_date.isoformat(),
        "meal_type": record.meal_type,
        "food_items": record.food_items,
        "notes": record.notes,
        "created_at": record.created_at.isoformat()
    }


# GET COMPLETE HEALTH HISTORY
@history_bp.route("/history", methods=["GET"])
@jwt_required()
def get_health_history():

    user_id = int(get_jwt_identity())

    history_type = request.args.get("type", "all")

    allowed_types = {
        "all",
        "assessments",
        "screenings",
        "food_logs",
        "daily_logs"
    }

    if history_type not in allowed_types:
        return jsonify({
            "message": "Invalid history type"
        }), 400

    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")

    start = None
    end = None

    # VALIDATE DATE RANGE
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

            start_datetime = datetime.combine(
                start, time.min
            )

            end_datetime = datetime.combine(
                end + timedelta(days=1), time.min
            )

        except (ValueError, TypeError, OverflowError):

            return jsonify({
                "message": "Invalid date range. Use YYYY-MM-DD"
            }), 400

        if start > end:

            return jsonify({
                "message": (
                    "start_date cannot be after end_date"
                )
            }), 400

    history = {}

    # ASSESSMENT HISTORY
    if history_type in ["all", "assessments"]:

        query = Assessment.query.filter_by(
            user_id=user_id
        )

        if start is not None:

            query = query.filter(
                Assessment.created_at >= start_datetime,
                Assessment.created_at < end_datetime
            )

        records = query.order_by(
            Assessment.created_at.desc()
        ).all()

        history["assessments"] = [
            serialize_assessment(record)
            for record in records
        ]

    # SCREENING HISTORY
    if history_type in ["all", "screenings"]:

        query = ScreeningHistory.query.filter_by(
            user_id=user_id
        )

        if start is not None:

            query = query.filter(
                ScreeningHistory.created_at >= start_datetime,
                ScreeningHistory.created_at < end_datetime
            )

        records = query.order_by(
            ScreeningHistory.created_at.desc()
        ).all()

        history["screenings"] = [
            serialize_screening(record)
            for record in records
        ]

    # FOOD LOG HISTORY
    if history_type in ["all", "food_logs"]:

        query = FoodLog.query.filter_by(
            user_id=user_id
        )

        if start is not None:

            query = query.filter(
                FoodLog.log_date >= start,
                FoodLog.log_date <= end
            )

        records = query.order_by(
            FoodLog.log_date.desc(),
            FoodLog.created_at.desc()
        ).all()

        history["food_logs"] = [
            serialize_food_log(record)
            for record in records
        ]

    # DAILY HEALTH LOG HISTORY
    if history_type in ["all", "daily_logs"]:

        query = DailyHealthLog.query.filter_by(
            user_id=user_id
        )

        if start is not None:

            query = query.filter(
                DailyHealthLog.log_date >= start,
                DailyHealthLog.log_date <= end
            )

        records = query.order_by(
            DailyHealthLog.log_date.desc()
        ).all()

        history["daily_logs"] = [
            serialize_daily_log(record)
            for record in records
        ]

    # GENERATE HISTORY SUMMARY
    summary = {
        category: len(records)
        for category, records in history.items()
    }

    summary["total_records"] = sum(
        summary.values()
    )

    return jsonify({
        "success": True,
        "user_id": user_id,
        "history_type": history_type,
        "summary": summary,
        "history": history
    }), 200
