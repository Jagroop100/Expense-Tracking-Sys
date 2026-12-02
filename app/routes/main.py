
from flask import Blueprint, jsonify

main_bp = Blueprint("main", __name__)


@main_bp.route("/", methods=["GET"])
def index():
    return jsonify({
        "status": "online",
        "message": "Expense Tracking System REST API is running",
        "endpoints": {
            "health": "/api/health",
            "register": "/api/auth/register",
            "login": "/api/auth/login",
            "profile": "/api/profile",
            "transactions": "/api/transactions",
            "categories": "/api/categories",
            "budgets": "/api/budgets",
            "budget_tracking": "/api/budgets/tracking"
        }
    }), 200


@main_bp.route("/api/health", methods=["GET"])
def health_check():
    return jsonify({
        "status": "healthy",
        "message": "API is operational"
    }), 200
