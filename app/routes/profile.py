
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from werkzeug.security import generate_password_hash

from app.extensions import db
from app.models import User
from app.utils import get_current_user

profile_bp = Blueprint("profile", __name__)


@profile_bp.route("/api/profile", methods=["GET"])
@jwt_required()
def get_profile():

    user = get_current_user()

    if not user:
        return jsonify({"error": "User not found"}), 404

    return jsonify({
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "created_at": user.created_at.isoformat()
    }), 200


@profile_bp.route("/api/profile", methods=["PUT"])
@jwt_required()
def update_profile():

    user = get_current_user()

    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json(silent=True) or {}

    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    if username is not None:

        if (
            not isinstance(username, str)
            or not username.strip()
            or len(username.strip()) > 60
        ):
            return jsonify({"error": "Invalid username"}), 400

        user.username = username.strip()

    if email is not None:

        if (
            not isinstance(email, str)
            or not email.strip()
            or len(email.strip()) > 120
        ):
            return jsonify({"error": "Invalid email"}), 400

        email = email.strip().lower()

        existing_user = User.query.filter(
            User.email == email,
            User.id != user.id
        ).first()

        if existing_user:
            return jsonify({
                "error": "Email already registered"
            }), 409

        user.email = email

    if password is not None:

        if not isinstance(password, str) or len(password) < 8:
            return jsonify({
                "error": "Password must contain at least 8 characters"
            }), 400

        user.password_hash = generate_password_hash(password)

    db.session.commit()

    return jsonify({
        "message": "Profile updated successfully",
        "id": user.id,
        "username": user.username,
        "email": user.email
    }), 200
