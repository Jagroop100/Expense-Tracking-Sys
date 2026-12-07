from datetime import date, datetime
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from app.models import Budget, Transaction
from app.utils import get_current_user, transaction_to_dict
dashboard_bp = Blueprint("dashboard", __name__)
def money(value):
    """Convert monetary values to a consistent two-decimal float."""
    return round(float(value or 0), 2)
def get_month_range(month_string):
    """Return the first day of a month and the first day of the next month."""
    try:
        selected = datetime.strptime(month_string, "%Y-%m").date()
    except (ValueError, TypeError):
        return None, None
    start_date = selected.replace(day=1)
    if selected.month == 12:
        end_date = date(selected.year + 1, 1, 1)
    else:
        end_date = date(selected.year, selected.month + 1, 1)
    return start_date, end_date
@dashboard_bp.route("/api/dashboard", methods=["GET"])
@jwt_required()
def get_dashboard():
    user = get_current_user()
    if not user:
        return jsonify({"error": "User not found"}), 404
    selected_month = request.args.get(
        "month",
        date.today().strftime("%Y-%m")
    )
    start_date, end_date = get_month_range(selected_month)
    if start_date is None:
        return jsonify({
            "error": "Invalid month format. Use YYYY-MM."
        }), 400
    all_transactions = Transaction.query.filter_by(
        user_id=user.id
    ).all()
    total_income = sum(
        float(t.amount)
        for t in all_transactions
        if t.type == "income"
    )
    total_expense = sum(
        float(t.amount)
        for t in all_transactions
        if t.type == "expense"
    )
    net_balance = total_income - total_expense
    monthly_transactions = [
        t for t in all_transactions
        if start_date <= t.date < end_date
    ]
    monthly_income = sum(
        float(t.amount)
        for t in monthly_transactions
        if t.type == "income"
    )
    monthly_expense = sum(
        float(t.amount)
        for t in monthly_transactions
        if t.type == "expense"
    )
    monthly_balance = monthly_income - monthly_expense
    monthly_budgets = Budget.query.filter_by(
        user_id=user.id,
        month=selected_month
    ).all()
    budget_results = []
    total_budget_limit = 0
    total_budget_spent = 0
    for budget in monthly_budgets:
        # Only expense transactions are counted against budgets.
        if budget.category_id is None:
            matching_expenses = [
                t for t in monthly_transactions
                if t.type == "expense"
            ]
        else:
            matching_expenses = [
                t for t in monthly_transactions
                if (
                    t.type == "expense"
                    and t.category_id == budget.category_id
                )
            ]
        spent = sum(float(t.amount) for t in matching_expenses)
        limit = float(budget.monthly_limit)
        remaining = limit - spent
        usage = (spent / limit * 100) if limit > 0 else 0
        if spent > limit:
            status = "over_budget"
        elif usage >= 80:
            status = "near_limit"
        else:
            status = "on_track"
        total_budget_limit += limit
        total_budget_spent += spent
        budget_results.append({
            "budget_id": budget.id,
            "category_id": budget.category_id,
            "month": budget.month,
            "monthly_limit": money(limit),
            "spent": money(spent),
            "remaining": money(remaining),
            "usage_percentage": round(usage, 2),
            "status": status
        })
    recent_transactions = sorted(
        all_transactions,
        key=lambda t: (t.date, t.id),
        reverse=True
    )[:5]
    return jsonify({
        "user_id": user.id,
        "selected_month": selected_month,
        "summary": {
            "total_income": money(total_income),
            "total_expense": money(total_expense),
            "net_balance": money(net_balance)
        },
        "monthly_summary": {
            "income": money(monthly_income),
            "expense": money(monthly_expense),
            "balance": money(monthly_balance),
            "transaction_count": len(monthly_transactions)
        },
        "budget_summary": {
            "budget_count": len(monthly_budgets),
            "total_budget_limit": money(total_budget_limit),
            "total_budget_spent": money(total_budget_spent),
            "total_budget_remaining": money(
                total_budget_limit - total_budget_spent
            ),
            "budgets": budget_results
        },

        "recent_transactions": [
            transaction_to_dict(t)
            for t in recent_transactions
        ]
    }), 200