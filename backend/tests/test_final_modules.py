
import unittest
from datetime import date

from flask import Flask
from flask_jwt_extended import JWTManager

from database import db
from models import CommunityPost, DailyHealthLog, FoodLog

from routes.auth_routes import auth_bp
from routes.community_routes import community_bp
from routes.analytics_routes import analytics_bp


class FinalModuleTests(unittest.TestCase):

    def setUp(self):

        self.app = Flask(__name__)

        self.app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
            JWT_SECRET_KEY="final-module-test-key-not-for-production"
        )

        db.init_app(self.app)
        JWTManager(self.app)

        self.app.register_blueprint(auth_bp)
        self.app.register_blueprint(community_bp)
        self.app.register_blueprint(analytics_bp)

        self.context = self.app.app_context()
        self.context.push()
        self.addCleanup(self.context.pop)

        db.create_all()

        self.client = self.app.test_client()

        self.headers, self.user_id = self.create_user(
            "finaltest@example.com"
        )

        self.other_headers, self.other_id = (
            self.create_user("other@example.com")
        )

    def create_user(self, email):

        password = "FinalTestPassword123"

        response = self.client.post(
            "/register",
            json={
                "name": "Test User",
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
                "Authorization":
                    "Bearer " + result["access_token"]
            },
            result["user"]["user_id"]
        )

    def create_post(self):

        response = self.client.post(
            "/community/posts",
            headers=self.headers,
            json={
                "title": "Healthy lifestyle discussion",
                "content": "Sharing my daily tracking experience.",
                "category": "general",
                "is_anonymous": True
            }
        )

        self.assertEqual(response.status_code, 201)

        return response.get_json()["post"]

    def create_logs(self):

        db.session.add(
            DailyHealthLog(
                user_id=self.user_id,
                log_date=date.today(),
                sleep_hours=7,
                stress_level="moderate",
                exercise_minutes=30,
                water_intake_ml=2000,
                symptoms=["fatigue"]
            )
        )

        db.session.add(
            FoodLog(
                user_id=self.user_id,
                log_date=date.today(),
                meal_type="breakfast",
                food_items=["Idli", "Sambar"]
            )
        )

        db.session.commit()

    # COMMUNITY TESTS

    def test_01_create_post(self):

        post = self.create_post()

        self.assertEqual(
            post["moderation_status"], "pending"
        )

        self.assertEqual(
            post["author_name"], "Anonymous"
        )

    def test_02_pending_post_hidden(self):

        self.create_post()

        response = self.client.get(
            "/community/posts",
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["total_posts"], 0
        )

    def test_03_approved_post_visible(self):

        post = self.create_post()

        record = db.session.get(
            CommunityPost, post["post_id"]
        )

        record.moderation_status = "approved"
        db.session.commit()

        response = self.client.get(
            "/community/posts",
            headers=self.other_headers
        )

        result = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(result["total_posts"], 1)

        self.assertEqual(
            result["posts"][0]["author_name"],
            "Anonymous"
        )

        self.assertNotIn(
            "user_id", result["posts"][0]
        )

    def test_04_my_posts(self):

        self.create_post()

        response = self.client.get(
            "/community/my-posts",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["total_posts"], 1
        )

    def test_05_update_post(self):

        post = self.create_post()

        record = db.session.get(
            CommunityPost, post["post_id"]
        )

        record.moderation_status = "approved"
        db.session.commit()

        response = self.client.put(
            f"/community/posts/{post['post_id']}",
            headers=self.headers,
            json={"title": "Updated discussion"}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["post"]["title"],
            "Updated discussion"
        )

        self.assertEqual(
            response.get_json()["post"]["moderation_status"],
            "pending"
        )

    def test_06_delete_post(self):

        post = self.create_post()

        url = f"/community/posts/{post['post_id']}"

        response = self.client.delete(
            url, headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            url, headers=self.headers
        )

        self.assertEqual(response.status_code, 404)

    def test_07_community_privacy(self):

        post = self.create_post()

        url = f"/community/posts/{post['post_id']}"

        response = self.client.get(
            url, headers=self.other_headers
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.put(
            url,
            headers=self.other_headers,
            json={"title": "Unauthorized update"}
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.delete(
            url, headers=self.other_headers
        )

        self.assertEqual(response.status_code, 404)

    def test_08_invalid_post(self):

        response = self.client.post(
            "/community/posts",
            headers=self.headers,
            json={
                "title": "",
                "content": "Short"
            }
        )

        self.assertEqual(response.status_code, 400)

    def test_09_prevent_self_approval(self):

        post = self.create_post()

        response = self.client.put(
            f"/community/posts/{post['post_id']}",
            headers=self.headers,
            json={"moderation_status": "approved"}
        )

        self.assertEqual(response.status_code, 400)

    def test_10_invalid_category(self):

        response = self.client.get(
            "/community/posts?category=invalid",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 400)

    def test_11_invalid_pagination(self):

        response = self.client.get(
            "/community/posts?page=0",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 400)

    # ANALYTICS TESTS

    def test_12_empty_patterns(self):

        response = self.client.get(
            "/health-patterns",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        patterns = response.get_json()["patterns"]

        self.assertEqual(patterns["days_logged"], 0)

        self.assertIsNone(
            patterns["average_sleep_hours"]
        )

    def test_13_health_patterns(self):

        self.create_logs()

        response = self.client.get(
            "/health-patterns?days=7",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        patterns = response.get_json()["patterns"]

        self.assertEqual(patterns["days_logged"], 1)

        self.assertEqual(
            patterns["average_sleep_hours"], 7
        )

        self.assertEqual(
            patterns["food_tracking"]["total_meals_logged"],
            1
        )

    def test_14_empty_endoscore(self):

        response = self.client.get(
            "/endoscore",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["score"]["endoscore"],
            0
        )

    def test_15_endoscore_calculation(self):

        self.create_logs()

        response = self.client.get(
            "/endoscore?days=7",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        score = response.get_json()["score"]

        self.assertEqual(score["endoscore"], 14)

        self.assertEqual(
            score["score_type"],
            "tracking_completeness"
        )

        self.assertFalse(
            score["clinical_validation"]
        )

    def test_16_health_report(self):

        self.create_logs()

        response = self.client.get(
            "/health-report",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        report = response.get_json()["report"]

        self.assertIn("health_patterns", report)
        self.assertIn("score", report)
        self.assertIn("lab_reports", report)
        self.assertIn("disclaimer", report)

    def test_17_ml_status(self):

        response = self.client.get(
            "/ml-status",
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        status = response.get_json()["status"]

        self.assertTrue(status["ml_connected"])

        self.assertEqual(
            set(status["categories"]),
            {"pcos", "thyroid", "diabetes", "metabolic"}
        )

    def test_18_invalid_days(self):

        for endpoint in [
            "/health-patterns",
            "/endoscore",
            "/health-report"
        ]:

            for days in ["0", "91", "invalid"]:

                response = self.client.get(
                    f"{endpoint}?days={days}",
                    headers=self.headers
                )

                self.assertEqual(
                    response.status_code, 400
                )

    def test_19_analytics_privacy(self):

        self.create_logs()

        response = self.client.get(
            "/health-patterns",
            headers=self.other_headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["patterns"]["days_logged"],
            0
        )

    def test_20_unauthorized_access(self):

        for endpoint in [
            "/community/posts",
            "/community/my-posts",
            "/health-patterns",
            "/endoscore",
            "/health-report",
            "/ml-status"
        ]:

            response = self.client.get(endpoint)

            self.assertEqual(
                response.status_code, 401
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
