
import math
from pathlib import Path
from uuid import uuid4
from datetime import date

from flask import (
    Blueprint,
    request,
    jsonify,
    current_app
)

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from werkzeug.utils import secure_filename

from database import db
from models import LabReport

from services.ocr_service import (
    process_lab_report,
    ALLOWED_EXTENSIONS,
    MAX_FILE_SIZE,
    LAB_PATTERNS
)


lab_bp = Blueprint("lab", __name__)


# PRIVATE UPLOAD DIRECTORY
def get_upload_directory():

    directory = (
        Path(current_app.instance_path)
        / "lab_uploads"
    )

    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    return directory


# SERIALIZE LAB REPORT
def serialize_lab_report(report, include_text=False):

    result = {
        "lab_report_id": report.lab_report_id,
        "report_name": report.report_name,
        "report_date": (
            report.report_date.isoformat()
            if report.report_date else None
        ),
        "extracted_values": report.extracted_values,
        "analysis_result": report.analysis_result,
        "processing_status": report.processing_status,
        "created_at": report.created_at.isoformat()
    }

    if include_text:

        result["extracted_text"] = report.extracted_text

    return result


# UPLOAD AND PROCESS LAB REPORT
@lab_bp.route("/lab-reports", methods=["POST"])
@jwt_required()
def upload_lab_report():

    user_id = int(get_jwt_identity())

    if "file" not in request.files:

        return jsonify({
            "message": "Lab report file is required"
        }), 400

    uploaded_file = request.files["file"]

    if not uploaded_file.filename:

        return jsonify({
            "message": "No file selected"
        }), 400

    filename = secure_filename(
        uploaded_file.filename
    )

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:

        return jsonify({
            "message": "Only PDF, JPG, JPEG and PNG are allowed"
        }), 400

    report_name = request.form.get(
        "report_name", filename
    ).strip()

    if not report_name or len(report_name) > 150:

        return jsonify({
            "message": "Invalid report name"
        }), 400

    report_date = request.form.get("report_date")

    if report_date:

        try:

            parsed_date = date.fromisoformat(
                report_date
            )

            if parsed_date.isoformat() != report_date:
                raise ValueError()

            if parsed_date > date.today():
                raise ValueError()

            report_date = parsed_date

        except ValueError:

            return jsonify({
                "message": "Invalid report date"
            }), 400

    else:

        report_date = None

    # GENERATE UNIQUE PRIVATE FILE NAME
    stored_filename = (
        f"{uuid4().hex}{extension}"
    )

    file_path = (
        get_upload_directory()
        / stored_filename
    )

    try:

        uploaded_file.save(file_path)

        if file_path.stat().st_size == 0:

            file_path.unlink(missing_ok=True)

            return jsonify({
                "message": "Uploaded file is empty"
            }), 400

        if file_path.stat().st_size > MAX_FILE_SIZE:

            file_path.unlink(missing_ok=True)

            return jsonify({
                "message": "File exceeds the 10 MB limit"
            }), 413

        # PROCESS USING OCR SERVICE
        result = process_lab_report(file_path)

        if not result["success"]:

            file_path.unlink(missing_ok=True)

            return jsonify({
                "success": False,
                "message": result["message"]
            }), 422

        # SAVE REPORT INFORMATION
        report = LabReport(
            user_id=user_id,
            report_name=report_name,
            file_path=stored_filename,
            report_date=report_date,
            extracted_text=result["extracted_text"],
            extracted_values=result["extracted_values"],
            processing_status="review_required",
            analysis_result=None
        )

        db.session.add(report)
        db.session.commit()

    except Exception:

        db.session.rollback()

        file_path.unlink(missing_ok=True)

        return jsonify({
            "success": False,
            "message": "Unable to save lab report"
        }), 500

    return jsonify({
        "success": True,
        "message": "Lab report uploaded and processed successfully",
        "lab_report": serialize_lab_report(report),
        "total_values_detected": result[
            "total_values_detected"
        ],
        "warning": (
            "Verify extracted values against the original report."
        )
    }), 201


