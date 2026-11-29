
import unittest

from flask import Flask
from flask_jwt_extended import JWTManager

from database import db
from models import DigitalTwinSimulation

from routes.auth_routes import auth_bp
from routes.digital_twin_routes import digital_twin_bp

from services.digital_twin_service import (
    calculate_lifestyle_score,
    simulate_lifestyle
)


class DigitalTwinTests(unittest.TestCase):

    def setUp(self):

        self.app = Flask(__name__)

        self.app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
            JWT_SECRET_KEY="digital-twin-test-secret-not-for-production"
        )

        db.init_app(self.app)
        JWTManager(self.app)

        self.app.register_blueprint(auth_bp)
        self.app.register_blueprint(digital_twin_bp)

        self.context = self.app.app_context()
        self.context.push()

        self.addCleanup(self.context.pop)

        db.create_all()

        self.client = self.app.test_client()

        self.headers = self.create_user(
            "twintest@example.com"
        )

        self.other_headers = self.create_user(
            "privacytest@example.com"
        )

        self.baseline = {
            "sleep_hours": 5,
            "stress_level": "high",
            "exercise_minutes": 10,
            "food_habits": "mixed"
        }

        self.changes = {
            "sleep_hours": 8,
            "stress_level": "low",
            "exercise_minutes": 30,
            "food_habits": "balanced"
        }

        self.payload = {
            "baseline_data": self.baseline,
            "lifestyle_changes": self.changes,
            "simulation_days": 14
        }


    # CREATE TEMPORARY TEST ACCOUNT
    def create_user(self, email):

        password = "DigitalTwinTest123"

        response = self.client.post(
            "/register",
            json={
                "name": "Digital Twin Test User",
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


    # CREATE SAMPLE SIMULATION
    def create_simulation(self, payload=None):

        response = self.client.post(
            "/digital-twin/simulate",
            headers=self.headers,
            json=(
                self.payload
                if payload is None
                else payload
            )
        )

        self.assertEqual(
            response.status_code,
            201,
            response.get_json()
        )

        return response.get_json()["simulation"]


    # TEST 1: BASELINE SCORE
    def test_01_baseline_score(self):

        score = calculate_lifestyle_score(
            self.baseline
        )

        self.assertEqual(score, 23)


    # TEST 2: SIMULATED SCORE
    def test_02_simulated_score(self):

        result = simulate_lifestyle(
            self.baseline,
            self.changes,
            14
        )

        self.assertEqual(
            result["baseline_score"], 23
        )

        self.assertEqual(
            result["simulated_score"], 100
        )

        self.assertEqual(
            result["score_difference"], 77
        )

        self.assertEqual(
            result["score_direction"], "higher"
        )


    # TEST 3: CREATE SIMULATION
    def test_03_create_simulation(self):

        simulation = self.create_simulation()

        self.assertEqual(
            simulation["simulation_days"], 14
        )

        self.assertEqual(
            simulation["baseline_score"], 23
        )

        self.assertEqual(
            simulation["simulated_score"], 100
        )

        self.assertIn(
            "simulation_id",
            simulation
        )


    # TEST 4: PARTIAL LIFESTYLE CHANGES
    def test_04_partial_changes(self):

        result = simulate_lifestyle(
            self.baseline,
            {"sleep_hours": 8},
            14
        )

        self.assertEqual(
            result["simulated_data"]["sleep_hours"],
            8
        )

        self.assertEqual(
            result["simulated_data"]["stress_level"],
            "high"
        )

        self.assertEqual(
            result["simulated_score"],
            53
        )

        self.assertEqual(
            self.baseline["sleep_hours"],
            5
        )


    # TEST 5: LOWER LIFESTYLE SCORE
    def test_05_lower_score(self):

        result = simulate_lifestyle(
            self.changes,
            self.baseline,
            14
        )

        self.assertEqual(
            result["score_direction"],
            "lower"
        )

        self.assertEqual(
            result["score_difference"],
            -77
        )


    # TEST 6: UNCHANGED SCORE
    def test_06_unchanged_score(self):

        result = simulate_lifestyle(
            self.baseline,
            {"sleep_hours": 5},
            14
        )

        self.assertEqual(
            result["score_difference"],
            0
        )

        self.assertEqual(
            result["score_direction"],
            "unchanged"
        )


    # TEST 7: GET ALL SIMULATIONS
    def test_07_get_all_simulations(self):

        self.create_simulation()

        response = self.client.get(
            "/digital-twin/simulations",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["total_simulations"],
            1
        )


    # TEST 8: GET SINGLE SIMULATION
    def test_08_get_single_simulation(self):

        simulation = self.create_simulation()

        simulation_id = simulation["simulation_id"]

        response = self.client.get(
            f"/digital-twin/simulations/{simulation_id}",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["simulation"]["simulation_id"],
            simulation_id
        )


    # TEST 9: INVALID SLEEP HOURS
    def test_09_invalid_sleep(self):

        payload = {
            **self.payload,
            "lifestyle_changes": {
                "sleep_hours": 30
            }
        }

        response = self.client.post(
            "/digital-twin/simulate",
            headers=self.headers,
            json=payload
        )

        self.assertEqual(response.status_code, 400)


    # TEST 10: INVALID SIMULATION DURATION
    def test_10_invalid_duration(self):

        payload = {
            **self.payload,
            "simulation_days": 100
        }

        response = self.client.post(
            "/digital-twin/simulate",
            headers=self.headers,
            json=payload
        )

        self.assertEqual(response.status_code, 400)


    # TEST 11: INVALID LIFESTYLE INPUTS
    def test_11_invalid_lifestyle_inputs(self):

        invalid_changes = [
            {"stress_level": "invalid"},
            {"exercise_minutes": -10},
            {"food_habits": "invalid"},
            {"sleep_hours": True},
            {"unknown_field": 100},
            {}
        ]

        for changes in invalid_changes:

            with self.subTest(changes=changes):

                payload = {
                    **self.payload,
                    "lifestyle_changes": changes
                }

                response = self.client.post(
                    "/digital-twin/simulate",
                    headers=self.headers,
                    json=payload
                )

                self.assertEqual(
                    response.status_code,
                    400
                )


    # TEST 12: MISSING BASELINE DATA
    def test_12_missing_baseline(self):

        response = self.client.post(
            "/digital-twin/simulate",
            headers=self.headers,
            json={
                "lifestyle_changes": self.changes
            }
        )

        self.assertEqual(response.status_code, 400)


    # TEST 13: USER PRIVACY
    def test_13_user_privacy(self):

        simulation = self.create_simulation()

        simulation_id = simulation["simulation_id"]

        url = (
            f"/digital-twin/simulations/{simulation_id}"
        )

        response = self.client.get(
            url,
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.delete(
            url,
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.get(
            "/digital-twin/simulations",
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["simulations"],
            []
        )


    # TEST 14: DELETE SIMULATION
    def test_14_delete_simulation(self):

        simulation = self.create_simulation()

        simulation_id = simulation["simulation_id"]

        url = (
            f"/digital-twin/simulations/{simulation_id}"
        )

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

        self.assertIsNone(
            db.session.get(
                DigitalTwinSimulation,
                simulation_id
            )
        )


    # TEST 15: UNAUTHORIZED ACCESS
    def test_15_unauthorized_access(self):

        response = self.client.get(
            "/digital-twin/simulations"
        )

        self.assertEqual(response.status_code, 401)

        response = self.client.post(
            "/digital-twin/simulate",
            json=self.payload
        )

        self.assertEqual(response.status_code, 401)


    # TEST 16: MEDICAL SAFETY DISCLAIMER
    def test_16_medical_disclaimer(self):

        simulation = self.create_simulation()

        result = simulation["simulation_result"]

        self.assertFalse(
            result["clinical_validation"]
        )

        self.assertIn(
            "disclaimer",
            result
        )

        self.assertEqual(
            result["simulation_type"],
            "rule_based_lifestyle"
        )


    # TEST 17: SCORE BOUNDARIES
    def test_17_score_boundaries(self):

        minimum = {
            "sleep_hours": 0,
            "stress_level": "high",
            "exercise_minutes": 0,
            "food_habits": "irregular"
        }

        maximum = {
            "sleep_hours": 8,
            "stress_level": "low",
            "exercise_minutes": 60,
            "food_habits": "balanced"
        }

        for data in [minimum, maximum]:

            score = calculate_lifestyle_score(data)

            self.assertGreaterEqual(score, 0)
            self.assertLessEqual(score, 100)


if __name__ == "__main__":

    unittest.main(verbosity=2)
