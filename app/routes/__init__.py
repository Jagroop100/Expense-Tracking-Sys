
from .main import main_bp
from .auth import auth_bp
from .profile import profile_bp
from .transactions import transactions_bp
from .categories import categories_bp
from .dashboard import dashboard_bp
from .budgets import budgets_bp

__all__ = [
    "main_bp",
    "auth_bp",
    "profile_bp",
    "transactions_bp",
    "categories_bp",
    "dashboard_bp",
    "budgets_bp"
]
