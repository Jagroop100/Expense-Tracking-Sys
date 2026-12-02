from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from app.models import Transaction
from app.utils import get_current_user

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/api/dashboard", methods=["GET"])
@jwt_required()
def get_dashboard():
    user = get_current_user()

    if not user:
        return jsonify({"error": "User not found"}), 404

    transactions = Transaction.query.filter_by(
        user_id=user.id
    ).all()

    total_income = sum(
        t.amount for t in transactions if t.type == "income"
    )

    total_expense = sum(
        t.amount for t in transactions if t.type == "expense"
    )

    net_balance = total_income - total_expense

    return jsonify({
        "user_id": user.id,
        "summary": {
            "total_income": round(total_income, 2),
            "total_expense": round(total_expense, 2),
            "net_balance": round(net_balance, 2)
        },
        "total_transactions": len(transactions),
        "status": "Expense Tracking System operational"
    }), 200