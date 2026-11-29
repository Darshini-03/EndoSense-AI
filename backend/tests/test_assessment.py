
import unittest

from flask import Flask
from flask_jwt_extended import JWTManager

from database import db
import models

from routes.auth_routes import auth_bp
from routes.assessment_routes import assessment_bp


class AssessmentTests(unittest.TestCase):

    def setUp(self):

        self.app = Flask(__name__)

        self.app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
            JWT_SECRET_KEY="assessment-test-key-only-123456-test-only-extension"
        )

        db.init_app(self.app)
        JWTManager(self.app)

        self.app.register_blueprint(auth_bp)
        self.app.register_blueprint(assessment_bp)

        self.context = self.app.app_context()
        self.context.push()
        self.addCleanup(self.context.pop)

        db.create_all()

        self.client = self.app.test_client()

        self.headers = self.create_user(
            "assessment@example.com"
        )

        self.other_headers = self.create_user(
            "other@example.com"
        )

        self.data = {
            "symptom_data": {
                "acne": True,
                "fatigue": True,
                "hair_loss": False,
                "irregular_periods": True,
                "excessive_thirst": False
            },
            "measurement_data": {
                "age": 21,
                "height_cm": 160,
                "weight_kg": 55,
                "waist_cm": 75
            },
            "additional_information": {
                "sleep_hours": 7,
                "stress_level": "moderate"
            }
        }

    def create_user(self, email):

        self.client.post(
            "/register",
            json={
                "name": "Test User",
                "email": email,
                "password": "TestPassword123"
            }
        )

        response = self.client.post(
            "/login",
            json={
                "email": email,
                "password": "TestPassword123"
            }
        )

        return {
            "Authorization":
                "Bearer " + response.get_json()["access_token"]
        }

    def submit(self):

        return self.client.post(
            "/assessments",
            headers=self.headers,
            json=self.data
        )

    def test_create_assessment(self):

        response = self.submit()

        self.assertIn(response.status_code, [200, 201])

        self.assertIn(
            "assessment_id",
            response.get_json()
        )

    def test_get_assessments(self):

        self.submit()

        response = self.client.get(
            "/assessments",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            len(response.get_json()["assessments"]),
            1
        )

    def test_get_single_assessment(self):

        assessment_id = self.submit().get_json()[
            "assessment_id"
        ]

        response = self.client.get(
            f"/assessments/{assessment_id}",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

    def test_invalid_age(self):

        self.data["measurement_data"]["age"] = -5

        self.assertEqual(
            self.submit().status_code, 400
        )

    def test_invalid_height(self):

        self.data["measurement_data"]["height_cm"] = 0

        self.assertEqual(
            self.submit().status_code, 400
        )

    def test_invalid_symptom(self):

        self.data["symptom_data"]["acne"] = "yes"

        self.assertEqual(
            self.submit().status_code, 400
        )

    def test_unknown_symptom(self):

        self.data["symptom_data"]["unknown_symptom"] = True

        self.assertEqual(
            self.submit().status_code, 400
        )

    def test_invalid_sleep(self):

        self.data["additional_information"]["sleep_hours"] = 30

        self.assertEqual(
            self.submit().status_code, 400
        )

    def test_user_id_injection(self):

        self.data["user_id"] = 999

        self.assertEqual(
            self.submit().status_code, 400
        )

    def test_assessment_privacy(self):

        assessment_id = self.submit().get_json()[
            "assessment_id"
        ]

        response = self.client.get(
            f"/assessments/{assessment_id}",
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 404)

    def test_unauthorized_access(self):

        response = self.client.get("/assessments")

        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