# GET ALL LAB REPORTS
@lab_bp.route("/lab-reports", methods=["GET"])
@jwt_required()
def get_lab_reports():

    user_id = int(get_jwt_identity())

    reports = LabReport.query.filter_by(
        user_id=user_id
    ).order_by(
        LabReport.created_at.desc()
    ).all()

    return jsonify({
        "success": True,
        "lab_reports": [
            serialize_lab_report(report)
            for report in reports
        ]
    }), 200


# GET SINGLE LAB REPORT
@lab_bp.route(
    "/lab-reports/<int:lab_report_id>",
    methods=["GET"]
)
@jwt_required()
def get_lab_report(lab_report_id):

    user_id = int(get_jwt_identity())

    report = LabReport.query.filter_by(
        lab_report_id=lab_report_id,
        user_id=user_id
    ).first()

    if not report:

        return jsonify({
            "message": "Lab report not found"
        }), 404

    return jsonify({
        "success": True,
        "lab_report": serialize_lab_report(
            report,
            include_text=True
        )
    }), 200


# VERIFY OR CORRECT EXTRACTED LAB VALUES
@lab_bp.route(
    "/lab-reports/<int:lab_report_id>/verify",
    methods=["PUT"]
)
@jwt_required()
def verify_lab_report(lab_report_id):

    user_id = int(get_jwt_identity())

    report = LabReport.query.filter_by(
        lab_report_id=lab_report_id,
        user_id=user_id
    ).first()

    if not report:

        return jsonify({
            "message": "Lab report not found"
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "message": "Valid JSON data required"
        }), 400

    if set(data) != {"verified_values"}:

        return jsonify({
            "message": "Only verified_values is allowed"
        }), 400

    values = data.get("verified_values")

    if not isinstance(values, dict) or not values:

        return jsonify({
            "message": "Verified laboratory values are required"
        }), 400

    verified_values = {}

    for test_name, measurement in values.items():

        if test_name not in LAB_PATTERNS:

            return jsonify({
                "message": f"Unsupported laboratory test: {test_name}"
            }), 400

        if not isinstance(measurement, dict):

            return jsonify({
                "message": f"Invalid measurement for {test_name}"
            }), 400

        value = measurement.get("value")
        unit = measurement.get("unit")

        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or value < 0
            or value > 1000000000
            or not math.isfinite(value)
        ):

            return jsonify({
                "message": f"Invalid value for {test_name}"
            }), 400

        if (
            not isinstance(unit, str)
            or not unit.strip()
            or len(unit) > 30
        ):

            return jsonify({
                "message": f"Valid unit required for {test_name}"
            }), 400

        verified_values[test_name] = {
            "value": float(value),
            "unit": unit.strip(),
            "verified": True
        }

    report.analysis_result = {
        "verified_values": verified_values,
        "verification_type": "user_confirmed",
        "clinical_validation": False
    }

    report.processing_status = "verified"

    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Laboratory values confirmed successfully",
        "lab_report": serialize_lab_report(report)
    }), 200


# DELETE LAB REPORT
@lab_bp.route(
    "/lab-reports/<int:lab_report_id>",
    methods=["DELETE"]
)
@jwt_required()
def delete_lab_report(lab_report_id):

    user_id = int(get_jwt_identity())

    report = LabReport.query.filter_by(
        lab_report_id=lab_report_id,
        user_id=user_id
    ).first()

    if not report:

        return jsonify({
            "message": "Lab report not found"
        }), 404

    try:

        if report.file_path:

            directory = get_upload_directory().resolve()

            file_path = (
                directory / report.file_path
            ).resolve()

            if file_path.parent != directory:

                return jsonify({
                    "message": "Invalid stored file path"
                }), 500

            file_path.unlink(missing_ok=True)

        db.session.delete(report)
        db.session.commit()

    except Exception:

        db.session.rollback()

        return jsonify({
            "message": "Unable to delete lab report"
        }), 500

    return jsonify({
        "success": True,
        "message": "Lab report deleted successfully"
    }), 200
