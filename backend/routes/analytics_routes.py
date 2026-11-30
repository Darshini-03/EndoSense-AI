
from flask import Blueprint, request, jsonify

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from services.pattern_service import (
    analyze_health_patterns
)

from services.scoring_service import (
    calculate_endoscore
)

from services.report_service import (
    generate_health_report
)

from services.ml_service import (
    get_model_status
)


analytics_bp = Blueprint(
    "analytics", __name__
)


def get_days():

    try:

        days = int(
            request.args.get("days", 7)
        )

        if not 1 <= days <= 90:

            raise ValueError()

        return days

    except (ValueError, TypeError):

        raise ValueError(
            "Days must be between 1 and 90"
        )


@analytics_bp.route(
    "/health-patterns",
    methods=["GET"]
)
@jwt_required()
def health_patterns():

    try:

        result = analyze_health_patterns(
            int(get_jwt_identity()),
            get_days()
        )

        return jsonify({
            "success": True,
            "patterns": result
        }), 200

    except ValueError as error:

        return jsonify({
            "message": str(error)
        }), 400


@analytics_bp.route(
    "/endoscore",
    methods=["GET"]
)
@jwt_required()
def endoscore():

    try:

        result = calculate_endoscore(
            int(get_jwt_identity()),
            get_days()
        )

        return jsonify({
            "success": True,
            "score": result
        }), 200

    except ValueError as error:

        return jsonify({
            "message": str(error)
        }), 400


@analytics_bp.route(
    "/health-report",
    methods=["GET"]
)
@jwt_required()
def health_report():

    try:

        result = generate_health_report(
            int(get_jwt_identity()),
            get_days()
        )

        return jsonify({
            "success": True,
            "report": result
        }), 200

    except ValueError as error:

        return jsonify({
            "message": str(error)
        }), 400


@analytics_bp.route(
    "/ml-status",
    methods=["GET"]
)
@jwt_required()
def ml_status():

    return jsonify({
        "success": True,
        "status": get_model_status()
    }), 200
