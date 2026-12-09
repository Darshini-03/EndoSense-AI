import io
import unittest
import wave

from flask import Flask
from flask_jwt_extended import JWTManager
from PIL import Image

from database import db
import models

from routes.advanced_routes import advanced_bp
from routes.alert_routes import alert_bp
from routes.assessment_routes import assessment_bp
from routes.auth_routes import auth_bp
from routes.daily_log_routes import daily_log_bp
from routes.digital_twin_routes import digital_twin_bp
from routes.screening_routes import screening_bp


class AdvancedIntegrationTests(unittest.TestCase):

    def setUp(self):

        self.app = Flask(__name__)
        self.app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
            JWT_SECRET_KEY="advanced-integration-test-key-only",
        )

        db.init_app(self.app)
        JWTManager(self.app)

        for blueprint in (
            auth_bp,
            assessment_bp,
            screening_bp,
            alert_bp,
            digital_twin_bp,
            daily_log_bp,
            advanced_bp,
        ):
            self.app.register_blueprint(blueprint)

        self.context = self.app.app_context()
        self.context.push()
        self.addCleanup(self.context.pop)
        db.create_all()
        self.client = self.app.test_client()
        self.headers = self.create_user("advanced@example.com")
        self.other_headers = self.create_user("other-advanced@example.com")

    def create_user(self, email):

        self.client.post(
            "/register",
            json={
                "name": "Test User",
                "email": email,
                "password": "TestPassword123",
            },
        )
        response = self.client.post(
            "/login",
            json={
                "email": email,
                "password": "TestPassword123",
            },
        )
        return {
            "Authorization": "Bearer " + response.get_json()["access_token"]
        }

    def png_bytes(self):

        buffer = io.BytesIO()
        Image.new("RGB", (32, 32), (90, 140, 180)).save(buffer, format="PNG")
        buffer.seek(0)
        return buffer

    def wav_bytes(self):

        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(8000)
            audio.writeframes(b"\x00\x00" * 800)
        buffer.seek(0)
        return buffer

    def test_image_analysis_and_privacy(self):

        response = self.client.post(
            "/image-analysis",
            headers=self.headers,
            data={"image": (self.png_bytes(), "face.png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        body = response.get_json()
        analysis = body["record"]["result"]
        self.assertTrue(analysis["experimental"])
        self.assertFalse(analysis["detects_hormonal_disease"])
        self.assertIn("average_brightness", analysis)
        record_id = body["record"]["record_id"]

        hidden = self.client.get(
            f"/feature-records/{record_id}",
            headers=self.other_headers,
        )
        self.assertEqual(hidden.status_code, 404)

    def test_unsupported_image_upload(self):

        response = self.client.post(
            "/image-analysis",
            headers=self.headers,
            data={"image": (io.BytesIO(b"hello"), "notes.txt")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 400)

    def test_voice_analysis(self):

        response = self.client.post(
            "/voice-analysis",
            headers=self.headers,
            data={"audio": (self.wav_bytes(), "sample.wav")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        analysis = response.get_json()["record"]["result"]
        self.assertEqual(analysis["status"], "voice_analysis_completed")
        self.assertTrue(analysis["experimental"])
        self.assertFalse(analysis["detects_hormonal_disease"])

    def test_unsupported_voice_upload(self):

        response = self.client.post(
            "/voice-analysis",
            headers=self.headers,
            data={"audio": (io.BytesIO(b"not wav"), "sample.mp3")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 400)

    def test_symptom_patterns(self):

        response = self.client.post(
            "/symptom-patterns",
            headers=self.headers,
            json={
                "records": [
                    {
                        "date": "2026-01-01",
                        "sleep_hours": 6,
                        "fatigue": "yes",
                    },
                    {
                        "date": "2026-01-02",
                        "sleep_hours": 8,
                        "fatigue": "no",
                    },
                ]
            },
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        result = response.get_json()["record"]["result"]
        self.assertEqual(result["status"], "analysis_completed")
        self.assertEqual(result["symptom_frequency"]["fatigue"], 1)

        invalid = self.client.post(
            "/symptom-patterns",
            headers=self.headers,
            json={"records": []},
        )
        self.assertEqual(invalid.status_code, 400)

    def test_symptom_patterns_from_logs_without_history(self):

        response = self.client.get(
            "/symptom-patterns/from-logs",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["analysis"]["status"],
            "insufficient_data",
        )

    def test_diet_plan(self):

        response = self.client.post(
            "/diet-plan",
            headers=self.headers,
            json={"preference": "vegetarian", "goal": "balanced"},
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        plan = response.get_json()["record"]["result"]
        self.assertIn("meal_plan", plan)
        self.assertFalse(plan["medical_diet"])

        rejected = self.client.post(
            "/diet-plan",
            headers=self.headers,
            json={"preference": "keto"},
        )
        self.assertEqual(rejected.status_code, 400)

    def test_red_flag_sos(self):

        urgent = self.client.post(
            "/alerts/sos",
            headers=self.headers,
            json={"symptoms": ["chest pain"]},
        )
        self.assertEqual(urgent.status_code, 200)
        check = urgent.get_json()["check"]
        self.assertTrue(check["urgent_care_suggested"])
        self.assertIsNone(check["risk_score"])
        self.assertFalse(check["clinical_validation"])

        calm = self.client.post(
            "/alerts/sos",
            headers=self.headers,
            json={"symptoms": ["mild fatigue"]},
        )
        self.assertFalse(calm.get_json()["check"]["urgent_care_suggested"])

        invalid = self.client.post(
            "/alerts/sos",
            headers=self.headers,
            json={"symptoms": []},
        )
        self.assertEqual(invalid.status_code, 400)

    def test_smartwatch_manual_only(self):

        response = self.client.post(
            "/smartwatch/analyze",
            headers=self.headers,
            json={
                "data_source": "manual_upload",
                "records": [
                    {
                        "date": "2026-01-01",
                        "steps": 4000,
                        "sleep_hours": 7,
                        "heart_rate": 72,
                        "active_minutes": 20,
                    }
                ],
            },
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        result = response.get_json()["record"]["result"]
        self.assertFalse(result["live_sync"])
        self.assertEqual(result["status"], "analysis_completed")

        live = self.client.post(
            "/smartwatch/analyze",
            headers=self.headers,
            json={
                "data_source": "live",
                "records": [],
            },
        )
        self.assertEqual(live.status_code, 400)

    def test_period_predictor(self):

        short = self.client.post(
            "/period-predictor",
            headers=self.headers,
            json={"cycle_start_dates": ["2026-01-01", "2026-01-29"]},
        )
        self.assertEqual(short.status_code, 200)
        self.assertEqual(
            short.get_json()["record"]["result"]["status"],
            "insufficient_data",
        )

        response = self.client.post(
            "/period-predictor",
            headers=self.headers,
            json={
                "cycle_start_dates": [
                    "2026-01-01",
                    "2026-01-29",
                    "2026-02-27",
                ]
            },
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        result = response.get_json()["record"]["result"]
        self.assertEqual(result["status"], "estimate_generated")
        self.assertTrue(result["experimental"])
        self.assertFalse(result["exam_forecast"])
        self.assertIn("predicted_next_period", result)

    def test_doctor_report_pdf(self):

        response = self.client.get(
            "/doctor-report",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "application/pdf")
        self.assertTrue(response.data.startswith(b"%PDF"))

    def test_anonymous_twin_matching(self):

        profile = {
            "consent": True,
            "sleep_hours": 7,
            "stress_level": 4,
            "cycle_length": 28,
            "acne_score": 3,
            "fatigue_score": 5,
            "cravings_score": 2,
        }
        saved = self.client.post(
            "/community/twin-profile",
            headers=self.headers,
            json=profile,
        )
        self.assertEqual(saved.status_code, 201, saved.get_json())

        denied = self.client.post(
            "/community/twin-profile",
            headers=self.other_headers,
            json={**profile, "consent": False},
        )
        self.assertEqual(denied.status_code, 400)

        other = dict(profile)
        other["sleep_hours"] = 6
        other["fatigue_score"] = 6
        self.client.post(
            "/community/twin-profile",
            headers=self.other_headers,
            json=other,
        )

        matches = self.client.get(
            "/community/twin-matches",
            headers=self.headers,
        )
        self.assertEqual(matches.status_code, 200, matches.get_json())
        matching = matches.get_json()["matching"]
        self.assertEqual(matching["compared_profiles"], 1)
        self.assertFalse(matching["personal_data_shared"])
        self.assertEqual(len(matching["matches"]), 1)
        self.assertNotIn("email", matching["matches"][0])
        self.assertNotIn("user_id", matching["matches"][0])

    def test_digital_twin_still_available(self):

        response = self.client.post(
            "/digital-twin/simulate",
            headers=self.headers,
            json={
                "baseline_data": {
                    "sleep_hours": 5,
                    "stress_level": "high",
                    "exercise_minutes": 10,
                    "food_habits": "irregular",
                },
                "lifestyle_changes": {
                    "sleep_hours": 8,
                    "stress_level": "low",
                },
                "simulation_days": 14,
            },
        )
        self.assertEqual(response.status_code, 201, response.get_json())
        result = response.get_json()["simulation"]["simulation_result"]
        self.assertFalse(result["clinical_validation"])
        self.assertGreater(
            result["simulated_score"],
            result["baseline_score"],
        )

    def test_screening_modules_all_four_models(self):

        assessment = self.client.post(
            "/assessments",
            headers=self.headers,
            json={
                "symptom_data": {"fatigue": True},
                "measurement_data": {
                    "age": 24,
                    "height_cm": 160,
                    "weight_kg": 60,
                    "waist_cm": 75,
                },
            },
        )
        assessment_id = assessment.get_json()["assessment_id"]
        samples = {
            "pcos": {
                "I beta-HCG(mIU/mL)": 1.99,
                "II beta-HCG(mIU/mL)": 1.99,
                "AMH(ng/mL)": 2.07,
            },
            "thyroid": {
                "T3_resin_uptake": 107,
                "Total_serum_thyroxin": 10.1,
                "Total_serum_triiodothyronine": 2.2,
                "Basal_TSH": 0.9,
                "Max_TSH_difference": 2.7,
            },
            "diabetes": {
                "Pregnancies": 6,
                "Glucose": 148,
                "BloodPressure": 72,
                "SkinThickness": 35,
                "Insulin": 0,
                "BMI": 33.6,
                "DiabetesPedigreeFunction": 0.627,
                "Age": 50,
            },
        }

        for category, values in samples.items():
            response = self.client.post(
                "/screenings",
                headers=self.headers,
                json={
                    "assessment_id": assessment_id,
                    "screening_category": category,
                    "input_data": values,
                },
            )
            self.assertEqual(
                response.status_code, 201, response.get_json()
            )
            result = response.get_json()["screening"]["screening_result"]
            self.assertIsInstance(result["prediction_class"], int)
            self.assertIsNone(result["risk_probability"])
            self.assertIsNone(result["risk_level"])
            self.assertFalse(result["clinical_validation"])

        metabolic = self.client.post(
            "/screenings",
            headers=self.headers,
            json={
                "assessment_id": assessment_id,
                "screening_category": "metabolic",
                "input_data": {'RIDAGEYR': 40, 'RIAGENDR': 2, 'RIDRETH3': 6, 'BMXBMI': 28.5, 'DMDEDUC2': 5, 'INDFMPIR': 3.0},
            },
        )
        self.assertEqual(metabolic.status_code, 201, metabolic.get_json())
        result = metabolic.get_json()["screening"]["screening_result"]
        self.assertEqual(result["status"], "prediction_completed")
        self.assertEqual(result["prediction_class"], 0)
        self.assertIsNone(result["risk_probability"])
        self.assertFalse(result["clinical_validation"])

    def test_missing_jwt_on_new_endpoints(self):

        endpoints = [
            ("post", "/image-analysis"),
            ("post", "/voice-analysis"),
            ("post", "/symptom-patterns"),
            ("get", "/symptom-patterns/from-logs"),
            ("post", "/diet-plan"),
            ("post", "/alerts/sos"),
            ("post", "/smartwatch/analyze"),
            ("post", "/period-predictor"),
            ("get", "/doctor-report"),
            ("post", "/community/twin-profile"),
            ("get", "/community/twin-matches"),
            ("post", "/digital-twin/simulate"),
            ("post", "/screenings"),
        ]

        for method, endpoint in endpoints:
            response = getattr(self.client, method)(endpoint)
            self.assertEqual(response.status_code, 401, endpoint)

    def test_reference_digital_twin_engine_imports(self):

        from digital_twin.digital_twin_engine import simulate_lifestyle

        result = simulate_lifestyle(
            {
                "sleep_hours": 6,
                "exercise_minutes": 20,
                "stress_level_score": 2,
                "water_intake_liters": 2,
                "daily_steps": 5000,
                "food_habits": "mixed",
            },
            {"sleep_hours": 8},
            14,
        )
        self.assertFalse(result["clinical_validation"])
        self.assertIn("baseline_score", result)


if __name__ == "__main__":
    unittest.main()
