from datetime import date
from flask import Blueprint, request, g
from app.extensions import db
from app.models import Goal, Pot, Transaction
from app.middleware.auth import auth_required
from app.utils.helpers import success, error, to_amount, is_month, parse_date

goals_bp = Blueprint("goals", __name__, url_prefix="/api/goals")


def _own(goal_id):
    return Goal.query.filter_by(id=goal_id, user_id=g.current_user.id).first()


def _ref(goal):
    return f"goal:{goal.id}"


def _apply(goal, data):
    if "name" in data:
        name = (data["name"] or "").strip()
        if not name:
            return "name is required"
        goal.name = name[:80]
    if "cost" in data:
        n = to_amount(data["cost"])
        if n is None or n < 0:
            return "cost must be a positive number"
        goal.cost = n
    if "target_month" in data:
        month = data["target_month"] or None
        if month and not is_month(month):
            return "target_month must be YYYY-MM"
        goal.target_month = month
    if "position" in data:
        goal.position = int(data["position"] or 0)
    return None


@goals_bp.get("/")
@auth_required
def list_goals():
    """
    List purchase goals.
    ---
    tags:
      - Goals
    """
    goals = Goal.query.filter_by(user_id=g.current_user.id).order_by(Goal.target_month, Goal.position).all()
    return success([gl.to_dict() for gl in goals])


@goals_bp.post("/")
@auth_required
def create_goal():
    """
    Add a goal.
    ---
    tags:
      - Goals
    """
    goal = Goal(user_id=g.current_user.id, position=99)
    problem = _apply(goal, {"name": "", **(request.get_json() or {})})
    if problem:
        return error(problem)
    db.session.add(goal)
    db.session.commit()
    return success(goal.to_dict(), "Goal added", 201)


@goals_bp.put("/<int:goal_id>")
@auth_required
def update_goal(goal_id):
    """
    Edit a goal.
    ---
    tags:
      - Goals
    """
    goal = _own(goal_id)
    if not goal:
        return error("Goal not found", 404)
    problem = _apply(goal, request.get_json() or {})
    if problem:
        return error(problem)
    db.session.commit()
    return success(goal.to_dict(), "Goal saved")


@goals_bp.delete("/<int:goal_id>")
@auth_required
def delete_goal(goal_id):
    """
    Delete a goal. If it was bought, the money taken from the goals fund goes back.
    ---
    tags:
      - Goals
    """
    goal = _own(goal_id)
    if not goal:
        return error("Goal not found", 404)
    Transaction.query.filter_by(user_id=g.current_user.id, ref=_ref(goal)).delete()
    db.session.delete(goal)
    db.session.commit()
    return success(None, "Goal deleted")


@goals_bp.post("/<int:goal_id>/buy")
@auth_required
def buy_goal(goal_id):
    """
    Mark a goal bought. Takes the price out of the goals fund, unless from_fund is false
    (paid with other money, already logged as spending).
    ---
    tags:
      - Goals
    """
    goal = _own(goal_id)
    if not goal:
        return error("Goal not found", 404)
    if goal.bought_on:
        return error("Already marked as bought", 409)
    data = request.get_json() or {}
    price = to_amount(data.get("price", goal.cost))
    if price is None or price <= 0:
        return error("price must be a positive number")
    when = parse_date(data.get("date")) or date.today()
    if data.get("from_fund", True):
        fund = Pot.query.filter_by(user_id=g.current_user.id, is_goals_fund=True).first()
        if not fund:
            return error("Set one pot as your goals fund first (Settings)")
        db.session.add(Transaction(user_id=g.current_user.id, date=when, amount=-price, kind="move",
                                   pot_id=fund.id, party=goal.name, note=f"Bought: {goal.name}",
                                   source="goal", ref=_ref(goal)))
    goal.bought_on, goal.price_paid = when, price
    db.session.commit()
    return success(goal.to_dict(), f"{goal.name} bought")


@goals_bp.post("/<int:goal_id>/undo")
@auth_required
def undo_buy(goal_id):
    """
    Undo a purchase: puts the money back in the goals fund.
    ---
    tags:
      - Goals
    """
    goal = _own(goal_id)
    if not goal:
        return error("Goal not found", 404)
    Transaction.query.filter_by(user_id=g.current_user.id, ref=_ref(goal)).delete()
    goal.bought_on, goal.price_paid = None, None
    db.session.commit()
    return success(goal.to_dict(), "Purchase undone")
