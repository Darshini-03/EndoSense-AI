
import unittest

from datetime import date, timedelta

from flask import Flask
from flask_jwt_extended import JWTManager

from database import db

from models import (
    DailyHealthLog,
    LabReport,
    RiskAlert
)

from routes.auth_routes import auth_bp
from routes.alert_routes import alert_bp


class AlertTests(unittest.TestCase):

    def setUp(self):

        self.app = Flask(__name__)

        self.app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
            JWT_SECRET_KEY="alert-testing-secret-key-not-for-production"
        )

        db.init_app(self.app)

        JWTManager(self.app)

        self.app.register_blueprint(auth_bp)
        self.app.register_blueprint(alert_bp)

        self.context = self.app.app_context()
        self.context.push()

        self.addCleanup(self.context.pop)

        db.create_all()

        self.client = self.app.test_client()

        self.headers, self.user_id = self.create_user(
            "alerttest@example.com"
        )

        self.other_headers, self.other_user_id = (
            self.create_user("privacytest@example.com")
        )


    # CREATE TEMPORARY TEST USER
    def create_user(self, email):

        password = "AlertTestPassword123"

        response = self.client.post(
            "/register",
            json={
                "name": "Alert Test User",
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

        result = response.get_json()

        return (
            {
                "Authorization": (
                    "Bearer " + result["access_token"]
                )
            },
            result["user"]["user_id"]
        )


    # CREATE SAMPLE HEALTH LOGS
    def create_health_logs(self):

        for day in range(3):

            log = DailyHealthLog(
                user_id=self.user_id,
                log_date=(
                    date.today() - timedelta(days=day)
                ),
                sleep_hours=5,
                stress_level="high",
                energy_level="low",
                symptoms=["fatigue", "acne"]
            )

            db.session.add(log)

        db.session.commit()


    # CREATE PENDING LAB REPORT
    def create_lab_report(self):

        report = LabReport(
            user_id=self.user_id,
            report_name="Synthetic Test Report",
            processing_status="review_required"
        )

        db.session.add(report)

        db.session.commit()


    # GENERATE SAMPLE ALERTS
    def generate_sample_alerts(self):

        self.create_health_logs()
        self.create_lab_report()

        response = self.client.post(
            "/alerts/generate",
            headers=self.headers
        )

        self.assertEqual(
            response.status_code,
            200,
            response.get_json()
        )

        return response.get_json()["alerts"]


    # TEST 1: EMPTY ALERT LIST
    def test_01_empty_alerts(self):

        response = self.client.get(
            "/alerts",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        result = response.get_json()

        self.assertEqual(result["alerts"], [])
        self.assertEqual(result["unread_count"], 0)


    # TEST 2: GENERATE HEALTH ALERTS
    def test_02_generate_alerts(self):

        alerts = self.generate_sample_alerts()

        self.assertEqual(len(alerts), 5)

        alert_types = {
            alert["alert_type"]
            for alert in alerts
        }

        self.assertEqual(
            alert_types,
            {
                "sleep_pattern",
                "stress_pattern",
                "energy_pattern",
                "repeated_symptoms",
                "lab_review_pending"
            }
        )


    # TEST 3: DUPLICATE PREVENTION
    def test_03_duplicate_prevention(self):

        self.generate_sample_alerts()

        response = self.client.post(
            "/alerts/generate",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["generated_count"],
            0
        )


    # TEST 4: GET ALL ALERTS
    def test_04_get_all_alerts(self):

        self.generate_sample_alerts()

        response = self.client.get(
            "/alerts",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        result = response.get_json()

        self.assertEqual(result["total_alerts"], 5)
        self.assertEqual(result["unread_count"], 5)


    # TEST 5: GET SINGLE ALERT
    def test_05_get_single_alert(self):

        alerts = self.generate_sample_alerts()

        alert_id = alerts[0]["alert_id"]

        response = self.client.get(
            f"/alerts/{alert_id}",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["alert"]["alert_id"],
            alert_id
        )


    # TEST 6: MARK ALERT AS READ
    def test_06_mark_alert_read(self):

        alerts = self.generate_sample_alerts()

        alert_id = alerts[0]["alert_id"]

        response = self.client.put(
            f"/alerts/{alert_id}/read",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.get_json()["alert"]["is_read"]
        )


    # TEST 7: UNREAD AND READ FILTERS
    def test_07_unread_filter(self):

        alerts = self.generate_sample_alerts()

        alert_id = alerts[0]["alert_id"]

        response = self.client.put(
            f"/alerts/{alert_id}/read",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            "/alerts?unread=true",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["total_alerts"],
            4
        )

        response = self.client.get(
            "/alerts?unread=false",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["total_alerts"],
            1
        )


    # TEST 8: MARK ALL ALERTS AS READ
    def test_08_mark_all_read(self):

        self.generate_sample_alerts()

        response = self.client.put(
            "/alerts/read-all",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["updated_count"],
            5
        )

        response = self.client.get(
            "/alerts",
            headers=self.headers
        )

        self.assertEqual(
            response.get_json()["unread_count"],
            0
        )


    # TEST 9: DELETE ALERT
    def test_09_delete_alert(self):

        alerts = self.generate_sample_alerts()

        alert_id = alerts[0]["alert_id"]

        response = self.client.delete(
            f"/alerts/{alert_id}",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            f"/alerts/{alert_id}",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 404)


    # TEST 10: INVALID FILTER
    def test_10_invalid_filter(self):

        response = self.client.get(
            "/alerts?unread=invalid",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 400)


    # TEST 11: USER PRIVACY
    def test_11_user_privacy(self):

        alerts = self.generate_sample_alerts()

        alert_id = alerts[0]["alert_id"]

        response = self.client.get(
            f"/alerts/{alert_id}",
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.put(
            f"/alerts/{alert_id}/read",
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.delete(
            f"/alerts/{alert_id}",
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.get(
            "/alerts",
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["alerts"],
            []
        )

        response = self.client.post(
            "/alerts/generate",
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["generated_count"],
            0
        )


    # TEST 12: UNAUTHORIZED ACCESS
    def test_12_unauthorized_access(self):

        response = self.client.get("/alerts")

        self.assertEqual(response.status_code, 401)

        response = self.client.post("/alerts/generate")

        self.assertEqual(response.status_code, 401)


    # TEST 13: INSUFFICIENT HEALTH DATA
    def test_13_insufficient_data(self):

        log = DailyHealthLog(
            user_id=self.user_id,
            log_date=date.today(),
            sleep_hours=5,
            stress_level="high",
            energy_level="low",
            symptoms=["fatigue"]
        )

        db.session.add(log)
        db.session.commit()

        response = self.client.post(
            "/alerts/generate",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["generated_count"],
            0
        )


    # TEST 14: OLD HEALTH LOGS
    def test_14_old_health_logs(self):

        for day in range(8, 11):

            log = DailyHealthLog(
                user_id=self.user_id,
                log_date=(
                    date.today() - timedelta(days=day)
                ),
                sleep_hours=4,
                stress_level="high",
                energy_level="low",
                symptoms=["fatigue"]
            )

            db.session.add(log)

        db.session.commit()

        response = self.client.post(
            "/alerts/generate",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["generated_count"],
            0
        )


    # TEST 15: NO REMINDER FOR VERIFIED LAB REPORT
    def test_15_verified_lab_report(self):

        report = LabReport(
            user_id=self.user_id,
            report_name="Verified Synthetic Report",
            processing_status="verified"
        )

        db.session.add(report)
        db.session.commit()

        response = self.client.post(
            "/alerts/generate",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["generated_count"],
            0
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
