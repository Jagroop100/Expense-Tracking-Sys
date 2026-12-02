
from datetime import date
from decimal import Decimal

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from app.extensions import db
from app.models import Budget, Transaction

from app.utils import (
    get_current_user,
    budget_to_dict,
    parse_amount,
    parse_month,
    validate_budget_category
)

budgets_bp = Blueprint("budgets", __name__)


def get_user_budgets(user_id):
    return Budget.query.filter_by(user_id=user_id)


# GET all budgets / POST new budget
@budgets_bp.route(
    "/api/budgets",
    methods=["GET", "POST"]
)
@jwt_required()
def budgets_collection():

    user = get_current_user()

    if not user:
        return jsonify({"error": "User not found"}), 404

    # GET budgets
    if request.method == "GET":

        query = get_user_budgets(user.id)

        month = request.args.get("month")

        if month:

            try:
                month = parse_month(month)

            except ValueError as error:
                return jsonify({"error": str(error)}), 400

            query = query.filter_by(month=month)

        budgets = query.order_by(
            Budget.month.desc(),
            Budget.id.asc()
        ).all()

        return jsonify({
            "budgets": [
                budget_to_dict(budget)
                for budget in budgets
            ],
            "count": len(budgets)
        }), 200

    # POST new budget
    data = request.get_json(silent=True) or {}

    try:

        if (
            data.get("monthly_limit") is None
            or data.get("month") is None
        ):
            raise ValueError(
                "Monthly limit and month (YYYY-MM) are required"
            )

        monthly_limit = parse_amount(
            data["monthly_limit"],
            "monthly_limit"
        )

        month = parse_month(data["month"])

        category = validate_budget_category(
            data.get("category_id"),
            user.id
        )

    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    category_id = category.id if category else None

    # Prevent duplicate budgets
    existing = get_user_budgets(user.id).filter_by(
        month=month,
        category_id=category_id
    ).first()

    if existing:
        return jsonify({
            "error": (
                "A budget already exists for this month "
                "and category"
            )
        }), 409

    budget = Budget(
        user_id=user.id,
        monthly_limit=monthly_limit,
        month=month,
        category_id=category_id
    )

    db.session.add(budget)
    db.session.commit()

    return jsonify({
        "message": "Budget created successfully",
        "budget": budget_to_dict(budget)
    }), 201


# GET, PUT and DELETE individual budget
@budgets_bp.route(
    "/api/budgets/<int:budget_id>",
    methods=["GET", "PUT", "DELETE"]
)
@jwt_required()
def budget_detail(budget_id):

    user = get_current_user()

    budget = get_user_budgets(user.id).filter_by(
        id=budget_id
    ).first()

    if not budget:
        return jsonify({
            "error": "Budget not found"
        }), 404

    # GET budget
    if request.method == "GET":

        return jsonify(
            budget_to_dict(budget)
        ), 200

    # DELETE budget
    if request.method == "DELETE":

        db.session.delete(budget)
        db.session.commit()

        return jsonify({
            "message": "Budget deleted successfully"
        }), 200

    # PUT budget
    data = request.get_json(silent=True) or {}

    try:

        monthly_limit = (
            parse_amount(
                data["monthly_limit"],
                "monthly_limit"
            )
            if "monthly_limit" in data
            else budget.monthly_limit
        )

        month = (
            parse_month(data["month"])
            if "month" in data
            else budget.month
        )

        category_id = data.get(
            "category_id",
            budget.category_id
        )

        category = validate_budget_category(
            category_id,
            user.id
        )

    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    category_id = category.id if category else None

    duplicate = get_user_budgets(user.id).filter(
        Budget.id != budget.id,
        Budget.month == month,
        Budget.category_id == category_id
    ).first()

    if duplicate:
        return jsonify({
            "error": "A budget already exists for this month/category"
        }), 409

    budget.monthly_limit = monthly_limit
    budget.month = month
    budget.category_id = category_id

    db.session.commit()

    return jsonify({
        "message": "Budget updated successfully",
        "budget": budget_to_dict(budget)
    }), 200


# Monthly budget tracking
@budgets_bp.route(
    "/api/budgets/tracking",
    methods=["GET"]
)
@jwt_required()
def budget_tracking():

    user = get_current_user()

    if not user:
        return jsonify({"error": "User not found"}), 404

    month_value = request.args.get("month")

    if month_value:

        try:
            month = parse_month(month_value)

        except ValueError as error:
            return jsonify({"error": str(error)}), 400

    else:
        month = date.today().strftime("%Y-%m")

    # Calculate first and last day of the selected month
    first_day = date.fromisoformat(month + "-01")

    if first_day.month == 12:
        next_month = date(first_day.year + 1, 1, 1)
    else:
        next_month = date(
            first_day.year,
            first_day.month + 1,
            1
        )

    # Retrieve monthly transactions
    transactions = Transaction.query.filter(
        Transaction.user_id == user.id,
        Transaction.date >= first_day,
        Transaction.date < next_month
    ).all()

    # Calculate income and expenses
    total_income = sum(
        (
            Decimal(str(transaction.amount))
            for transaction in transactions
            if transaction.type == "income"
        ),
        Decimal("0")
    )

    total_expense = sum(
        (
            Decimal(str(transaction.amount))
            for transaction in transactions
            if transaction.type == "expense"
        ),
        Decimal("0")
    )

    net_balance = total_income - total_expense

    # Retrieve budgets for selected month
    budgets = get_user_budgets(user.id).filter_by(
        month=month
    ).all()

    budget_results = []

    for budget in budgets:

        # Calculate expenses belonging to this budget
        spent = sum(
            (
                Decimal(str(transaction.amount))
                for transaction in transactions
                if transaction.type == "expense"
                and (
                    transaction.category_id == budget.category_id
                    if budget.category_id is not None
                    else True
                )
            ),
            Decimal("0")
        )

        limit = Decimal(str(budget.monthly_limit))

        remaining = limit - spent

        usage_percent = (
            float(spent / limit * 100)
            if limit > 0
            else 0
        )

        status = (
            "over_budget"
            if spent > limit
            else "within_budget"
        )

        budget_results.append({
            "budget": budget_to_dict(budget),
            "spent": float(spent),
            "remaining": float(remaining),
            "usage_percent": round(usage_percent, 2),
            "status": status
        })

    return jsonify({

        "month": month,

        "summary": {
            "total_income": float(total_income),
            "total_expense": float(total_expense),
            "net_balance": float(net_balance)
        },

        "budgets": budget_results

    }), 200
