
from flask import Blueprint, jsonify, request

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from database import db
from models import RiskAlert

from services.risk_alert_service import (
    check_red_flags,
    generate_health_alerts
)


alert_bp = Blueprint("alert", __name__)


# SERIALIZE ALERT
def serialize_alert(alert):

    return {
        "alert_id": alert.alert_id,
        "alert_type": alert.alert_type,
        "title": alert.title,
        "message": alert.message,
        "severity": alert.severity,
        "is_read": alert.is_read,
        "created_at": alert.created_at.isoformat()
    }


# GENERATE PERSONALIZED ALERTS
@alert_bp.route(
    "/alerts/generate",
    methods=["POST"]
)
@jwt_required()
def generate_alerts():

    user_id = int(get_jwt_identity())

    try:

        alerts = generate_health_alerts(user_id)

        return jsonify({
            "success": True,
            "message": "Health alert check completed",
            "generated_count": len(alerts),
            "alerts": [
                serialize_alert(alert)
                for alert in alerts
            ]
        }), 200

    except Exception:

        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Unable to generate health alerts"
        }), 500


# GET ALL ALERTS
@alert_bp.route("/alerts", methods=["GET"])
@jwt_required()
def get_alerts():

    user_id = int(get_jwt_identity())

    query = RiskAlert.query.filter_by(
        user_id=user_id
    )

    unread = request.args.get("unread")

    if unread is not None:

        if unread not in {"true", "false"}:

            return jsonify({
                "message": "unread must be true or false"
            }), 400

        query = query.filter_by(
            is_read=(unread == "false")
        )

    alerts = query.order_by(
        RiskAlert.created_at.desc()
    ).all()

    unread_count = RiskAlert.query.filter_by(
        user_id=user_id,
        is_read=False
    ).count()

    return jsonify({
        "success": True,
        "total_alerts": len(alerts),
        "unread_count": unread_count,
        "alerts": [
            serialize_alert(alert)
            for alert in alerts
        ]
    }), 200


# GET SINGLE ALERT
@alert_bp.route(
    "/alerts/<int:alert_id>",
    methods=["GET"]
)
@jwt_required()
def get_alert(alert_id):

    user_id = int(get_jwt_identity())

    alert = RiskAlert.query.filter_by(
        alert_id=alert_id,
        user_id=user_id
    ).first()

    if not alert:

        return jsonify({
            "message": "Alert not found"
        }), 404

    return jsonify({
        "success": True,
        "alert": serialize_alert(alert)
    }), 200


# MARK ALERT AS READ
@alert_bp.route(
    "/alerts/<int:alert_id>/read",
    methods=["PUT"]
)
@jwt_required()
def mark_alert_read(alert_id):

    user_id = int(get_jwt_identity())

    alert = RiskAlert.query.filter_by(
        alert_id=alert_id,
        user_id=user_id
    ).first()

    if not alert:

        return jsonify({
            "message": "Alert not found"
        }), 404

    alert.is_read = True

    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Alert marked as read",
        "alert": serialize_alert(alert)
    }), 200


# MARK ALL ALERTS AS READ
@alert_bp.route(
    "/alerts/read-all",
    methods=["PUT"]
)
@jwt_required()
def mark_all_alerts_read():

    user_id = int(get_jwt_identity())

    updated_count = RiskAlert.query.filter_by(
        user_id=user_id,
        is_read=False
    ).update({
        "is_read": True
    })

    db.session.commit()

    return jsonify({
        "success": True,
        "message": "All alerts marked as read",
        "updated_count": updated_count
    }), 200


# DELETE ALERT
@alert_bp.route(
    "/alerts/<int:alert_id>",
    methods=["DELETE"]
)
@jwt_required()
def delete_alert(alert_id):

    user_id = int(get_jwt_identity())

    alert = RiskAlert.query.filter_by(
        alert_id=alert_id,
        user_id=user_id
    ).first()

    if not alert:

        return jsonify({
            "message": "Alert not found"
        }), 404

    db.session.delete(alert)

    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Alert deleted successfully"
    }), 200


# RED FLAG SOS PHRASE CHECK
@alert_bp.route("/alerts/sos", methods=["POST"])
@jwt_required()
def red_flag_sos():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Valid JSON data required"
        }), 400

    if set(data) - {"symptoms"}:
        return jsonify({
            "success": False,
            "message": "Unexpected request field"
        }), 400

    try:
        result = check_red_flags(data.get("symptoms"))
    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    return jsonify({
        "success": True,
        "feature": "red_flag_sos",
        "check": result
    }), 200
