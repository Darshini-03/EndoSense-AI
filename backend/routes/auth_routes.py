import re

from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity
)
from sqlalchemy.exc import IntegrityError

from database import db
from models import User
from utils.security import hash_password, verify_password


auth_bp = Blueprint("auth", __name__)


# COMMON ERROR RESPONSE
def auth_error(message, status=400):
    return jsonify({
        "success": False,
        "message": message
    }), status


# EMAIL VALIDATION
def valid_email(email):
    return (
        isinstance(email, str)
        and len(email) <= 150
        and re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email
        ) is not None
    )


# SERIALIZE USER DETAILS
def serialize_user(user):
    return {
        "user_id": user.user_id,
        "name": user.name,
        "email": user.email
    }


# USER REGISTRATION
@auth_bp.route("/register", methods=["POST"])
def register():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return auth_error("Valid JSON object required")

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not isinstance(name, str):
        return auth_error("Valid name is required")

    name = name.strip()

    if not 2 <= len(name) <= 100:
        return auth_error(
            "Name must contain 2 to 100 characters"
        )

    if not isinstance(email, str):
        return auth_error("Valid email is required")

    email = email.strip().lower()

    if not valid_email(email):
        return auth_error("Invalid email address")

    if not isinstance(password, str):
        return auth_error("Valid password is required")

    if len(password) < 10:
        return auth_error(
            "Password must be at least 10 characters"
        )

    if len(password) > 128:
        return auth_error(
            "Password must not exceed 128 characters"
        )

    existing_user = User.query.filter_by(
        email=email
    ).first()

    if existing_user:
        return auth_error(
            "Email already registered", 409
        )

    user = User(
        name=name,
        email=email,
        password_hash=hash_password(password)
    )

    try:
        db.session.add(user)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        return auth_error(
            "Registration conflict", 409
        )

    return jsonify({
        "success": True,
        "message": "Registration successful"
    }), 201


# USER LOGIN
@auth_bp.route("/login", methods=["POST"])
def login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return auth_error("Valid JSON object required")

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str):
        return auth_error("Valid email is required")

    email = email.strip().lower()

    if not valid_email(email):
        return auth_error("Invalid email address")

    if not isinstance(password, str):
        return auth_error("Valid password is required")

    if not password or len(password) > 128:
        return auth_error("Invalid password")

    user = User.query.filter_by(
        email=email
    ).first()

    if not user or not verify_password(
        user.password_hash,
        password
    ):
        return auth_error(
            "Invalid email or password", 401
        )

    token = create_access_token(
        identity=str(user.user_id)
    )

    return jsonify({
        "success": True,
        "access_token": token,
        "user": serialize_user(user)
    }), 200


# GET LOGGED-IN USER DETAILS
@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():

    try:
        user_id = int(get_jwt_identity())

    except (ValueError, TypeError):
        return auth_error("Invalid user identity", 401)

    user = db.session.get(User, user_id)

    if not user:
        return auth_error("User not found", 404)

    return jsonify({
        "success": True,
        "user": serialize_user(user)
    }), 200

# UPDATE ACCOUNT DETAILS
@auth_bp.route("/me", methods=["PUT"])
@jwt_required()
def update_account():

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return auth_error("Valid JSON object required")

    if set(data) != {"name"}:
        return auth_error("Only name can be updated")

    name = data.get("name")

    if not isinstance(name, str):
        return auth_error("Valid name is required")

    name = name.strip()

    if not 2 <= len(name) <= 100:
        return auth_error("Name must contain 2 to 100 characters")

    user = db.session.get(User, int(get_jwt_identity()))

    if not user:
        return auth_error("User not found", 404)

    user.name = name
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Account updated successfully",
        "user": serialize_user(user)
    }), 200
