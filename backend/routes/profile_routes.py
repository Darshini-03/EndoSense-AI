import math

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from database import db
from models import HealthProfile


profile_bp = Blueprint("profile", __name__)


# GET HEALTH PROFILE
@profile_bp.route("/profile", methods=["GET"])
@jwt_required()
def get_profile():

    user_id = int(get_jwt_identity())

    profile = HealthProfile.query.filter_by(
        user_id=user_id
    ).first()

    if not profile:
        return jsonify({
            "message": "Health profile not found"
        }), 404

    return jsonify({
        "user_id": profile.user_id,
        "age": profile.age,
        "height_cm": profile.height_cm,
        "weight_kg": profile.weight_kg,
        "waist_cm": profile.waist_cm
    }), 200


# CREATE OR UPDATE HEALTH PROFILE
@profile_bp.route("/profile", methods=["PUT"])
@jwt_required()
def update_profile():

    user_id = int(get_jwt_identity())

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "message": "JSON data required"
        }), 400

    allowed_fields = [
        "age",
        "height_cm",
        "weight_kg",
        "waist_cm"
    ]

    for field in data:
        if field not in allowed_fields:
            return jsonify({
                "message": f"Invalid field: {field}"
            }), 400

    profile = HealthProfile.query.filter_by(
        user_id=user_id
    ).first()

    if not profile:
        profile = HealthProfile(user_id=user_id)
        db.session.add(profile)

    try:
        for field in allowed_fields:
            if field in data:
                value = data[field]

                if value is None:
                    setattr(profile, field, None)
                    continue

                if isinstance(value, bool):
                    raise ValueError

                if field == "age":
                    if not isinstance(value, int):
                        raise ValueError

                    if not 18 <= value <= 100:
                        raise ValueError
                else:
                    if not isinstance(value, (int, float)):
                        raise ValueError

                    value = float(value)

                    limits = {
                        "height_cm": (80, 250),
                        "weight_kg": (20, 300),
                        "waist_cm": (30, 250)
                    }

                    minimum, maximum = limits[field]

                    if not math.isfinite(value):
                        raise ValueError

                    if not minimum <= value <= maximum:
                        raise ValueError

                setattr(profile, field, value)

    except (ValueError, TypeError):
        db.session.rollback()
        return jsonify({
            "message": "Please enter valid health measurements"
        }), 400

    db.session.commit()

    return jsonify({
        "message": "Health profile saved successfully",
        "user_id": profile.user_id,
        "age": profile.age,
        "height_cm": profile.height_cm,
        "weight_kg": profile.weight_kg,
        "waist_cm": profile.waist_cm
    }), 200
