from pathlib import Path
from uuid import uuid4

from flask import (
    Blueprint,
    current_app,
    jsonify,
    request,
    send_file,
)
from flask_jwt_extended import get_jwt_identity, jwt_required
from PIL import Image, UnidentifiedImageError
from werkzeug.utils import secure_filename

from database import db
from models import AdvancedFeatureRecord
from services.advanced_feature_service import (
    build_doctor_report_pdf,
    delete_twin_profile,
    match_anonymous_twins,
    run_diet_plan,
    run_image_analysis,
    run_period_estimate,
    run_smartwatch_analysis,
    run_symptom_patterns,
    run_voice_analysis,
    save_feature_record,
    save_twin_profile,
    serialize_record,
    symptom_records_from_logs,
    validate_twin_features,
)


advanced_bp = Blueprint("advanced", __name__)

IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_VOICE_BYTES = 8 * 1024 * 1024


def _user_id():
    return int(get_jwt_identity())


def _json_body():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        raise ValueError("Valid JSON data required")

    return data


def _store(user_id, feature_name, result):

    try:
        return save_feature_record(user_id, feature_name, result)
    except Exception:
        db.session.rollback()
        raise


def _owned_record(record_id, user_id):

    return AdvancedFeatureRecord.query.filter_by(
        record_id=record_id,
        user_id=user_id,
    ).first()


def _extension(filename):

    safe_name = secure_filename(filename or "")

    if "." not in safe_name:
        return ""

    return safe_name.rsplit(".", 1)[1].lower()


def _file_size(upload):

    upload.stream.seek(0, 2)
    size = upload.stream.tell()
    upload.stream.seek(0)
    return size


def _save_upload(upload, folder_name, allowed, max_bytes):

    extension = _extension(upload.filename)

    if extension not in allowed:
        raise ValueError("Unsupported file type")

    if _file_size(upload) > max_bytes:
        raise ValueError("Uploaded file is too large")

    if _file_size(upload) == 0:
        raise ValueError("Uploaded file is empty")

    directory = Path(current_app.instance_path) / folder_name
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{uuid4().hex}.{extension}"
    upload.save(path)
    return path


@advanced_bp.route("/image-analysis", methods=["POST"])
@jwt_required()
def analyze_image():

    upload = request.files.get("image")

    if upload is None or not upload.filename:
        return jsonify({
            "success": False,
            "message": "An image file is required in the image field"
        }), 400

    path = None

    try:
        path = _save_upload(
            upload,
            "image_uploads",
            IMAGE_EXTENSIONS,
            MAX_IMAGE_BYTES,
        )

        with Image.open(path) as image:
            image.verify()

        result = run_image_analysis(path)
        record = _store(_user_id(), "image_analysis", result)

    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except UnidentifiedImageError:
        return jsonify({
            "success": False,
            "message": "The file is not a supported image"
        }), 400

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Image analysis failed")
        return jsonify({
            "success": False,
            "message": "Image analysis could not be completed"
        }), 500

    finally:
        if path is not None:
            path.unlink(missing_ok=True)

    return jsonify({
        "success": True,
        "feature": "image_analysis",
        "experimental": True,
        "record": serialize_record(record),
    }), 200


@advanced_bp.route("/voice-analysis", methods=["POST"])
@jwt_required()
def analyze_voice_upload():

    upload = request.files.get("audio")

    if upload is None or not upload.filename:
        return jsonify({
            "success": False,
            "message": "A WAV file is required in the audio field"
        }), 400

    path = None

    try:
        path = _save_upload(
            upload,
            "voice_uploads",
            {"wav"},
            MAX_VOICE_BYTES,
        )
        result = run_voice_analysis(str(path))
        record = _store(_user_id(), "voice_analysis", result)

    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Voice analysis failed")
        return jsonify({
            "success": False,
            "message": "Voice analysis could not be completed"
        }), 500

    finally:
        if path is not None:
            path.unlink(missing_ok=True)

    return jsonify({
        "success": True,
        "feature": "voice_analysis",
        "experimental": True,
        "record": serialize_record(record),
    }), 200


@advanced_bp.route("/symptom-patterns", methods=["POST"])
@jwt_required()
def symptom_patterns():

    try:
        data = _json_body()

        if set(data) - {"records"}:
            raise ValueError("Unexpected request field")

        result = run_symptom_patterns(data.get("records"))
        record = _store(_user_id(), "symptom_patterns", result)

    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Symptom analysis failed")
        return jsonify({
            "success": False,
            "message": "Symptom analysis could not be completed"
        }), 500

    return jsonify({
        "success": True,
        "feature": "symptom_patterns",
        "experimental": True,
        "record": serialize_record(record),
    }), 200


@advanced_bp.route("/symptom-patterns/from-logs", methods=["GET"])
@jwt_required()
def symptom_patterns_from_logs():

    try:
        days = int(request.args.get("days", 30))
        result = symptom_records_from_logs(_user_id(), days)
    except (TypeError, ValueError) as error:
        message = str(error)
        if message.startswith("invalid literal"):
            message = "days must be an integer from 1 to 90"
        return jsonify({
            "success": False,
            "message": message
        }), 400

    return jsonify({
        "success": True,
        "feature": "symptom_patterns",
        "experimental": True,
        "analysis": result,
    }), 200


