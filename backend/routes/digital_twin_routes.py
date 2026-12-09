
from flask import Blueprint, request, jsonify

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from database import db

from models import DigitalTwinSimulation

from services.digital_twin_service import (
    simulate_lifestyle
)


digital_twin_bp = Blueprint(
    "digital_twin",
    __name__
)


# SERIALIZE SIMULATION
def serialize_simulation(record):

    return {
        "simulation_id": record.simulation_id,
        "baseline_data": record.baseline_data,
        "lifestyle_changes": record.lifestyle_changes,
        "simulation_days": record.simulation_days,
        "baseline_score": record.baseline_score,
        "simulated_score": record.simulated_score,
        "simulation_result": record.simulation_result,
        "model_version": record.model_version,
        "created_at": record.created_at.isoformat()
    }


# CREATE DIGITAL TWIN SIMULATION
@digital_twin_bp.route(
    "/digital-twin/simulate",
    methods=["POST"]
)
@jwt_required()
def create_simulation():

    user_id = int(get_jwt_identity())

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "message": "Valid JSON data required"
        }), 400

    allowed_fields = {
        "baseline_data",
        "lifestyle_changes",
        "simulation_days"
    }

    if set(data) - allowed_fields:

        return jsonify({
            "message": "Unexpected simulation field"
        }), 400

    baseline_data = data.get("baseline_data")

    lifestyle_changes = data.get(
        "lifestyle_changes"
    )

    simulation_days = data.get(
        "simulation_days", 14
    )

    try:

        result = simulate_lifestyle(
            baseline_data,
            lifestyle_changes,
            simulation_days
        )

    except ValueError as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    try:

        simulation = DigitalTwinSimulation(
            user_id=user_id,
            baseline_data=baseline_data,
            lifestyle_changes=lifestyle_changes,
            simulation_days=simulation_days,
            baseline_score=result["baseline_score"],
            simulated_score=result["simulated_score"],
            simulation_result=result,
            model_version=result["model_version"]
        )

        db.session.add(simulation)

        db.session.commit()

    except Exception:

        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Unable to save simulation"
        }), 500

    return jsonify({
        "success": True,
        "message": "Lifestyle simulation completed",
        "simulation": serialize_simulation(
            simulation
        )
    }), 201


# GET ALL SIMULATIONS
@digital_twin_bp.route(
    "/digital-twin/simulations",
    methods=["GET"]
)
@jwt_required()
def get_simulations():

    user_id = int(get_jwt_identity())

    records = DigitalTwinSimulation.query.filter_by(
        user_id=user_id
    ).order_by(
        DigitalTwinSimulation.created_at.desc()
    ).all()

    return jsonify({
        "success": True,
        "total_simulations": len(records),
        "simulations": [
            serialize_simulation(record)
            for record in records
        ]
    }), 200


# GET SINGLE SIMULATION
@digital_twin_bp.route(
    "/digital-twin/simulations/<int:simulation_id>",
    methods=["GET"]
)
@jwt_required()
def get_simulation(simulation_id):

    user_id = int(get_jwt_identity())

    record = DigitalTwinSimulation.query.filter_by(
        simulation_id=simulation_id,
        user_id=user_id
    ).first()

    if not record:

        return jsonify({
            "message": "Simulation not found"
        }), 404

    return jsonify({
        "success": True,
        "simulation": serialize_simulation(record)
    }), 200


# DELETE SIMULATION
@digital_twin_bp.route(
    "/digital-twin/simulations/<int:simulation_id>",
    methods=["DELETE"]
)
@jwt_required()
def delete_simulation(simulation_id):

    user_id = int(get_jwt_identity())

    record = DigitalTwinSimulation.query.filter_by(
        simulation_id=simulation_id,
        user_id=user_id
    ).first()

    if not record:

        return jsonify({
            "message": "Simulation not found"
        }), 404

    db.session.delete(record)

    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Simulation deleted successfully"
    }), 200

# DIGITAL TWIN V2 INTEGRATION
from services.digital_twin_v2_service import (
    simulate_lifestyle_v2
)


@digital_twin_bp.route(
    "/digital-twin/v2/simulate",
    methods=["POST"]
)
@jwt_required()
def create_simulation_v2():

    user_id = int(get_jwt_identity())

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Valid JSON data required"
        }), 400

    allowed_fields = {
        "baseline_data",
        "lifestyle_changes",
        "simulation_days"
    }

    if set(data) - allowed_fields:
        return jsonify({
            "success": False,
            "message": "Unexpected simulation field"
        }), 400

    baseline_data = data.get("baseline_data")

    lifestyle_changes = data.get(
        "lifestyle_changes"
    )

    simulation_days = data.get(
        "simulation_days", 14
    )

    try:

        result = simulate_lifestyle_v2(
            baseline_data,
            lifestyle_changes,
            simulation_days
        )

    except ValueError as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    try:

        simulation = DigitalTwinSimulation(
            user_id=user_id,
            baseline_data=baseline_data,
            lifestyle_changes=lifestyle_changes,
            simulation_days=simulation_days,
            baseline_score=result["baseline_score"],
            simulated_score=result["simulated_score"],
            simulation_result=result,
            model_version=result["model_version"]
        )

        db.session.add(simulation)
        db.session.commit()

    except Exception:

        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Unable to save simulation"
        }), 500

    return jsonify({
        "success": True,
        "message": "Digital Twin V2 simulation completed",
        "simulation": serialize_simulation(simulation)
    }), 201
