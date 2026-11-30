
import unittest
import io
import tempfile

from pathlib import Path

import pymupdf

from PIL import Image, ImageDraw, ImageFont

from flask import Flask
from flask_jwt_extended import JWTManager

from database import db
from models import User, LabReport
from routes.auth_routes import auth_bp
from routes.lab_routes import lab_bp

from services.ocr_service import (
    check_ocr_available,
    extract_lab_values
)


class LabReportTests(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp_dir.cleanup)

        self.app = Flask(
            __name__,
            instance_path=self.temp_dir.name
        )

        self.app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
            JWT_SECRET_KEY="test-only-secret-key-not-for-production",
            MAX_CONTENT_LENGTH=11 * 1024 * 1024
        )

        db.init_app(self.app)
        JWTManager(self.app)

        self.app.register_blueprint(auth_bp)
        self.app.register_blueprint(lab_bp)

        self.context = self.app.app_context()
        self.context.push()

        self.addCleanup(self.context.pop)

        db.create_all()

        self.client = self.app.test_client()

        self.headers = self.create_user(
            "labtest@example.com"
        )

        self.other_headers = self.create_user(
            "privacytest@example.com"
        )


    # CREATE TEST USER
    def create_user(self, email):

        password = "LabTestPassword123"

        response = self.client.post(
            "/register",
            json={
                "name": "Lab Test User",
                "email": email,
                "password": password
            }
        )

        self.assertEqual(response.status_code, 201)

        response = self.client.post(
            "/login",
            json={
                "email": email,
                "password": password
            }
        )

        self.assertEqual(response.status_code, 200)

        return {
            "Authorization": (
                "Bearer " +
                response.get_json()["access_token"]
            )
        }


    # CREATE SYNTHETIC PDF
    def create_pdf(self):

        with pymupdf.open() as document:

            page = document.new_page()

            page.insert_text(
                (50, 50),
                "SYNTHETIC TEST REPORT\n"
                "TSH: 2.5 mIU/L\n"
                "HbA1c: 5.6 %\n"
                "Fasting Glucose: 95 mg/dL\n"
                "Total Cholesterol: 180 mg/dL",
                fontsize=14
            )

            return io.BytesIO(document.tobytes())


    # CREATE SYNTHETIC IMAGE
    def create_image(self):

        image = Image.new(
            "RGB",
            (1400, 600),
            "white"
        )

        draw = ImageDraw.Draw(image)

        font = ImageFont.truetype(
            r"C:\Windows\Fonts\arial.ttf",
            48
        )

        draw.multiline_text(
            (50, 50),
            "SYNTHETIC TEST REPORT\n"
            "TSH: 2.5 mIU/L\n"
            "HbA1c: 5.6 %\n"
            "Fasting Glucose: 95 mg/dL",
            fill="black",
            font=font,
            spacing=25
        )

        buffer = io.BytesIO()

        image.save(buffer, format="PNG")

        buffer.seek(0)

        return buffer


    # UPLOAD SAMPLE REPORT
    def upload_report(self):

        response = self.client.post(
            "/lab-reports",
            headers=self.headers,
            data={
                "file": (
                    self.create_pdf(),
                    "test_report.pdf"
                ),
                "report_name": "Synthetic Blood Test"
            },
            content_type="multipart/form-data"
        )

        self.assertEqual(
            response.status_code,
            201,
            response.get_json()
        )

        return response.get_json()["lab_report"]


    # TEST 1: OCR ENGINE
    def test_01_ocr_available(self):

        result = check_ocr_available()

        self.assertTrue(
            result["available"],
            result
        )


    # TEST 2: LAB VALUE EXTRACTION
    def test_02_value_extraction(self):

        values = extract_lab_values(
            "TSH: 2.5 mIU/L\n"
            "HbA1c: 5.6 %\n"
            "Fasting Glucose: 95 mg/dL"
        )

        self.assertEqual(
            values["tsh"][0]["value"], 2.5
        )

        self.assertEqual(
            values["hba1c"][0]["value"], 5.6
        )

        self.assertEqual(
            values["fasting_glucose"][0]["value"], 95
        )

        self.assertFalse(
            values["tsh"][0]["verified"]
        )


    # TEST 3: PDF UPLOAD
    def test_03_pdf_upload(self):

        report = self.upload_report()

        self.assertEqual(
            report["processing_status"],
            "review_required"
        )

        self.assertIn(
            "tsh",
            report["extracted_values"]
        )

        self.assertEqual(
            report["extracted_values"]["tsh"][0]["value"],
            2.5
        )


    # TEST 4: IMAGE OCR
    def test_04_image_upload(self):

        response = self.client.post(
            "/lab-reports",
            headers=self.headers,
            data={
                "file": (
                    self.create_image(),
                    "test_report.png"
                )
            },
            content_type="multipart/form-data"
        )

        self.assertEqual(
            response.status_code,
            201,
            response.get_json()
        )

        values = response.get_json()[
            "lab_report"
        ]["extracted_values"]

        self.assertIn("tsh", values)

        self.assertEqual(
            values["tsh"][0]["value"],
            2.5
        )


    # TEST 5: GET ALL REPORTS
    def test_05_get_all_reports(self):

        self.upload_report()

        response = self.client.get(
            "/lab-reports",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            len(response.get_json()["lab_reports"]),
            1
        )


    # TEST 6: GET SINGLE REPORT
    def test_06_get_single_report(self):

        report = self.upload_report()

        report_id = report["lab_report_id"]

        response = self.client.get(
            f"/lab-reports/{report_id}",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "extracted_text",
            response.get_json()["lab_report"]
        )


    # TEST 7: VERIFY LAB VALUES
    def test_07_verify_report(self):

        report = self.upload_report()

        report_id = report["lab_report_id"]

        response = self.client.put(
            f"/lab-reports/{report_id}/verify",
            headers=self.headers,
            json={
                "verified_values": {
                    "tsh": {
                        "value": 2.5,
                        "unit": "mIU/L"
                    },
                    "hba1c": {
                        "value": 5.6,
                        "unit": "%"
                    }
                }
            }
        )

        self.assertEqual(response.status_code, 200)

        result = response.get_json()["lab_report"]

        self.assertEqual(
            result["processing_status"],
            "verified"
        )

        self.assertFalse(
            result["analysis_result"]["clinical_validation"]
        )


    # TEST 8: INVALID LAB VALUE
    def test_08_invalid_value(self):

        report = self.upload_report()

        report_id = report["lab_report_id"]

        response = self.client.put(
            f"/lab-reports/{report_id}/verify",
            headers=self.headers,
            json={
                "verified_values": {
                    "tsh": {
                        "value": -10,
                        "unit": "mIU/L"
                    }
                }
            }
        )

        self.assertEqual(response.status_code, 400)


    # TEST 9: UNSUPPORTED FILE
    def test_09_invalid_file_type(self):

        response = self.client.post(
            "/lab-reports",
            headers=self.headers,
            data={
                "file": (
                    io.BytesIO(b"Invalid file"),
                    "test.txt"
                )
            },
            content_type="multipart/form-data"
        )

        self.assertEqual(response.status_code, 400)


    # TEST 10: MISSING FILE
    def test_10_missing_file(self):

        response = self.client.post(
            "/lab-reports",
            headers=self.headers,
            data={}
        )

        self.assertEqual(response.status_code, 400)


    # TEST 11: CORRUPTED PDF
    def test_11_corrupted_pdf(self):

        response = self.client.post(
            "/lab-reports",
            headers=self.headers,
            data={
                "file": (
                    io.BytesIO(b"Not a real PDF"),
                    "invalid.pdf"
                )
            },
            content_type="multipart/form-data"
        )

        self.assertEqual(response.status_code, 422)


    # TEST 12: FILE SIZE LIMIT
    def test_12_large_file(self):

        response = self.client.post(
            "/lab-reports",
            headers=self.headers,
            data={
                "file": (
                    io.BytesIO(
                        b"x" * (10 * 1024 * 1024 + 1)
                    ),
                    "large.pdf"
                )
            },
            content_type="multipart/form-data"
        )

        self.assertEqual(response.status_code, 413)


    # TEST 13: USER PRIVACY
    def test_13_user_privacy(self):

        report = self.upload_report()

        report_id = report["lab_report_id"]

        url = f"/lab-reports/{report_id}"

        response = self.client.get(
            url,
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.put(
            url + "/verify",
            headers=self.other_headers,
            json={
                "verified_values": {
                    "tsh": {
                        "value": 3,
                        "unit": "mIU/L"
                    }
                }
            }
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.delete(
            url,
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.get(
            "/lab-reports",
            headers=self.other_headers
        )

        self.assertEqual(
            response.get_json()["lab_reports"],
            []
        )


    # TEST 14: DELETE REPORT AND FILE
    def test_14_delete_report(self):

        report = self.upload_report()

        report_id = report["lab_report_id"]

        record = db.session.get(
            LabReport,
            report_id
        )

        file_path = (
            Path(self.app.instance_path)
            / "lab_uploads"
            / record.file_path
        )

        self.assertTrue(file_path.exists())

        response = self.client.delete(
            f"/lab-reports/{report_id}",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(file_path.exists())

        response = self.client.get(
            f"/lab-reports/{report_id}",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 404)


    # TEST 15: UNAUTHORIZED ACCESS
    def test_15_unauthorized_access(self):

        response = self.client.get(
            "/lab-reports"
        )

        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":

    unittest.main(verbosity=2)

