
import unittest
from datetime import date, timedelta
from uuid import uuid4

from app import app
from database import db

from models import (
    User,
    Assessment,
    ScreeningHistory,
    FoodLog,
    DailyHealthLog
)


class HistoryTests(unittest.TestCase):

    def setUp(self):

        self.client = app.test_client()
        self.password = uuid4().hex
        self.emails = []

        self.addCleanup(self.cleanup_test_data)

        self.headers = self.create_user()
        self.other_headers = self.create_user()

        self.today = date.today().isoformat()

        self.yesterday = (
            date.today() - timedelta(days=1)
        ).isoformat()


    # CREATE TEMPORARY TEST ACCOUNT
    def create_user(self):

        email = f"history_{uuid4().hex}@example.com"

        self.emails.append(email)

        response = self.client.post(
            "/register",
            json={
                "name": "History Test User",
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


    # CREATE SAMPLE ASSESSMENT
    def create_assessment(self):

        response = self.client.post(
            "/assessments",
            headers=self.headers,
            json={
                "symptom_data": {
                    "acne": True,
                    "fatigue": True,
                    "hair_loss": False,
                    "irregular_periods": True,
                    "excessive_thirst": False
                },
                "measurement_data": {
                    "age": 22,
                    "height_cm": 162,
                    "weight_kg": 57,
                    "waist_cm": 76
                },
                "additional_information": {
                    "sleep_hours": 7,
                    "stress_level": "moderate"
                }
            }
        )

        self.assertEqual(
            response.status_code,
            201,
            response.get_json()
        )

        return response.get_json()["assessment_id"]


    # CREATE SAMPLE SCREENING
    def create_screening(self, assessment_id):

        response = self.client.post(
            "/screenings",
            headers=self.headers,
            json={
                "assessment_id": assessment_id,
                "screening_category": "pcos",
                "input_data": {'I beta-HCG(mIU/mL)': 1.99, 'II beta-HCG(mIU/mL)': 1.99, 'AMH(ng/mL)': 2.07},}
        )

        self.assertEqual(
            response.status_code,
            201,
            response.get_json()
        )


    # CREATE SAMPLE FOOD LOG
    def create_food_log(self):

        response = self.client.post(
            "/food-logs",
            headers=self.headers,
            json={
                "log_date": self.today,
                "meal_type": "breakfast",
                "food_items": [
                    "2 idlis",
                    "1 bowl sambar"
                ],
                "notes": "History testing"
            }
        )

        self.assertEqual(
            response.status_code,
            201,
            response.get_json()
        )


    # CREATE SAMPLE DAILY HEALTH LOG
    def create_daily_log(self, log_date=None):

        response = self.client.post(
            "/daily-logs",
            headers=self.headers,
            json={
                "log_date": log_date or self.today,
                "sleep_hours": 7.5,
                "stress_level": "moderate",
                "water_intake_ml": 2000,
                "exercise_minutes": 30
            }
        )

        self.assertEqual(
            response.status_code,
            201,
            response.get_json()
        )


    # CREATE ALL TYPES OF HEALTH RECORDS
    def create_all_records(self):

        assessment_id = self.create_assessment()

        self.create_screening(assessment_id)
        self.create_food_log()
        self.create_daily_log()


    # TEST 1: EMPTY HEALTH HISTORY
    def test_01_empty_history(self):

        response = self.client.get(
            "/history",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        result = response.get_json()

        self.assertEqual(
            result["summary"]["total_records"],
            0
        )


    # TEST 2: COMPLETE HEALTH HISTORY
    def test_02_complete_history(self):

        self.create_all_records()

        response = self.client.get(
            "/history",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        result = response.get_json()

        self.assertEqual(
            result["summary"]["total_records"],
            4
        )

        for category in [
            "assessments",
            "screenings",
            "food_logs",
            "daily_logs"
        ]:

            self.assertEqual(
                len(result["history"][category]),
                1
            )


    # TEST 3: ASSESSMENT HISTORY
    def test_03_assessment_history(self):

        self.create_assessment()

        response = self.client.get(
            "/history?type=assessments",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        history = response.get_json()["history"]

        self.assertEqual(len(history["assessments"]), 1)
        self.assertEqual(set(history), {"assessments"})


    # TEST 4: SCREENING HISTORY
    def test_04_screening_history(self):

        assessment_id = self.create_assessment()

        self.create_screening(assessment_id)

        response = self.client.get(
            "/history?type=screenings",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        history = response.get_json()["history"]

        self.assertEqual(len(history["screenings"]), 1)
        self.assertEqual(set(history), {"screenings"})


    # TEST 5: FOOD HISTORY
    def test_05_food_history(self):

        self.create_food_log()

        response = self.client.get(
            "/history?type=food_logs",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        history = response.get_json()["history"]

        self.assertEqual(len(history["food_logs"]), 1)
        self.assertEqual(set(history), {"food_logs"})


    # TEST 6: DAILY HEALTH HISTORY
    def test_06_daily_history(self):

        self.create_daily_log()

        response = self.client.get(
            "/history?type=daily_logs",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        history = response.get_json()["history"]

        self.assertEqual(len(history["daily_logs"]), 1)
        self.assertEqual(set(history), {"daily_logs"})


    # TEST 7: DATE RANGE FILTER
    def test_07_date_filter(self):

        self.create_daily_log(self.today)
        self.create_daily_log(self.yesterday)

        response = self.client.get(
            "/history",
            headers=self.headers,
            query_string={
                "type": "daily_logs",
                "start_date": self.yesterday,
                "end_date": self.yesterday
            }
        )

        self.assertEqual(response.status_code, 200)

        records = response.get_json()["history"]["daily_logs"]

        self.assertEqual(len(records), 1)

        self.assertEqual(
            records[0]["log_date"],
            self.yesterday
        )


    # TEST 8: INVALID HISTORY TYPE
    def test_08_invalid_type(self):

        response = self.client.get(
            "/history?type=unknown",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 400)


    # TEST 9: INVALID DATE FORMAT
    def test_09_invalid_date(self):

        response = self.client.get(
            "/history",
            headers=self.headers,
            query_string={
                "start_date": "invalid",
                "end_date": self.today
            }
        )

        self.assertEqual(response.status_code, 400)


    # TEST 10: REVERSED DATE RANGE
    def test_10_reversed_date_range(self):

        response = self.client.get(
            "/history",
            headers=self.headers,
            query_string={
                "start_date": self.today,
                "end_date": self.yesterday
            }
        )

        self.assertEqual(response.status_code, 400)


    # TEST 11: INCOMPLETE DATE RANGE
    def test_11_incomplete_date_range(self):

        response = self.client.get(
            "/history",
            headers=self.headers,
            query_string={
                "start_date": self.today
            }
        )

        self.assertEqual(response.status_code, 400)


    # TEST 12: USER PRIVACY
    def test_12_user_privacy(self):

        self.create_all_records()

        response = self.client.get(
            "/history",
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 200)

        result = response.get_json()

        self.assertEqual(
            result["summary"]["total_records"],
            0
        )

        for records in result["history"].values():

            self.assertEqual(records, [])


    # TEST 13: UNAUTHORIZED ACCESS
    def test_13_unauthorized_access(self):

        response = self.client.get("/history")

        self.assertEqual(response.status_code, 401)


    # REMOVE TEMPORARY TEST DATA
    def cleanup_test_data(self):

        with app.app_context():

            users = User.query.filter(
                User.email.in_(self.emails)
            ).all()

            for user in users:

                for model in [
                    ScreeningHistory,
                    Assessment,
                    FoodLog,
                    DailyHealthLog
                ]:

                    model.query.filter_by(
                        user_id=user.user_id
                    ).delete()

                db.session.delete(user)

            db.session.commit()


if __name__ == "__main__":

    unittest.main(verbosity=2)
