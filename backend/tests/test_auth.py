
import unittest

from flask import Flask
from flask_jwt_extended import JWTManager

from database import db
import models
from routes.auth_routes import auth_bp


class AuthTests(unittest.TestCase):

    def setUp(self):

        self.app = Flask(__name__)

        self.app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
            JWT_SECRET_KEY="authentication-test-key-only-12345"
        )

        db.init_app(self.app)
        JWTManager(self.app)

        self.app.register_blueprint(auth_bp)

        self.context = self.app.app_context()
        self.context.push()
        self.addCleanup(self.context.pop)

        db.create_all()

        self.client = self.app.test_client()

        self.user = {
            "name": "Test User",
            "email": "auth@example.com",
            "password": "TestPassword123"
        }

    def register(self):

        return self.client.post(
            "/register",
            json=self.user
        )

    def login(self):

        return self.client.post(
            "/login",
            json={
                "email": self.user["email"],
                "password": self.user["password"]
            }
        )

    def test_registration(self):

        response = self.register()

        self.assertEqual(response.status_code, 201)

    def test_duplicate_registration(self):

        self.register()

        response = self.register()

        self.assertIn(response.status_code, [400, 409])

    def test_login(self):

        self.register()

        response = self.login()

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "access_token",
            response.get_json()
        )

    def test_wrong_password(self):

        self.register()

        response = self.client.post(
            "/login",
            json={
                "email": self.user["email"],
                "password": "WrongPassword123"
            }
        )

        self.assertIn(response.status_code, [400, 401])

    def test_protected_route(self):

        self.register()

        token = self.login().get_json()["access_token"]

        response = self.client.get(
            "/me",
            headers={
                "Authorization": "Bearer " + token
            }
        )

        self.assertEqual(response.status_code, 200)

    def test_missing_token(self):

        response = self.client.get("/me")

        self.assertEqual(response.status_code, 401)

    def test_invalid_token(self):

        response = self.client.get(
            "/me",
            headers={
                "Authorization": "Bearer invalid-token"
            }
        )

        self.assertIn(response.status_code, [401, 422])

    def test_missing_registration_fields(self):

        response = self.client.post(
            "/register",
            json={}
        )

        self.assertEqual(response.status_code, 400)

    def test_password_hashing(self):

        self.register()

        user = models.User.query.filter_by(
            email=self.user["email"]
        ).first()

        self.assertIsNotNone(user)

        self.assertNotEqual(
            user.password_hash,
            self.user["password"]
        )


if __name__ == "__main__":
    unittest.main()
