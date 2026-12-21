from flask import Blueprint, request, g
from app.extensions import db
from app.models import Category
from app.middleware.auth import auth_required
from app.utils.helpers import success, error, to_amount

categories_bp = Blueprint("categories", __name__, url_prefix="/api/categories")

VALID_GROUPS = {"variable", "fixed"}


def _own(category_id):
    return Category.query.filter_by(id=category_id, user_id=g.current_user.id).first()


def _apply(category, data):
    if "name" in data:
        name = (data["name"] or "").strip()
        if not name:
            return "name is required"
        category.name = name[:80]
    if "monthly_limit" in data:
        n = to_amount(data["monthly_limit"])
        if n is None or n < 0:
            return "monthly_limit must be a positive number"
        category.monthly_limit = n
    if "group" in data:
        if data["group"] not in VALID_GROUPS:
            return f"group must be one of {VALID_GROUPS}"
        category.group = data["group"]
    if "color" in data:
        category.color = str(data["color"])[:9]
    if "position" in data:
        category.position = int(data["position"] or 0)
    return None


@categories_bp.get("/")
@auth_required
def list_categories():
    """
    List the user's spending categories.
    ---
    tags:
      - Categories
    """
    items = Category.query.filter_by(user_id=g.current_user.id).order_by(Category.position, Category.id).all()
    return success([c.to_dict() for c in items])


@categories_bp.post("/")
@auth_required
def create_category():
    """
    Add a category.
    ---
    tags:
      - Categories
    """
    category = Category(user_id=g.current_user.id, position=999)
    problem = _apply(category, {"name": "", **(request.get_json() or {})})
    if problem:
        return error(problem)
    db.session.add(category)
    db.session.commit()
    return success(category.to_dict(), "Category added", 201)


@categories_bp.put("/<int:category_id>")
@auth_required
def update_category(category_id):
    """
    Edit a category (name, limit, group, colour).
    ---
    tags:
      - Categories
    """
    category = _own(category_id)
    if not category:
        return error("Category not found", 404)
    problem = _apply(category, request.get_json() or {})
    if problem:
        return error(problem)
    db.session.commit()
    return success(category.to_dict(), "Category saved")


@categories_bp.delete("/<int:category_id>")
@auth_required
def delete_category(category_id):
    """
    Delete a category. Its transactions become uncategorised.
    ---
    tags:
      - Categories
    """
    category = _own(category_id)
    if not category:
        return error("Category not found", 404)
    from app.models import Transaction, Rule
    Transaction.query.filter_by(user_id=g.current_user.id, category_id=category.id).update({"category_id": None})
    Rule.query.filter_by(user_id=g.current_user.id, target=f"c:{category.id}").delete()
    db.session.delete(category)
    db.session.commit()
    return success(None, "Category deleted")
