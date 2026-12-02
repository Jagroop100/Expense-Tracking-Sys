
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from app.extensions import db
from app.models import Category, Transaction, Budget

from app.utils import (
    get_current_user,
    category_to_dict,
    validate_type
)

categories_bp = Blueprint("categories", __name__)


# GET all categories / POST new category
@categories_bp.route(
    "/api/categories",
    methods=["GET", "POST"]
)
@jwt_required()
def categories_collection():

    user = get_current_user()

    if not user:
        return jsonify({"error": "User not found"}), 404

    # GET categories
    if request.method == "GET":

        query = Category.query.filter_by(
            user_id=user.id
        )

        category_type = request.args.get("type")

        if category_type:

            try:
                validate_type(category_type)

            except ValueError as error:
                return jsonify({"error": str(error)}), 400

            query = query.filter_by(type=category_type)

        categories = query.order_by(
            Category.name.asc()
        ).all()

        return jsonify({
            "categories": [
                category_to_dict(category)
                for category in categories
            ],
            "count": len(categories)
        }), 200

    # POST category
    data = request.get_json(silent=True) or {}

    name = data.get("name")
    category_type = data.get("type")

    try:

        if (
            not isinstance(name, str)
            or not name.strip()
            or len(name.strip()) > 80
        ):
            raise ValueError("Invalid category name")

        validate_type(category_type)

    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    name = name.strip()

    existing = Category.query.filter_by(
        user_id=user.id,
        name=name,
        type=category_type
    ).first()

    if existing:
        return jsonify({
            "error": "Category already exists"
        }), 409

    category = Category(
        user_id=user.id,
        name=name,
        type=category_type
    )

    db.session.add(category)
    db.session.commit()

    return jsonify({
        "message": "Category created successfully",
        "category": category_to_dict(category)
    }), 201


# GET, PUT and DELETE individual category
@categories_bp.route(
    "/api/categories/<int:category_id>",
    methods=["GET", "PUT", "DELETE"]
)
@jwt_required()
def category_detail(category_id):

    user = get_current_user()

    category = Category.query.filter_by(
        id=category_id,
        user_id=user.id
    ).first()

    if not category:
        return jsonify({
            "error": "Category not found"
        }), 404

    # GET category
    if request.method == "GET":
        return jsonify(
            category_to_dict(category)
        ), 200

    # PUT category
    if request.method == "PUT":

        data = request.get_json(silent=True) or {}

        name = data.get("name", category.name)
        category_type = data.get("type", category.type)

        try:

            if (
                not isinstance(name, str)
                or not name.strip()
                or len(name.strip()) > 80
            ):
                raise ValueError("Invalid category name")

            validate_type(category_type)

        except ValueError as error:
            return jsonify({"error": str(error)}), 400

        name = name.strip()

        duplicate = Category.query.filter(
            Category.user_id == user.id,
            Category.name == name,
            Category.type == category_type,
            Category.id != category.id
        ).first()

        if duplicate:
            return jsonify({
                "error": "Category already exists"
            }), 409

        # Prevent changing category type when linked records exist
        if category_type != category.type:

            transaction_exists = Transaction.query.filter_by(
                category_id=category.id
            ).first()

            budget_exists = Budget.query.filter_by(
                category_id=category.id
            ).first()

            if transaction_exists or budget_exists:
                return jsonify({
                    "error": (
                        "Cannot change category type while "
                        "transactions or budgets use it"
                    )
                }), 409

        category.name = name
        category.type = category_type

        db.session.commit()

        return jsonify({
            "message": "Category updated successfully",
            "category": category_to_dict(category)
        }), 200

    # DELETE category
    # Retain transaction and budget records.
    Transaction.query.filter_by(
        category_id=category.id
    ).update({"category_id": None})

    Budget.query.filter_by(
        category_id=category.id
    ).update({"category_id": None})

    db.session.delete(category)
    db.session.commit()

    return jsonify({
        "message": (
            "Category deleted successfully. "
            "Linked records were retained without a category."
        )
    }), 200