@advanced_bp.route("/diet-plan", methods=["POST"])
@jwt_required()
def diet_plan():

    try:
        data = _json_body()

        if set(data) - {"preference", "goal"}:
            raise ValueError("Unexpected request field")

        result = run_diet_plan(
            data.get("preference"),
            data.get("goal", "balanced"),
        )
        record = _store(_user_id(), "diet_plan", result)

    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Diet plan failed")
        return jsonify({
            "success": False,
            "message": "Diet plan could not be completed"
        }), 500

    return jsonify({
        "success": True,
        "feature": "indian_diet",
        "record": serialize_record(record),
    }), 200


@advanced_bp.route("/smartwatch/analyze", methods=["POST"])
@jwt_required()
def smartwatch_analyze():

    try:
        data = _json_body()

        if set(data) - {"records", "data_source"}:
            raise ValueError("Unexpected request field")

        result = run_smartwatch_analysis(
            data.get("records"),
            data.get("data_source", "manual_upload"),
        )
        record = _store(_user_id(), "smartwatch_analysis", result)

    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Smartwatch analysis failed")
        return jsonify({
            "success": False,
            "message": "Smartwatch analysis could not be completed"
        }), 500

    return jsonify({
        "success": True,
        "feature": "smartwatch_analysis",
        "live_sync": False,
        "record": serialize_record(record),
    }), 200


@advanced_bp.route("/period-predictor", methods=["POST"])
@jwt_required()
def period_predictor():

    try:
        data = _json_body()

        if set(data) - {"cycle_start_dates"}:
            raise ValueError("Unexpected request field")

        result = run_period_estimate(data.get("cycle_start_dates"))
        record = _store(_user_id(), "period_predictor", result)

    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Period estimate failed")
        return jsonify({
            "success": False,
            "message": "Period estimate could not be completed"
        }), 500

    return jsonify({
        "success": True,
        "feature": "period_predictor",
        "experimental": True,
        "record": serialize_record(record),
    }), 200


@advanced_bp.route("/doctor-report", methods=["GET"])
@jwt_required()
def doctor_report():

    try:
        days = int(request.args.get("days", 7))

        if not 1 <= days <= 90:
            raise ValueError("days must be an integer from 1 to 90")

        pdf = build_doctor_report_pdf(_user_id(), days)

    except ValueError as error:
        message = str(error)
        if message.startswith("invalid literal"):
            message = "days must be an integer from 1 to 90"
        return jsonify({
            "success": False,
            "message": message
        }), 400

    except Exception:
        current_app.logger.exception("Doctor report failed")
        return jsonify({
            "success": False,
            "message": "Report could not be generated"
        }), 500

    return send_file(
        pdf,
        mimetype="application/pdf",
        as_attachment=True,
        download_name="EndoSense-AI-screening-summary.pdf",
    )


@advanced_bp.route("/feature-records", methods=["GET"])
@jwt_required()
def feature_records():

    feature_name = request.args.get("feature_name")
    query = AdvancedFeatureRecord.query.filter_by(user_id=_user_id())

    if feature_name:
        if not isinstance(feature_name, str) or len(feature_name) > 40:
            return jsonify({
                "success": False,
                "message": "Invalid feature_name"
            }), 400
        query = query.filter_by(feature_name=feature_name)

    records = query.order_by(
        AdvancedFeatureRecord.created_at.desc()
    ).all()

    return jsonify({
        "success": True,
        "records": [serialize_record(record) for record in records],
    }), 200


@advanced_bp.route(
    "/feature-records/<int:record_id>",
    methods=["GET"],
)
@jwt_required()
def feature_record(record_id):

    record = _owned_record(record_id, _user_id())

    if record is None:
        return jsonify({
            "success": False,
            "message": "Record not found"
        }), 404

    return jsonify({
        "success": True,
        "record": serialize_record(record),
    }), 200


@advanced_bp.route(
    "/feature-records/<int:record_id>",
    methods=["DELETE"],
)
@jwt_required()
def delete_feature_record(record_id):

    record = _owned_record(record_id, _user_id())

    if record is None:
        return jsonify({
            "success": False,
            "message": "Record not found"
        }), 404

    db.session.delete(record)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Record deleted"
    }), 200


@advanced_bp.route("/community/twin-profile", methods=["POST"])
@jwt_required()
def twin_profile():

    try:
        features = validate_twin_features(_json_body())
        save_twin_profile(_user_id(), features)
    except ValueError as error:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Twin profile save failed")
        return jsonify({
            "success": False,
            "message": "Anonymous profile could not be saved"
        }), 500

    return jsonify({
        "success": True,
        "message": "Anonymous profile saved",
        "personal_data_shared": False,
    }), 201


@advanced_bp.route("/community/twin-profile", methods=["DELETE"])
@jwt_required()
def remove_twin_profile():

    deleted = delete_twin_profile(_user_id())

    if not deleted:
        return jsonify({
            "success": False,
            "message": "Anonymous profile not found"
        }), 404

    return jsonify({
        "success": True,
        "message": "Anonymous profile deleted"
    }), 200


@advanced_bp.route("/community/twin-matches", methods=["GET"])
@jwt_required()
def twin_matches():

    try:
        top_n = int(request.args.get("top_n", 3))
        result = match_anonymous_twins(_user_id(), top_n)
    except ValueError as error:
        message = str(error)
        if message.startswith("invalid literal"):
            message = "top_n must be an integer from 1 to 5"
        return jsonify({
            "success": False,
            "message": message
        }), 400
    except Exception:
        current_app.logger.exception("Twin matching failed")
        return jsonify({
            "success": False,
            "message": "Matching could not be completed"
        }), 500

    return jsonify({
        "success": True,
        "feature": "anonymous_twin_matching",
        "matching": result,
    }), 200
