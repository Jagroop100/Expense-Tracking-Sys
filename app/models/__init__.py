
from datetime import datetime, timezone

from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(60), nullable=False)
    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False,
        index=True
    )
    password_hash = db.Column(db.String(255), nullable=False)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    transactions = db.relationship(
        "Transaction",
        backref="user",
        lazy=True,
        cascade="all, delete-orphan"
    )

    categories = db.relationship(
        "Category",
        backref="user",
        lazy=True,
        cascade="all, delete-orphan"
    )

    budgets = db.relationship(
        "Budget",
        backref="user",
        lazy=True,
        cascade="all, delete-orphan"
    )


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    name = db.Column(db.String(80), nullable=False)
    type = db.Column(db.String(10), nullable=False)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    __table_args__ = (
        db.UniqueConstraint(
            "user_id",
            "name",
            "type",
            name="uq_category_user_name_type"
        ),
        db.CheckConstraint(
            "type IN ('income', 'expense')",
            name="ck_category_type"
        )
    )


class Transaction(db.Model):
    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    title = db.Column(db.String(120), nullable=False)

    amount = db.Column(db.Numeric(12, 2), nullable=False)

    type = db.Column(db.String(10), nullable=False)

    date = db.Column(db.Date, nullable=False, index=True)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    category = db.relationship(
        "Category",
        backref=db.backref("transactions", lazy=True)
    )

    __table_args__ = (
        db.CheckConstraint(
            "amount > 0",
            name="ck_transaction_amount_positive"
        ),
        db.CheckConstraint(
            "type IN ('income', 'expense')",
            name="ck_transaction_type"
        )
    )


class Budget(db.Model):
    __tablename__ = "budgets"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    month = db.Column(db.String(7), nullable=False, index=True)

    monthly_limit = db.Column(db.Numeric(12, 2), nullable=False)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    category = db.relationship(
        "Category",
        backref=db.backref("budgets", lazy=True)
    )

    __table_args__ = (
        db.CheckConstraint(
            "monthly_limit > 0",
            name="ck_budget_limit_positive"
        ),
        db.UniqueConstraint(
            "user_id",
            "month",
            "category_id",
            name="uq_budget_user_month_category"
        )
    )
