
from datetime import date
from decimal import Decimal, InvalidOperation

from flask_jwt_extended import get_jwt_identity

from app.extensions import db
from app.models import User, Category


def get_current_user():
    user_id = get_jwt_identity()

    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


def parse_amount(value, field="amount"):
    try:
        amount = Decimal(str(value))

        if not amount.is_finite() or amount <= 0:
            raise ValueError

        return amount.quantize(Decimal("0.01"))

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(
            f"{field} must be a positive number"
        )


def parse_date(value):
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        raise ValueError(
            "Date must use YYYY-MM-DD format"
        )


def parse_month(value):
    try:
        parsed = date.fromisoformat(str(value) + "-01")
        return parsed.strftime("%Y-%m")
    except (TypeError, ValueError):
        raise ValueError(
            "Month must use YYYY-MM format"
        )


def validate_type(value):
    if value not in ["income", "expense"]:
        raise ValueError(
            "Type must be income or expense"
        )

    return value


def validate_category(category_id, user_id, transaction_type):

    if category_id in (None, ""):
        return None

    try:
        category_id = int(category_id)
    except (TypeError, ValueError):
        raise ValueError("Invalid category ID")

    category = Category.query.filter_by(
        id=category_id,
        user_id=user_id
    ).first()

    if not category:
        raise ValueError(
            "Category not found or does not belong to this user"
        )

    if category.type != transaction_type:
        raise ValueError(
            "Category type must match transaction type"
        )

    return category


def validate_budget_category(category_id, user_id):

    if category_id in (None, ""):
        return None

    try:
        category_id = int(category_id)
    except (TypeError, ValueError):
        raise ValueError("Invalid category ID")

    category = Category.query.filter_by(
        id=category_id,
        user_id=user_id
    ).first()

    if not category:
        raise ValueError(
            "Category not found or does not belong to this user"
        )

    if category.type != "expense":
        raise ValueError(
            "Budgets can only use expense categories"
        )

    return category


def transaction_to_dict(transaction):
    return {
        "id": transaction.id,
        "user_id": transaction.user_id,
        "category_id": transaction.category_id,
        "category": (
            transaction.category.name
            if transaction.category else None
        ),
        "title": transaction.title,
        "amount": float(transaction.amount),
        "type": transaction.type,
        "date": transaction.date.isoformat(),
        "created_at": transaction.created_at.isoformat()
    }


def category_to_dict(category):
    return {
        "id": category.id,
        "user_id": category.user_id,
        "name": category.name,
        "type": category.type,
        "created_at": category.created_at.isoformat()
    }


def budget_to_dict(budget):
    return {
        "id": budget.id,
        "user_id": budget.user_id,
        "category_id": budget.category_id,
        "category": (
            budget.category.name
            if budget.category else None
        ),
        "month": budget.month,
        "monthly_limit": float(budget.monthly_limit),
        "created_at": budget.created_at.isoformat()
    }
