
import os
from pathlib import Path
from dotenv import load_dotenv
from flask import Flask, jsonify

from app.extensions import db, jwt


def create_app(test_config=None):
    load_dotenv()

    app = Flask(__name__, instance_relative_config=True)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    app.config.from_mapping(
        SQLALCHEMY_DATABASE_URI=os.getenv(
            "DATABASE_URL",
            "sqlite:///" + str(
                Path(app.instance_path) / "expense_tracker.db"
            )
        ),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        JWT_SECRET_KEY=os.getenv(
            "JWT_SECRET_KEY",
            "development-secret-change-before-deployment"
        ),
        JWT_ACCESS_TOKEN_EXPIRES=3600
    )

    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    jwt.init_app(app)

    # Register database models
    from app import models

    # Register application routes
    from app.routes import (
        main_bp,
        auth_bp,
        profile_bp,
        transactions_bp,
        categories_bp,
        dashboard_bp,
        budgets_bp
    )

    blueprints = [
        main_bp,
        auth_bp,
        profile_bp,
        transactions_bp,
        categories_bp,
        dashboard_bp,
        budgets_bp
    ]

    for blueprint in blueprints:
        app.register_blueprint(blueprint)

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({"error": "Method not allowed"}), 405

    # Create database tables
    if app.config.get("CREATE_TABLES", True):
        with app.app_context():
            db.create_all()

    return app
