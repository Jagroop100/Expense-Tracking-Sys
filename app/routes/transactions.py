
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from app.extensions import db
from app.models import Transaction

from app.utils import (
    get_current_user,
    transaction_to_dict,
    parse_amount,
    parse_date,
    validate_type,
    validate_category
)

transactions_bp = Blueprint("transactions", __name__)


# GET all transactions / POST new transaction
@transactions_bp.route(
    "/api/transactions",
    methods=["GET", "POST"]
)
@jwt_required()
def transactions_collection():

    user = get_current_user()

    if not user:
        return jsonify({"error": "User not found"}), 404

    # GET transactions
    if request.method == "GET":

        query = Transaction.query.filter_by(
            user_id=user.id
        )

        transaction_type = request.args.get("type")

        if transaction_type:
            try:
                validate_type(transaction_type)
            except ValueError as error:
                return jsonify({"error": str(error)}), 400

            query = query.filter_by(type=transaction_type)

        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")

        try:
            if start_date:
                query = query.filter(
                    Transaction.date >= parse_date(start_date)
                )

            if end_date:
                query = query.filter(
                    Transaction.date <= parse_date(end_date)
                )

        except ValueError as error:
            return jsonify({"error": str(error)}), 400

        transactions = query.order_by(
            Transaction.date.desc(),
            Transaction.id.desc()
        ).all()

        return jsonify({
            "transactions": [
                transaction_to_dict(item)
                for item in transactions
            ],
            "count": len(transactions)
        }), 200

    # POST new transaction
    data = request.get_json(silent=True) or {}

    try:
        title = data.get("title")

        if (
            not isinstance(title, str)
            or not title.strip()
            or len(title.strip()) > 120
        ):
            raise ValueError("Valid title is required")

        transaction_type = validate_type(data.get("type"))

        amount = parse_amount(data.get("amount"))

        transaction_date = parse_date(data.get("date"))

        category = validate_category(
            data.get("category_id"),
            user.id,
            transaction_type
        )

    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    transaction = Transaction(
        user_id=user.id,
        title=title.strip(),
        amount=amount,
        type=transaction_type,
        date=transaction_date,
        category_id=category.id if category else None
    )

    db.session.add(transaction)
    db.session.commit()

    return jsonify({
        "message": "Transaction created successfully",
        "transaction": transaction_to_dict(transaction)
    }), 201


# GET, PUT and DELETE individual transaction
@transactions_bp.route(
    "/api/transactions/<int:transaction_id>",
    methods=["GET", "PUT", "DELETE"]
)
@jwt_required()
def transaction_detail(transaction_id):

    user = get_current_user()

    transaction = Transaction.query.filter_by(
        id=transaction_id,
        user_id=user.id
    ).first()

    if not transaction:
        return jsonify({
            "error": "Transaction not found"
        }), 404

    # GET transaction
    if request.method == "GET":
        return jsonify(
            transaction_to_dict(transaction)
        ), 200

    # DELETE transaction
    if request.method == "DELETE":

        db.session.delete(transaction)
        db.session.commit()

        return jsonify({
            "message": "Transaction deleted successfully"
        }), 200

    # PUT transaction
    data = request.get_json(silent=True) or {}

    try:

        if "title" in data:

            title = data["title"]

            if (
                not isinstance(title, str)
                or not title.strip()
                or len(title.strip()) > 120
            ):
                raise ValueError("Invalid title")

            transaction.title = title.strip()

        new_type = validate_type(
            data.get("type", transaction.type)
        )

        new_category_id = data.get(
            "category_id",
            transaction.category_id
        )

        category = validate_category(
            new_category_id,
            user.id,
            new_type
        )

        if "amount" in data:
            transaction.amount = parse_amount(data["amount"])

        if "date" in data:
            transaction.date = parse_date(data["date"])

        transaction.type = new_type

        transaction.category_id = (
            category.id if category else None
        )

    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    db.session.commit()

    return jsonify({
        "message": "Transaction updated successfully",
        "transaction": transaction_to_dict(transaction)
    }), 200
