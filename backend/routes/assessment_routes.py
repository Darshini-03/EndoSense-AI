
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from database import db
from models import Assessment
from utils.validators import validate_assessment


assessment_bp = Blueprint("assessment", __name__)


# CREATE NEW ASSESSMENT
@assessment_bp.route("/assessments", methods=["POST"])
@jwt_required()
def create_assessment():

    user_id = int(get_jwt_identity())

    data = request.get_json(silent=True)

    # Check JSON format
    if not isinstance(data, dict):
        return jsonify({
            "message": "Request must contain a valid JSON object"
        }), 400

    # Never accept user_id from the request
    if "user_id" in data:
        return jsonify({
            "message": "user_id must not be provided"
        }), 400

    # Validate assessment data
    errors = validate_assessment(data)

    if errors:
        return jsonify({
            "message": "Assessment validation failed",
            "errors": errors
        }), 400

    # Get assessment fields
    symptom_data = data.get("symptom_data")
    measurement_data = data.get("measurement_data")
    additional_information = data.get(
        "additional_information"
    )

    # Create assessment
    new_assessment = Assessment(
        user_id=user_id,
        symptom_data=symptom_data,
        measurement_data=measurement_data,
        additional_information=additional_information
    )

    try:
        db.session.add(new_assessment)
        db.session.commit()

    except Exception:
        db.session.rollback()

        return jsonify({
            "message": "Unable to save assessment"
        }), 500

    return jsonify({
        "message": "Assessment submitted successfully",
        "assessment_id": new_assessment.assessment_id,
        "user_id": new_assessment.user_id
    }), 201


# GET ALL ASSESSMENTS OF LOGGED-IN USER
@assessment_bp.route("/assessments", methods=["GET"])
@jwt_required()
def get_assessments():

    user_id = int(get_jwt_identity())

    assessments = Assessment.query.filter_by(
        user_id=user_id
    ).order_by(
        Assessment.created_at.desc()
    ).all()

    result = []

    for assessment in assessments:
        result.append({
            "assessment_id": assessment.assessment_id,
            "symptom_data": assessment.symptom_data,
            "measurement_data": assessment.measurement_data,
            "additional_information": assessment.additional_information,
            "created_at": assessment.created_at.isoformat()
            if assessment.created_at else None
        })

    return jsonify({
        "assessments": result
    }), 200


# GET ONE ASSESSMENT
@assessment_bp.route(
    "/assessments/<int:assessment_id>",
    methods=["GET"]
)
@jwt_required()
def get_assessment(assessment_id):

    user_id = int(get_jwt_identity())

    assessment = Assessment.query.filter_by(
        assessment_id=assessment_id,
        user_id=user_id
    ).first()

    if not assessment:
        return jsonify({
            "message": "Assessment not found"
        }), 404

    return jsonify({
        "assessment_id": assessment.assessment_id,
        "user_id": assessment.user_id,
        "symptom_data": assessment.symptom_data,
        "measurement_data": assessment.measurement_data,
        "additional_information": assessment.additional_information,
        "created_at": assessment.created_at.isoformat()
        if assessment.created_at else None
    }), 200
