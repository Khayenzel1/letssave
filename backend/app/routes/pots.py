from flask import Blueprint, request, g
from sqlalchemy import func
from app.extensions import db
from app.models import Pot, Transaction, PlanItem, Rule
from app.middleware.auth import auth_required
from app.utils.helpers import success, error, to_amount

pots_bp = Blueprint("pots", __name__, url_prefix="/api/pots")

VALID_KINDS = {"save", "bill", "debt"}


def balances(user_id):
    """pot id -> sum of moves (money in minus money out)."""
    rows = (db.session.query(Transaction.pot_id, func.sum(Transaction.amount))
            .filter(Transaction.user_id == user_id, Transaction.kind == "move", Transaction.pot_id.isnot(None))
            .group_by(Transaction.pot_id).all())
    return {pot_id: total or 0 for pot_id, total in rows}


def _own(pot_id):
    return Pot.query.filter_by(id=pot_id, user_id=g.current_user.id).first()


def _apply(pot, data):
    if "name" in data:
        name = (data["name"] or "").strip()
        if not name:
            return "name is required"
        pot.name = name[:80]
    if "kind" in data:
        if data["kind"] not in VALID_KINDS:
            return f"kind must be one of {VALID_KINDS}"
        pot.kind = data["kind"]
    if "target" in data:
        n = to_amount(data["target"])
        if n is None or n < 0:
            return "target must be a positive number"
        pot.target = n
    if "is_goals_fund" in data:
        pot.is_goals_fund = bool(data["is_goals_fund"])
    return None


@pots_bp.get("/")
@auth_required
def list_pots():
    """
    List pots with their current balances.
    ---
    tags:
      - Pots
    """
    bal = balances(g.current_user.id)
    pots = Pot.query.filter_by(user_id=g.current_user.id).order_by(Pot.position, Pot.id).all()
    return success([p.to_dict(bal.get(p.id, 0)) for p in pots])


@pots_bp.post("/")
@auth_required
def create_pot():
    """
    Add a pot (savings, bill or debt).
    ---
    tags:
      - Pots
    """
    pot = Pot(user_id=g.current_user.id, position=99)
    problem = _apply(pot, {"name": "", **(request.get_json() or {})})
    if problem:
        return error(problem)
    db.session.add(pot)
    db.session.commit()
    return success(pot.to_dict(), "Pot added", 201)


@pots_bp.put("/<int:pot_id>")
@auth_required
def update_pot(pot_id):
    """
    Edit a pot.
    ---
    tags:
      - Pots
    """
    pot = _own(pot_id)
    if not pot:
        return error("Pot not found", 404)
    problem = _apply(pot, request.get_json() or {})
    if problem:
        return error(problem)
    db.session.commit()
    return success(pot.to_dict(balances(g.current_user.id).get(pot.id, 0)), "Pot saved")


@pots_bp.delete("/<int:pot_id>")
@auth_required
def delete_pot(pot_id):
    """
    Delete a pot and the money moves recorded against it.
    ---
    tags:
      - Pots
    """
    pot = _own(pot_id)
    if not pot:
        return error("Pot not found", 404)
    uid = g.current_user.id
    Transaction.query.filter_by(user_id=uid, pot_id=pot.id, kind="move").delete()
    PlanItem.query.filter_by(user_id=uid, pot_id=pot.id).update({"pot_id": None})
    Rule.query.filter_by(user_id=uid, target=f"p:{pot.id}").delete()
    db.session.delete(pot)
    db.session.commit()
    return success(None, "Pot deleted")
