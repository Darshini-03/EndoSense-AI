
import unittest
from datetime import date, timedelta
from uuid import uuid4

from app import app
from database import db
from models import User, DailyHealthLog


class DailyLogTests(unittest.TestCase):

    def setUp(self):

        app.config["TESTING"] = True

        self.client = app.test_client()
        self.password = uuid4().hex
        self.emails = []

        self.headers = self.create_test_user()
        self.other_headers = self.create_test_user()

        self.today = date.today().isoformat()

        self.yesterday = (
            date.today() - timedelta(days=1)
        ).isoformat()

        self.sample_data = {
            "log_date": self.today,
            "sleep_hours": 7.5,
            "stress_level": "moderate",
            "water_intake_ml": 2000,
            "exercise_minutes": 30,
            "mood": "good",
            "energy_level": "moderate",
            "symptoms": ["fatigue", "acne"],
            "menstrual_status": "regular",
            "notes": "Automated testing"
        }


    # CREATE TEMPORARY TEST USER
    def create_test_user(self):

        email = f"test_{uuid4().hex}@example.com"

        self.emails.append(email)

        response = self.client.post(
            "/register",
            json={
                "name": "Automated Test User",
                "email": email,
                "password": self.password
            }
        )

        self.assertEqual(response.status_code, 201)

        response = self.client.post(
            "/login",
            json={
                "email": email,
                "password": self.password
            }
        )

        self.assertEqual(response.status_code, 200)

        token = response.get_json()["access_token"]

        return {
            "Authorization": f"Bearer {token}"
        }


    # CREATE SAMPLE LOG
    def create_log(self, data=None):

        response = self.client.post(
            "/daily-logs",
            headers=self.headers,
            json=self.sample_data if data is None else data
        )

        self.assertEqual(response.status_code, 201)

        return response.get_json()["daily_log_id"]


    # TEST 1: CREATE DAILY LOG
    def test_01_create_daily_log(self):

        self.create_log()


    # TEST 2: GET ALL LOGS
    def test_02_get_all_logs(self):

        self.create_log()

        response = self.client.get(
            "/daily-logs",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            len(response.get_json()["daily_logs"]),
            1
        )


    # TEST 3: GET SINGLE LOG
    def test_03_get_single_log(self):

        log_id = self.create_log()

        response = self.client.get(
            f"/daily-logs/{log_id}",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["daily_log_id"],
            log_id
        )


    # TEST 4: UPDATE DAILY LOG
    def test_04_update_daily_log(self):

        log_id = self.create_log()

        response = self.client.put(
            f"/daily-logs/{log_id}",
            headers=self.headers,
            json={
                "sleep_hours": 8,
                "stress_level": "low"
            }
        )

        self.assertEqual(response.status_code, 200)

        updated = response.get_json()["daily_log"]

        self.assertEqual(updated["sleep_hours"], 8)
        self.assertEqual(updated["stress_level"], "low")
        self.assertEqual(updated["water_intake_ml"], 2000)

        saved = self.client.get(
            f"/daily-logs/{log_id}",
            headers=self.headers
        )

        self.assertEqual(saved.status_code, 200)
        self.assertEqual(saved.get_json()["sleep_hours"], 8)


    # TEST 5: SINGLE DATE FILTER
    def test_05_date_filter(self):

        self.create_log()

        response = self.client.get(
            f"/daily-logs?date={self.today}",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        logs = response.get_json()["daily_logs"]

        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["log_date"], self.today)

        response = self.client.get(
            f"/daily-logs?date={self.yesterday}",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["daily_logs"], [])


    # TEST 6: DATE RANGE FILTER
    def test_06_date_range_filter(self):

        self.create_log()

        second_log = self.sample_data.copy()
        second_log["log_date"] = self.yesterday

        self.create_log(second_log)

        response = self.client.get(
            "/daily-logs",
            headers=self.headers,
            query_string={
                "start_date": self.yesterday,
                "end_date": self.today
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            len(response.get_json()["daily_logs"]),
            2
        )


    # TEST 7: DUPLICATE DATE
    def test_07_duplicate_date(self):

        self.create_log()

        response = self.client.post(
            "/daily-logs",
            headers=self.headers,
            json=self.sample_data
        )

        self.assertEqual(response.status_code, 409)


    # TEST 8: INVALID INPUT
    def test_08_invalid_input(self):

        response = self.client.post(
            "/daily-logs",
            headers=self.headers,
            json={"sleep_hours": 30}
        )

        self.assertEqual(response.status_code, 400)


    # TEST 9: INVALID UPDATE
    def test_09_invalid_update(self):

        log_id = self.create_log()

        response = self.client.put(
            f"/daily-logs/{log_id}",
            headers=self.headers,
            json={"sleep_hours": -5}
        )

        self.assertEqual(response.status_code, 400)


    # TEST 10: INVALID DATE RANGE
    def test_10_invalid_date_range(self):

        response = self.client.get(
            "/daily-logs",
            headers=self.headers,
            query_string={
                "start_date": self.today,
                "end_date": self.yesterday
            }
        )

        self.assertEqual(response.status_code, 400)


    # TEST 11: USER PRIVACY
    def test_11_user_privacy(self):

        log_id = self.create_log()

        url = f"/daily-logs/{log_id}"

        response = self.client.get(
            url,
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.put(
            url,
            headers=self.other_headers,
            json={"sleep_hours": 9}
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.delete(
            url,
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.get(
            "/daily-logs",
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["daily_logs"], [])


    # TEST 12: DELETE DAILY LOG
    def test_12_delete_daily_log(self):

        log_id = self.create_log()

        response = self.client.delete(
            f"/daily-logs/{log_id}",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            f"/daily-logs/{log_id}",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 404)


    # TEST 13: UNAUTHORIZED ACCESS
    def test_13_unauthorized_access(self):

        response = self.client.get("/daily-logs")

        self.assertEqual(response.status_code, 401)


    # TEST 14: DUPLICATE DATE DURING UPDATE
    def test_14_duplicate_update(self):

        log_id = self.create_log()

        second_log = self.sample_data.copy()
        second_log["log_date"] = self.yesterday

        self.create_log(second_log)

        response = self.client.put(
            f"/daily-logs/{log_id}",
            headers=self.headers,
            json={"log_date": self.yesterday}
        )

        self.assertEqual(response.status_code, 409)


    # REMOVE TEMPORARY TEST DATA
    def tearDown(self):

        with app.app_context():

            users = User.query.filter(
                User.email.in_(self.emails)
            ).all()

            for user in users:

                DailyHealthLog.query.filter_by(
                    user_id=user.user_id
                ).delete()

                db.session.delete(user)

            db.session.commit()


if __name__ == "__main__":

    unittest.main(verbosity=2)
