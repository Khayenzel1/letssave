from flask import Blueprint, g
from app.extensions import db
from app.models import Rule
from app.middleware.auth import auth_required
from app.utils.helpers import success, error

rules_bp = Blueprint("rules", __name__, url_prefix="/api/rules")


@rules_bp.get("/")
@auth_required
def list_rules():
    """
    Learned M-Pesa payee rules.
    ---
    tags:
      - Rules
    """
    rules = Rule.query.filter_by(user_id=g.current_user.id).order_by(Rule.pattern).all()
    return success([r.to_dict() for r in rules])


@rules_bp.delete("/<int:rule_id>")
@auth_required
def delete_rule(rule_id):
    """
    Forget a learned rule.
    ---
    tags:
      - Rules
    """
    rule = Rule.query.filter_by(id=rule_id, user_id=g.current_user.id).first()
    if not rule:
        return error("Rule not found", 404)
    db.session.delete(rule)
    db.session.commit()
    return success(None, "Rule removed")
