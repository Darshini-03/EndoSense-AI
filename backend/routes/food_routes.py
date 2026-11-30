
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from database import db
from models import FoodLog
from datetime import date


food_bp = Blueprint("food", __name__)


# ADD FOOD ENTRY
@food_bp.route("/food-logs", methods=["POST"])
@jwt_required()
def add_food_log():

    user_id = int(get_jwt_identity())

    data = request.get_json()

    if not isinstance(data, dict):
        return jsonify({
            "message": "Valid JSON data required"
        }), 400

    required_fields = [
        "meal_type",
        "food_items"
    ]

    for field in required_fields:
        if field not in data:
            return jsonify({
                "message": f"{field} is required"
            }), 400

    allowed_meals = [
        "breakfast",
        "lunch",
        "dinner",
        "snacks"
    ]

    meal_type = data["meal_type"]

    if not isinstance(meal_type, str) or meal_type.lower() not in allowed_meals:
        return jsonify({
            "message": "Invalid meal type"
        }), 400

    if not isinstance(data["food_items"], list) or not data["food_items"]:
        return jsonify({
            "message": "food_items must be a non-empty list"
        }), 400

    log_date = date.today()

    if data.get("log_date"):
        try:
            log_date = date.fromisoformat(data["log_date"])
        except (ValueError, TypeError):
            return jsonify({
                "message": "Invalid date format. Use YYYY-MM-DD"
            }), 400

    food_log = FoodLog(
        user_id=user_id,
        log_date=log_date,
        meal_type=meal_type.lower(),
        food_items=data["food_items"],
        notes=data.get("notes")
    )

    db.session.add(food_log)
    db.session.commit()

    return jsonify({
        "message": "Food entry saved successfully",
        "food_log_id": food_log.food_log_id
    }), 201


# GET FOOD ENTRIES (ALL, DAILY OR DATE RANGE)
@food_bp.route("/food-logs", methods=["GET"])
@jwt_required()
def get_food_logs():

    user_id = int(get_jwt_identity())

    query = FoodLog.query.filter_by(
        user_id=user_id
    )

    # DAILY FILTER
    selected_date = request.args.get("date")

    # DATE RANGE FILTER (WEEKLY OR CUSTOM)
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")

    if selected_date and (start_date or end_date):
        return jsonify({
            "message": "Use either date or start_date and end_date"
        }), 400

    try:

        if selected_date:
            selected_date = date.fromisoformat(selected_date)

            query = query.filter(
                FoodLog.log_date == selected_date
            )

        elif start_date or end_date:

            if not start_date or not end_date:
                return jsonify({
                    "message": "Both start_date and end_date are required"
                }), 400

            start_date = date.fromisoformat(start_date)
            end_date = date.fromisoformat(end_date)

            if start_date > end_date:
                return jsonify({
                    "message": "start_date cannot be after end_date"
                }), 400

            query = query.filter(
                FoodLog.log_date >= start_date,
                FoodLog.log_date <= end_date
            )

    except (ValueError, TypeError):
        return jsonify({
            "message": "Invalid date format. Use YYYY-MM-DD"
        }), 400

    food_logs = query.order_by(
        FoodLog.log_date.desc(),
        FoodLog.created_at.desc()
    ).all()

    results = []

    for food in food_logs:
        results.append({
            "food_log_id": food.food_log_id,
            "log_date": food.log_date.isoformat(),
            "meal_type": food.meal_type,
            "food_items": food.food_items,
            "notes": food.notes,
            "created_at": (
                food.created_at.isoformat()
                if food.created_at else None
            )
        })

    return jsonify({
        "food_logs": results
    }), 200


# GET ONE FOOD ENTRY
@food_bp.route("/food-logs/<int:food_log_id>", methods=["GET"])
@jwt_required()
def get_food_log(food_log_id):

    user_id = int(get_jwt_identity())

    food = FoodLog.query.filter_by(
        food_log_id=food_log_id,
        user_id=user_id
    ).first()

    if not food:
        return jsonify({
            "message": "Food entry not found"
        }), 404

    return jsonify({
        "food_log_id": food.food_log_id,
        "user_id": food.user_id,
        "log_date": food.log_date.isoformat(),
        "meal_type": food.meal_type,
        "food_items": food.food_items,
        "notes": food.notes,
        "created_at": (
            food.created_at.isoformat()
            if food.created_at else None
        )
    }), 200


# UPDATE FOOD ENTRY
@food_bp.route("/food-logs/<int:food_log_id>", methods=["PUT"])
@jwt_required()
def update_food_log(food_log_id):

    user_id = int(get_jwt_identity())

    food = FoodLog.query.filter_by(
        food_log_id=food_log_id,
        user_id=user_id
    ).first()

    if not food:
        return jsonify({
            "message": "Food entry not found"
        }), 404

    data = request.get_json()

    if not isinstance(data, dict):
        return jsonify({
            "message": "Valid JSON data required"
        }), 400

    if "meal_type" in data:
        allowed_meals = [
            "breakfast",
            "lunch",
            "dinner",
            "snacks"
        ]

        if (
            not isinstance(data["meal_type"], str)
            or data["meal_type"].lower() not in allowed_meals
        ):
            return jsonify({
                "message": "Invalid meal type"
            }), 400

        food.meal_type = data["meal_type"].lower()

    if "food_items" in data:
        if not isinstance(data["food_items"], list) or not data["food_items"]:
            return jsonify({
                "message": "food_items must be a non-empty list"
            }), 400

        food.food_items = data["food_items"]

    if "log_date" in data:
        try:
            food.log_date = date.fromisoformat(data["log_date"])
        except (ValueError, TypeError):
            return jsonify({
                "message": "Invalid date format. Use YYYY-MM-DD"
            }), 400

    if "notes" in data:
        food.notes = data["notes"]

    db.session.commit()

    return jsonify({
        "message": "Food entry updated successfully",
        "food_log_id": food.food_log_id
    }), 200


# DELETE FOOD ENTRY
@food_bp.route("/food-logs/<int:food_log_id>", methods=["DELETE"])
@jwt_required()
def delete_food_log(food_log_id):

    user_id = int(get_jwt_identity())

    food = FoodLog.query.filter_by(
        food_log_id=food_log_id,
        user_id=user_id
    ).first()

    if not food:
        return jsonify({
            "message": "Food entry not found"
        }), 404

    db.session.delete(food)
    db.session.commit()

    return jsonify({
        "message": "Food entry deleted successfully",
        "food_log_id": food_log_id
    }), 200
