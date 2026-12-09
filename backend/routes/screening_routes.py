
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity

from database import db
from models import ScreeningHistory, Assessment

from services.ml_service import (
    predict_risk,
    get_required_features,
    SUPPORTED_CATEGORIES
)


screening_bp = Blueprint("screening", __name__)


def serialize_screening(screening):

    return {
        "screening_id": screening.screening_id,
        "user_id": screening.user_id,
        "assessment_id": screening.assessment_id,
        "screening_category": screening.screening_category,
        "screening_result": screening.screening_result,
        "model_version": screening.model_version,
        "created_at": (
            screening.created_at.isoformat()
            if screening.created_at else None
        )
    }


# GET REQUIRED MODEL FEATURES
@screening_bp.route(
    "/screenings/features/<category>",
    methods=["GET"]
)
@jwt_required()
def screening_features(category):

    if category not in SUPPORTED_CATEGORIES:
        return jsonify({
            "message": "Invalid screening category"
        }), 400

    features = get_required_features(category)

    return jsonify({
        "success": True,
        "screening_category": category,
        "model_provided": bool(features),
        "required_features": features,
        "clinical_validation": False
    }), 200


# CREATE SCREENING RESULT
@screening_bp.route("/screenings", methods=["POST"])
@jwt_required()
def create_screening():

    user_id = int(get_jwt_identity())

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "message": "Valid JSON data required"
        }), 400

    required_fields = [
        "assessment_id",
        "screening_category",
        "input_data"
    ]

    for field in required_fields:

        if field not in data:
            return jsonify({
                "message": f"{field} is required"
            }), 400

    unexpected = set(data) - set(required_fields)

    if unexpected:
        return jsonify({
            "message": "Unexpected request fields",
            "fields": sorted(unexpected)
        }), 400

    assessment_id = data["assessment_id"]

    if type(assessment_id) is not int or assessment_id <= 0:
        return jsonify({
            "message": "Invalid assessment_id"
        }), 400

    category = data["screening_category"]

    if (
        not isinstance(category, str)
        or category not in SUPPORTED_CATEGORIES
    ):
        return jsonify({
            "message": "Invalid screening category"
        }), 400

    if not isinstance(data["input_data"], dict):
        return jsonify({
            "message": "input_data must be a JSON object"
        }), 400

    assessment = db.session.get(
        Assessment, assessment_id
    )

    if not assessment or assessment.user_id != user_id:
        return jsonify({
            "message": "Assessment not found"
        }), 404

    try:

        result = predict_risk(
            category,
            data["input_data"]
        )

        if result["status"] == "model_not_available":
            return jsonify({
                "success": False,
                "message": "Trained model is not available",
                "screening_result": result
            }), 503

        screening = ScreeningHistory(
            user_id=user_id,
            assessment_id=assessment_id,
            screening_category=category,
            screening_result=result,
            model_version=result["model_version"]
        )

        db.session.add(screening)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Screening completed successfully",
            "screening_id": screening.screening_id,
            "user_id": user_id,
            "screening": serialize_screening(screening)
        }), 201

    except ValueError as error:

        db.session.rollback()

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except FileNotFoundError:

        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Trained model is not available",
            "screening_result": {
                "screening_category": category,
                "status": "model_not_available",
                "prediction_class": None,
                "risk_level": None,
                "risk_probability": None,
                "model_version": None,
                "clinical_validation": False,
                "message": "Trained model is not available"
            }
        }), 503

    except Exception:

        db.session.rollback()

        current_app.logger.error(
            "Screening prediction or storage failed"
        )

        return jsonify({
            "success": False,
            "message": "Screening could not be completed"
        }), 503


# GET ALL SCREENING RESULTS
@screening_bp.route("/screenings", methods=["GET"])
@jwt_required()
def get_screenings():

    user_id = int(get_jwt_identity())

    screenings = ScreeningHistory.query.filter_by(
        user_id=user_id
    ).order_by(
        ScreeningHistory.created_at.desc()
    ).all()

    return jsonify({
        "screenings": [
            serialize_screening(screening)
            for screening in screenings
        ]
    }), 200


# GET ONE SCREENING RESULT
@screening_bp.route(
    "/screenings/<int:screening_id>",
    methods=["GET"]
)
@jwt_required()
def get_screening(screening_id):

    user_id = int(get_jwt_identity())

    screening = ScreeningHistory.query.filter_by(
        screening_id=screening_id,
        user_id=user_id
    ).first()

    if not screening:
        return jsonify({
            "message": "Screening result not found"
        }), 404

    return jsonify(
        serialize_screening(screening)
    ), 200


# DELETE SCREENING RESULT
@screening_bp.route(
    "/screenings/<int:screening_id>",
    methods=["DELETE"]
)
@jwt_required()
def delete_screening(screening_id):

    user_id = int(get_jwt_identity())

    screening = ScreeningHistory.query.filter_by(
        screening_id=screening_id,
        user_id=user_id
    ).first()

    if not screening:
        return jsonify({
            "message": "Screening result not found"
        }), 404

    db.session.delete(screening)
    db.session.commit()

    return jsonify({
        "message": "Screening result deleted successfully",
        "screening_id": screening_id
    }), 200
