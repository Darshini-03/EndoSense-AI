
import unittest

from flask import Flask
from flask_jwt_extended import JWTManager

from database import db
import models

from routes.auth_routes import auth_bp
from routes.assessment_routes import assessment_bp
from routes.screening_routes import screening_bp


class ScreeningTests(unittest.TestCase):

    def setUp(self):

        self.app = Flask(__name__)

        self.app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
            JWT_SECRET_KEY="screening-test-key-only-1234567-test-only-extension"
        )

        db.init_app(self.app)
        JWTManager(self.app)

        self.app.register_blueprint(auth_bp)
        self.app.register_blueprint(assessment_bp)
        self.app.register_blueprint(screening_bp)

        self.context = self.app.app_context()
        self.context.push()
        self.addCleanup(self.context.pop)

        db.create_all()

        self.client = self.app.test_client()

        self.headers = self.create_user(
            "screening@example.com"
        )

        self.other_headers = self.create_user(
            "other@example.com"
        )

        response = self.client.post(
            "/assessments",
            headers=self.headers,
            json={
                "symptom_data": {
                    "acne": True,
                    "fatigue": True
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
        )

        self.assessment_id = response.get_json()[
            "assessment_id"
        ]

        self.data = {
            "assessment_id": self.assessment_id,
            "screening_category": "pcos",
            "input_data": {'I beta-HCG(mIU/mL)': 1.99, 'II beta-HCG(mIU/mL)': 1.99, 'AMH(ng/mL)': 2.07}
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
            "/screenings",
            headers=self.headers,
            json=self.data
        )

    def test_create_screening(self):

        response = self.submit()

        self.assertIn(response.status_code, [200, 201])

        self.assertIn(
            "screening_id",
            response.get_json()
        )

    def test_all_screening_categories(self):

        samples = {'pcos': {'I beta-HCG(mIU/mL)': 1.99, 'II beta-HCG(mIU/mL)': 1.99, 'AMH(ng/mL)': 2.07}, 'thyroid': {'T3_resin_uptake': 107, 'Total_serum_thyroxin': 10.1, 'Total_serum_triiodothyronine': 2.2, 'Basal_TSH': 0.9, 'Max_TSH_difference': 2.7}, 'diabetes': {'Pregnancies': 6, 'Glucose': 148, 'BloodPressure': 72, 'SkinThickness': 35, 'Insulin': 0, 'BMI': 33.6, 'DiabetesPedigreeFunction': 0.627, 'Age': 50}}

        expected = {
            "pcos": 0,
            "thyroid": 1,
            "diabetes": 1
        }

        for category, values in samples.items():
            with self.subTest(category=category):
                self.data["screening_category"] = category
                self.data["input_data"] = values

                response = self.submit()
                self.assertEqual(
                    response.status_code, 201,
                    response.get_json()
                )

                result = response.get_json()["screening"]["screening_result"]

                self.assertEqual(
                    result["prediction_class"],
                    expected[category]
                )
                self.assertFalse(result["clinical_validation"])
                self.assertIsNone(result["risk_probability"])

    def test_metabolic_prediction(self):
        self.data["screening_category"] = "metabolic"
        self.data["input_data"] = {'RIDAGEYR': 40, 'RIAGENDR': 2, 'RIDRETH3': 6, 'BMXBMI': 28.5, 'DMDEDUC2': 5, 'INDFMPIR': 3.0}
        response = self.submit()
        self.assertEqual(response.status_code, 201, response.get_json())
        result = response.get_json()["screening"]["screening_result"]
        self.assertEqual(result["prediction_class"], 0)
        self.assertEqual(result["status"], "prediction_completed")
        self.assertFalse(result["clinical_validation"])
        self.assertIsNone(result["risk_probability"])
        screening_id = response.get_json()["screening_id"]
        saved = self.client.get(
            f"/screenings/{screening_id}",
            headers=self.headers
        )
        self.assertEqual(saved.status_code, 200)

    def test_metabolic_missing_inputs(self):
        self.data["screening_category"] = "metabolic"
        self.data["input_data"] = {}
        self.assertEqual(self.submit().status_code, 400)

    def test_metabolic_invalid_category_code(self):
        self.data["screening_category"] = "metabolic"
        self.data["input_data"] = {'RIDAGEYR': 40, 'RIAGENDR': 2, 'RIDRETH3': 6, 'BMXBMI': 28.5, 'DMDEDUC2': 5, 'INDFMPIR': 3.0}
        self.data["input_data"]["RIAGENDR"] = 9
        self.assertEqual(self.submit().status_code, 400)

    def test_invalid_model_input(self):
        self.data["input_data"] = {}
        self.assertEqual(self.submit().status_code, 400)

    def test_invalid_numeric_input(self):
        self.data["input_data"]["AMH(ng/mL)"] = True
        self.assertEqual(self.submit().status_code, 400)

    def test_reject_client_prediction(self):
        self.data["screening_result"] = {"prediction_class": 1}
        self.assertEqual(self.submit().status_code, 400)

    def test_required_features(self):
        response = self.client.get(
            "/screenings/features/pcos",
            headers=self.headers
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["required_features"],
            list(self.data["input_data"])
        )

    def test_prevent_unauthorized_delete(self):
        response = self.submit()
        self.assertEqual(response.status_code, 201)
        screening_id = response.get_json()["screening_id"]

        response = self.client.delete(
            f"/screenings/{screening_id}",
            headers=self.other_headers
        )
        self.assertEqual(response.status_code, 404)

    def test_get_screenings(self):

        self.submit()

        response = self.client.get(
            "/screenings",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

    def test_get_single_screening(self):

        screening_id = self.submit().get_json()[
            "screening_id"
        ]

        response = self.client.get(
            f"/screenings/{screening_id}",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

    def test_invalid_category(self):

        self.data["screening_category"] = "invalid"

        self.assertEqual(
            self.submit().status_code, 400
        )

    def test_invalid_assessment(self):

        self.data["assessment_id"] = 999999

        self.assertEqual(
            self.submit().status_code, 404
        )

    def test_missing_result(self):

        del self.data["input_data"]

        self.assertEqual(
            self.submit().status_code, 400
        )

    def test_screening_privacy(self):

        screening_id = self.submit().get_json()[
            "screening_id"
        ]

        response = self.client.get(
            f"/screenings/{screening_id}",
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 404)

    def test_assessment_ownership(self):

        response = self.client.post(
            "/screenings",
            headers=self.other_headers,
            json=self.data
        )

        self.assertEqual(response.status_code, 404)

    def test_delete_screening(self):

        screening_id = self.submit().get_json()[
            "screening_id"
        ]

        url = f"/screenings/{screening_id}"

        response = self.client.delete(
            url,
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            url,
            headers=self.headers
        )

        self.assertEqual(response.status_code, 404)

    def test_unauthorized_access(self):

        response = self.client.get("/screenings")

        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
