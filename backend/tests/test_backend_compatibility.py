
import unittest

from flask import Flask
from flask_jwt_extended import JWTManager

from database import db
from routes.auth_routes import auth_bp
from routes.profile_routes import profile_bp


class BackendCompatibilityTests(unittest.TestCase):

    def setUp(self):
        app = Flask(__name__)

        app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
            JWT_SECRET_KEY="test-only-key-for-backend-validation-123456",
            SQLALCHEMY_TRACK_MODIFICATIONS=False
        )

        db.init_app(app)
        JWTManager(app)

        app.register_blueprint(auth_bp)
        app.register_blueprint(profile_bp)

        self.context = app.app_context()
        self.context.push()
        self.addCleanup(self.context.pop)

        db.create_all()

        self.client = app.test_client()

        self.client.post("/register", json={
            "name": "Test User",
            "email": "compatibility@example.com",
            "password": "TestPassword123"
        })

        response = self.client.post("/login", json={
            "email": "compatibility@example.com",
            "password": "TestPassword123"
        })

        self.assertEqual(response.status_code, 200)

        self.headers = {
            "Authorization": "Bearer " +
            response.get_json()["access_token"]
        }

    def test_invalid_registration_json(self):
        response = self.client.post("/register", json=[])
        self.assertEqual(response.status_code, 400)

    def test_invalid_email(self):
        response = self.client.post("/register", json={
            "name": "Test User",
            "email": "invalid-email",
            "password": "TestPassword123"
        })
        self.assertEqual(response.status_code, 400)

    def test_invalid_login_type(self):
        response = self.client.post("/login", json={
            "email": 123,
            "password": "TestPassword123"
        })
        self.assertEqual(response.status_code, 400)

    def test_update_account(self):
        response = self.client.put("/me", headers=self.headers,
                                   json={"name": "Updated User"})
        self.assertEqual(response.status_code, 200)

        response = self.client.get("/me", headers=self.headers)
        self.assertEqual(
            response.get_json()["user"]["name"],
            "Updated User"
        )

    def test_invalid_account_name(self):
        response = self.client.put("/me", headers=self.headers,
                                   json={"name": 123})
        self.assertEqual(response.status_code, 400)

    def test_email_update_rejected(self):
        response = self.client.put("/me", headers=self.headers,
                                   json={"email": "new@example.com"})
        self.assertEqual(response.status_code, 400)

    def test_unauthorized_account_update(self):
        response = self.client.put("/me", json={
            "name": "Updated User"
        })
        self.assertEqual(response.status_code, 401)

    def test_valid_health_profile(self):
        response = self.client.put("/profile", headers=self.headers,
                                   json={
            "age": 22,
            "height_cm": 165,
            "weight_kg": 60,
            "waist_cm": 75
        })
        self.assertEqual(response.status_code, 200)

    def test_invalid_age(self):
        response = self.client.put("/profile", headers=self.headers,
                                   json={"age": 150})
        self.assertEqual(response.status_code, 400)

    def test_infinite_measurement(self):
        response = self.client.put("/profile", headers=self.headers,
                                   json={"height_cm": float("inf")})
        self.assertEqual(response.status_code, 400)

    def test_boolean_measurement(self):
        response = self.client.put("/profile", headers=self.headers,
                                   json={"weight_kg": True})
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
